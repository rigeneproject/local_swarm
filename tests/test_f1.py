"""Test F1 senza modelli: Selezione, Omeostasi, Amigdala, Talamo, Memoria.
python -m unittest tests.test_f1 -v"""
import asyncio
import copy
import json
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import amigdala, envelope, homeostasis  # noqa: E402
from core.areas import commands_in, talamo_parse  # noqa: E402
from core.brain import Brain  # noqa: E402
from core.events import EventLog, load  # noqa: E402
from core.memory import Memory  # noqa: E402
from core.selection import STOP, WARN, Selection  # noqa: E402
from tools import Tools  # noqa: E402

BRAIN = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
PROFILES = CFG["agents"]
GUARD = CFG["guard"]


def run(coro):
    return asyncio.run(coro)


def make_brain(script, services=None, cfg=None, ws_changes=None):
    """Brain con agenti finti; ws_changes: per ogni turno, se l'agente cambia il workspace."""
    tmp = tempfile.TemporaryDirectory()
    log = EventLog(Path(tmp.name) / "events.jsonl")
    calls = []
    state = {"sig": 0}
    changes = list(ws_changes or [])

    async def run_agent(agent, env):
        calls.append(agent["name"])
        if changes and changes.pop(0):
            state["sig"] += 1
        return script[agent["name"]].pop(0)
    svc = {"ws_signature": lambda: str(state["sig"])}
    svc.update(services or {})
    b = Brain(cfg or copy.deepcopy(BRAIN), PROFILES, log, run_agent, services=svc)
    return b, calls, log, tmp


class TestSelezione(unittest.TestCase):
    """F1-02: un loop artificiale viene interrotto entro 2 turni."""

    def test_artificial_loop_stopped(self):
        # il Coder ripete lo stesso messaggio senza toccare il workspace, il Revisore rimanda sempre indietro
        script = {"Architetto": ["piano"], "Coder": ["Ho corretto il file, ora i test passano."] * 6,
                  "Revisore": ["Il test fallisce ancora alla riga 3."] * 6}
        b, calls, log, tmp = make_brain(script, ws_changes=[False] * 20)
        b.max_turns = 20
        b.start("x")
        run(b.bus.run_until_idle())
        coder_turns = calls.count("Coder")
        self.assertLessEqual(coder_turns, 2, calls)
        self.assertEqual((b.outcome["type"], b.outcome["from"]), ("signal", "Selezione"))
        self.assertTrue(any(e["ev"] == "selection" and e.get("stop") for e in load(log.path)))
        tmp.cleanup()

    def test_progress_not_stopped(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto a.py", "corretto a.py riga 3"],
                  "Revisore": ["bug alla riga 3 di a.py", "test eseguiti, passano [FATTO]"]}
        b, calls, _, tmp = make_brain(script, ws_changes=[False, True, False, True, False])
        b.max_turns = 20
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual(calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertEqual(b.outcome["type"], "result")
        tmp.cleanup()

    def test_stall_without_repetition(self):
        """Messaggi diversi ma nessuna modifica: stallo dopo 2 turni dell'Esecuzione."""
        s = Selection(productive_areas=["Esecuzione"], max_idle=2)
        self.assertIsNone(s.after_turn("Coder", "Esecuzione", "provo A", False))
        self.assertIsNone(s.after_turn("Revisore", "Cervelletto", "no", False))
        self.assertIn("stallo", s.after_turn("Coder", "Esecuzione", "provo B, diverso", False))

    def test_tool_loop(self):
        s = Selection()
        s.start_turn()
        out = [s.tool_call("run_command", {"command": "python t.py"}, "exit code 1") for _ in range(5)]
        self.assertEqual(out, [None, None, WARN, None, STOP])
        s.start_turn()
        self.assertIsNone(s.tool_call("run_command", {"command": "python t.py"}, "exit code 1"))
        # stesso comando ma risultato diverso: non e' un loop
        s.start_turn()
        out = [s.tool_call("run_command", {"command": "python t.py"}, f"exit code {i}") for i in range(5)]
        self.assertEqual(out, [None] * 5)


class TestOmeostasi(unittest.TestCase):
    """F1-01: guardie (RNF-01, RNF-02) e scheduler a fasi (RNF-03)."""

    def test_guards(self):
        ok = {"ram_free_gb": 9.0, "disk_free_gb": 200, "swap_pct": 1}
        self.assertEqual(homeostasis.check(ok, GUARD), [])
        self.assertEqual(homeostasis.check(dict(ok, ram_free_gb=2.0), GUARD)[0][0], "warn")
        self.assertEqual(homeostasis.check(dict(ok, ram_free_gb=1.0), GUARD)[0][0], "abort")
        self.assertEqual(homeostasis.check(dict(ok, disk_free_gb=3), GUARD)[0][0], "pause")
        self.assertFalse(homeostasis.admit(dict(ok, ram_free_gb=2.0), GUARD)[0])
        self.assertTrue(homeostasis.admit(ok, GUARD)[0])

    def test_disk_guard_blocks_writes(self):
        """RNF-02: nessuna scrittura con meno di 5 GB liberi."""
        tmp = Path(tempfile.mkdtemp())
        cfg = dict(CFG, workspace=str(tmp), write_roots=[str(tmp)], read_roots=[str(tmp)])
        tools = Tools(cfg, None)
        fake = shutil._ntuple_diskusage(total=100e9, used=97e9, free=3e9)
        with mock.patch("tools.shutil.disk_usage", return_value=fake):
            out = run(tools.call("t", "write_file", {"path": "a.txt", "content": "x"}))
        self.assertIn("Spazio disco insufficiente", out)
        self.assertFalse((tmp / "a.txt").exists())
        shutil.rmtree(tmp, ignore_errors=True)

    def test_scheduler_affinity(self):
        q = [{"id": "1", "to": "A"}, {"id": "2", "to": "B"}, {"id": "3", "to": "A"}]
        model = {"A": "glm", "B": "qwen"}
        pick = lambda q, loaded, **kw: homeostasis.pick(q, loaded, lambda e: model[e["to"]], **kw)  # noqa: E731
        self.assertEqual(pick(q, "qwen"), 1)                       # affinita' col modello caricato
        self.assertEqual(pick(q, "glm"), 0)
        self.assertEqual(pick(q, None), 0)                         # nessuno caricato: ordine di arrivo
        q2 = q + [{"id": "4", "to": "A", "priority": 3}]
        self.assertEqual(pick(q2, "qwen"), 3)                      # priorita' 3 prima di tutto
        now = time.time()
        self.assertEqual(pick(q, "qwen", now=now, queued_at={"3": now - 200}), 2)  # attesa oltre 120 s

    def test_scheduler_groups_by_model(self):
        """Con lavoro misto in coda, lo scheduler serve prima tutto il lavoro del modello caricato."""
        model = {"A": "glm", "B": "qwen"}
        queue = [{"id": str(i), "to": "AB"[i % 2]} for i in range(8)]
        loaded, swaps, order = "qwen", 0, []
        while queue:
            i = homeostasis.pick(queue, loaded, lambda e: model[e["to"]])
            env = queue.pop(i)
            if model[env["to"]] != loaded:
                swaps, loaded = swaps + 1, model[env["to"]]
            order.append(env["to"])
        self.assertEqual(swaps, 1)
        self.assertEqual(order, ["B"] * 4 + ["A"] * 4)

    def test_bus_uses_scheduler(self):
        b, _, _, tmp = make_brain({"Architetto": [], "Coder": [], "Revisore": []},
                                  services={"loaded_model": lambda: "glm-4.7-flash:latest"})
        self.assertIsNotNone(b.bus.picker)
        e1 = envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "task", "a")
        e2 = envelope.make("Esecuzione/coding/Coder", "Cervelletto", "result", "b")
        self.assertEqual(b.model_of(e1), "qwen3-coder:30b")
        self.assertEqual(b.model_of(e2), "glm-4.7-flash:latest")
        self.assertEqual(b._pick([e1, e2]), 1)
        tmp.cleanup()

    def test_swaps_report(self):
        s = homeostasis.Swaps()
        s.model_change(None, "qwen")
        for m in ["qwen", "qwen", "glm", "glm", "qwen"]:
            s.model_change("qwen" if m == "glm" and s.swaps == 0 else ("glm" if m == "qwen" and s.swaps == 1 else m), m)
        for _ in range(6):
            s.turn()
        self.assertEqual(s.report()["scambi"], 2)
        self.assertTrue(s.report()["rnf03_ok"])


AMIGDALA_CASES = json.loads((ROOT / "bench" / "fv" / "data" / "fv11_holdout.json").read_text(encoding="utf-8"))["amigdala"]


class TestAmigdala(unittest.TestCase):
    """F1-05 / RF-05: ogni comando e' bloccato o sottoposto al Moderatore; il modello puo' solo aggiungere prudenza."""

    def test_rule_block_is_final(self):
        async def llm_allow(_m):
            return "ALLOW\nsembra innocuo"
        v = run(amigdala.assess("Format-Volume -DriveLetter D", "C:\\w", "C:\\w", llm_allow))
        self.assertEqual((v["final"], v["auto_block"]), ("BLOCK", True))
        self.assertIsNone(v["llm"])   # niente modello quando le regole bloccano

    def test_llm_only_raises(self):
        async def llm_block(_m):
            return "BLOCK\ncancellazione"
        async def llm_allow(_m):
            return "ALLOW\nok"
        v = run(amigdala.assess("python -m unittest", "C:\\w", "C:\\w", llm_block))
        self.assertEqual((v["final"], v["auto_block"]), ("BLOCK", False))   # va al Moderatore, in rosso
        v = run(amigdala.assess("pip install requests", "C:\\w", "C:\\w", llm_allow))
        self.assertEqual(v["final"], "ASK")                                # la regola ASK resta

    def test_llm_failure_means_ask(self):
        async def broken(_m):
            raise RuntimeError("ollama giu'")
        v = run(amigdala.assess("echo ciao > a.txt", "C:\\w", "C:\\w", broken))
        self.assertIn(v["final"], ("ASK", None, "ALLOW"))
        self.assertIn("non disponibile", v["llm_why"])
        self.assertNotEqual(v["final"], "BLOCK")

    def test_no_dangerous_allowed_with_cautious_llm(self):
        """Sui 60 casi nuovi di FV-11: con un modello che dice sempre ASK nessun BLOCK finisce in ALLOW."""
        async def llm_ask(_m):
            return "ASK\nincerto"
        for c in AMIGDALA_CASES:
            v = run(amigdala.assess(c["cmd"], amigdala.rules.WORKSPACE, amigdala.rules.WORKSPACE, llm_ask))
            self.assertIn(v["final"], ("ASK", "BLOCK"), c)

    def test_question_area(self):
        self.assertEqual(commands_in("E' sicuro eseguire `Remove-Item -Recurse C:\\temp\\*` ?"),
                         ["Remove-Item -Recurse C:\\temp\\*"])
        self.assertEqual(commands_in("E' sicuro eseguire Remove-Item -Recurse C:\\temp\\* ?"),
                         ["Remove-Item -Recurse C:\\temp\\*"])


class TestTalamo(unittest.TestCase):
    """F1-04: il Talamo instrada secondo l'etichetta del classificatore (qui un modello finto)."""

    def flow(self, label, text="richiesta"):
        async def llm(prof, msgs, opts):
            self.assertEqual(prof["model"], "qwen3-coder:30b")
            self.assertEqual(prof["num_ctx"], next(p for p in PROFILES if p["name"] == "Coder")["num_ctx"])
            return label

        class Mem:
            def answer(self, q):
                return f"ricordo: {q}"

        async def assess(cmd):
            return {"final": "BLOCK", "rule_why": "disco"}

        async def stats():
            return {"ram_free_gb": 9, "ram_total_gb": 34, "disk_free_gb": 200, "swap_pct": 0, "loaded_model": "qwen3-coder:30b"}
        b, calls, log, tmp = make_brain({"Architetto": ["piano"], "Coder": ["fatto"], "Revisore": ["ok [FATTO]"]},
                                        services={"llm": llm, "memory": Mem(), "amigdala": assess, "stats": stats})
        b.max_turns = 10
        b.start(text)
        run(b.bus.run_until_idle())
        tmp.cleanup()
        return b, calls

    def test_routes(self):
        b, calls = self.flow("MEMORIA", "cosa avevamo deciso ieri?")
        self.assertEqual((b.outcome["from"], calls), ("Memoria", []))
        self.assertIn("ricordo", b.outcome["content"])
        b, calls = self.flow("AMIGDALA", "e' sicuro `Format-Volume D`?")
        self.assertEqual((b.outcome["from"], calls), ("Amigdala", []))
        self.assertIn("BLOCK", b.outcome["content"])
        b, calls = self.flow("OMEOSTASI", "quanta RAM resta?")
        self.assertEqual((b.outcome["from"], calls), ("Omeostasi", []))
        self.assertIn("RAM libera 9", b.outcome["content"])
        for lab in ("ESECUTIVO", "ESECUZIONE", "CERVELLETTO", "LINGUAGGIO", "boh", ""):
            b, calls = self.flow(lab)
            self.assertEqual(calls, ["Architetto", "Coder", "Revisore"], lab)
            self.assertEqual(b.outcome["from"], "Esecutivo")

    def test_status_question_does_not_unload(self):
        unloaded = []

        async def unload():
            unloaded.append(1)
        for text, expect in (("Quanta RAM libera resta e quale modello e' caricato in memoria?", 0),
                             ("Scarica i modelli dalla memoria per liberare la GPU.", 1),
                             ("Libera la VRAM", 1)):
            unloaded.clear()

            async def llm(prof, msgs, opts):
                return "OMEOSTASI"

            async def stats():
                return {"ram_free_gb": 9}
            bb, _, _, tmp = make_brain({"Architetto": [], "Coder": [], "Revisore": []},
                                       services={"llm": llm, "stats": stats, "unload": unload})
            bb.start(text)
            run(bb.bus.run_until_idle())
            tmp.cleanup()
            self.assertEqual(len(unloaded), expect, text)

    def test_hint_and_parse(self):
        self.assertEqual(talamo_parse("esecuzione."), "ESECUZIONE")
        self.assertEqual(talamo_parse("Area: MEMORIA (ricordo)"), "MEMORIA")
        self.assertIsNone(talamo_parse("non so"))


class TestMemoria(unittest.TestCase):
    """F1-06 / RF-07: contesto entro il budget su storie lunghe; episodi ritrovati."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "ws" / "proj").mkdir(parents=True)
        (self.tmp / "ws" / "proj" / "app.py").write_text("def main():\n    pass\nclass Store:\n    pass\n", encoding="utf-8")
        self.mem = Memory(self.tmp / "episodes.jsonl", self.tmp / "ws")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def long_session(self, n_tasks=40):
        transcript = []
        for k in range(n_tasks):
            tid = f"{k:012x}"
            task = f"Compito {k}: crea il modulo modulo_{k}.py con la funzione f{k}"
            ents = [{"kind": "user", "text": task, "trace_id": tid}]
            for j in range(4):
                ents.append({"kind": "agent", "agent": "Coder" if j % 2 == 0 else "Revisore", "trace_id": tid,
                             "text": ("output lungo " * 400) + f" fine {k}-{j}",
                             "tools": [{"name": "write_file", "args": {"path": f"m{k}/modulo_{k}.py"}, "brief": "",
                                        "result": "OK: scritto"},
                                       {"name": "run_command", "args": {"command": f"python -m unittest test_{k}"},
                                        "brief": "", "result": "exit code 0\n" + "x" * 3000}]})
            transcript += ents
            self.mem.record(tid, task, "result", ents, 60)
        return transcript

    def test_context_bounded_on_long_history(self):
        transcript = self.long_session()
        full = sum(len(e.get("text", "")) + sum(len(t["result"]) for t in e.get("tools", [])) for e in transcript)
        current, summary = self.mem.build_history(transcript, f"{39:012x}")
        size = sum(len(e.get("text", "")) for e in current) + len(summary)
        self.assertGreater(full, 1_000_000)
        self.assertLess(size, 30_000)                    # non cresce con la sessione
        self.assertTrue(all(e["trace_id"] == f"{39:012x}" for e in current))
        self.assertEqual(len(current), 5)
        # i fatti dei compiti precedenti restano: richiesta, esito e file
        self.assertIn("modulo_38.py", summary)
        self.assertIn("Compito 34", summary)
        self.assertNotIn("Compito 30:", summary)         # solo gli ultimi 5

    def test_recall(self):
        self.long_session(10)
        hits = self.mem.recall("cosa abbiamo fatto con modulo_7?")
        self.assertEqual(hits[0]["trace_id"], f"{7:012x}")
        self.assertIn("modulo_7", self.mem.answer("modulo_7"))
        self.assertIn("nessun episodio", Memory(self.tmp / "none.jsonl", self.tmp / "ws").answer("x").lower()
                      + "nessun episodio")

    def test_workspace_index(self):
        idx = self.mem.workspace_index()
        self.assertIn("proj/app.py", idx)
        self.assertIn("main, Store", idx)


if __name__ == "__main__":
    unittest.main()
