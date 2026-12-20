"""I-49: il compito si chiude sulla prova, non sulla parola.

Tre cose, senza modelli e senza rete:
1. il controllo dei test parte anche quando il Revisore non scrive [FATTO]; se i test passano il Revisore riceve,
   una volta per compito, la richiesta di scegliere tra [FATTO] e modifiche precise;
2. se il compito si ferma per limite di turni o per la Selezione, il controllo parte lo stesso sullo stato lasciato
   nella cartella, e il verdetto finisce nell'esito;
3. i messaggi del sistema destinati agli agenti (perche' un [FATTO] e' respinto, la richiesta di verdetto, il turno
   di riserva) entrano nella chat che gli agenti leggono: prima restavano nelle buste del bus, che il modello non vede.

I test del server eseguono davvero unittest su un workspace temporaneo.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_chiusura -v
"""
import asyncio
import copy
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import energy  # noqa: E402
from core import events as eventlog  # noqa: E402
from core import testgate  # noqa: E402
from core.brain import GATE_DONE, GATE_END, GATE_REVIEW, Brain  # noqa: E402
from core.brainview import BrainView  # noqa: E402
from core.events import EventLog  # noqa: E402
import server  # noqa: E402

BRAIN = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
PROFILES = CFG["agents"]

GOOD = "def somma(a, b):\n    return a + b\n"
BAD = "def somma(a, b):\n    return a - b\n"
TEST = ("import unittest\nfrom calc import somma\n\n\nclass T(unittest.TestCase):\n"
        "    def test_somma_piccola(self):\n        self.assertEqual(somma(2, 3), 5)\n")
TEST2 = TEST + "\n    def test_somma_grande(self):\n        self.assertEqual(somma(10, 20), 30)\n"


class coloured:
    """L'ambiente in cui girava il server dal vivo: FORCE_COLOR si', NO_COLOR no. La shell dei test puo' avere
    NO_COLOR, che nasconderebbe il difetto: qui si toglie, e all'uscita torna tutto com'era."""

    def __enter__(self):
        import os
        self.patch = mock.patch.dict(os.environ, {"FORCE_COLOR": "1"})
        self.patch.start()
        for k in ("NO_COLOR", "PYTHON_COLORS"):
            os.environ.pop(k, None)

    def __exit__(self, *exc):
        self.patch.stop()
OK = {"ok": True, "projects": ["demo"], "message": "Controllo test superato: demo: 7 test passati."}
KO = {"ok": False, "projects": ["demo"], "message": "Controllo automatico dei test non superato:\n- 1 fallito"}


# ------------------------------------------------------------------ il motore (Brain), con un controllo finto
class TestRevisioneSenzaFatto(unittest.TestCase):
    def make(self, script, verdicts):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = EventLog(Path(tmp.name) / "events.jsonl")
        self.calls, self.reasons, self.told, self.sent = [], [], [], []

        async def run_agent(agent, env):
            self.calls.append(agent["name"])
            self.sent.append(env["content"])
            return script[agent["name"]].pop(0)

        async def gate(trace_id, agent, why=GATE_DONE):
            self.reasons.append(why)
            return dict(verdicts.pop(0))

        async def tell(trace_id, text):
            self.told.append(text)
        b = Brain(copy.deepcopy(BRAIN), PROFILES, self.log, run_agent, services={"test_gate": gate, "tell": tell})
        b.max_turns = 20
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        return b

    def test_words_only_approval_with_passing_tests_goes_back_to_the_reviewer(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto"],
                  "Revisore": ["Ho eseguito i test e passano. Il lavoro va bene, approvo.", "[FATTO] tutto verificato"]}
        b = self.make(script, [OK, OK])
        self.assertEqual(self.calls, ["Architetto", "Coder", "Revisore", "Revisore"])   # il Coder non riscrive nulla
        self.assertEqual(self.reasons, [GATE_REVIEW, GATE_DONE])
        self.assertEqual(len(self.told), 1)
        self.assertIn("[FATTO]", self.told[0])
        self.assertIn("7 test passati", self.told[0])
        self.assertIn("se chiedi modifiche", self.told[0])              # la richiesta non spinge ad approvare
        self.assertIn("approvo", self.sent[3])                           # la busta porta revisione e richiesta
        self.assertEqual(b.outcome["type"], "result")
        notes = [e["text"] for e in eventlog.load(self.log.path) if e["ev"] == "note"]
        self.assertIn("verdetto chiesto al Revisore", notes)

    def test_failing_tests_send_the_review_to_the_coder_as_before(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto"], "Revisore": ["bug alla riga 2", "[FATTO]"]}
        b = self.make(script, [KO, OK])
        self.assertEqual(self.calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertEqual(self.reasons, [GATE_REVIEW, GATE_DONE])
        self.assertEqual(self.told, [])
        self.assertEqual(self.sent[3], "bug alla riga 2")                # niente aggiunte alla revisione
        self.assertEqual(b.outcome["type"], "result")

    def test_the_reviewer_is_asked_once_and_real_objections_reach_the_coder(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto"],
                  "Revisore": ["approvo", "no: calc.py riga 2 non tratta i negativi come dice la consegna", "[FATTO]"]}
        b = self.make(script, [OK, OK])
        self.assertEqual(self.calls, ["Architetto", "Coder", "Revisore", "Revisore", "Coder", "Revisore"])
        self.assertEqual(self.reasons, [GATE_REVIEW, GATE_DONE])         # dopo la richiesta, nessun altro controllo
        self.assertEqual(len(self.told), 1)
        self.assertIn("negativi", self.sent[4])
        self.assertEqual(b.outcome["type"], "result")

    def test_a_new_task_can_ask_again(self):
        script = {"Architetto": ["piano", "piano"], "Coder": ["scritto", "scritto"],
                  "Revisore": ["approvo", "[FATTO]", "va bene cosi'", "[FATTO]"]}
        verdicts = [OK, OK, OK, OK]
        b = self.make(script, verdicts)
        b.start("y")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(len(self.told), 2)

    def test_no_code_touched_means_nothing_to_ask(self):
        script = {"Architetto": ["piano"], "Coder": ["nessun file da cambiare", "ok"], "Revisore": ["rileggi la consegna", "[FATTO]"]}
        nothing = {"ok": True, "projects": [], "message": "Controllo test: nessun file Python modificato."}
        self.make(script, [nothing, nothing])
        self.assertEqual(self.calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertEqual(self.told, [])

    def test_refused_check_changes_nothing_in_the_route(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto"], "Revisore": ["bug alla riga 2", "[FATTO]"]}
        refused = {"ok": False, "refused": True, "projects": ["demo"], "message": "non approvato"}
        b = self.make(script, [refused, OK])
        self.assertEqual(self.calls[3], "Coder")                         # una revisione non va al Moderatore
        self.assertEqual(b.outcome["type"], "result")

    def test_reserve_turn_instruction_is_told_to_the_agents(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        told = []

        async def run_agent(agent, env):
            return "manca ancora la funzione count"

        async def tell(trace_id, text):
            told.append(text)
        from core import envelope
        b = Brain(copy.deepcopy(BRAIN), PROFILES, EventLog(Path(tmp.name) / "e.jsonl"), run_agent, services={"tell": tell})
        b.max_turns, b.reserve = 3, 1
        b.turns, b.unverified = 2, True          # resta un turno e c'e' lavoro che nessuno ha verificato
        b.bus.publish(envelope.make("Cervelletto/verifica/Revisore", "Esecuzione", "review", "correggi x"))
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(len(told), 1)
        self.assertTrue(told[0].startswith("TURNO DI RISERVA"), told)
        self.assertNotIn("correggi x", told[0])  # il messaggio deviato e' gia' nella chat: agli agenti va solo l'istruzione


class TestVista(unittest.TestCase):
    def test_only_done_checks_feed_the_counter(self):
        v = BrainView(["Cervelletto"])
        a = v.apply({"ev": "gate", "ts": 1, "ok": True, "motivo": GATE_REVIEW, "projects": ["demo"]})
        b = v.apply({"ev": "gate", "ts": 2, "ok": False, "motivo": GATE_END, "projects": ["demo"]})
        c = v.apply({"ev": "gate", "ts": 3, "ok": False, "projects": ["demo"]})            # eventi di prima: [FATTO]
        self.assertEqual(v.gate, {"ok": 0, "ko": 1})
        self.assertIn("revisione", str(a))
        self.assertIn("senza [FATTO]", str(b))
        self.assertIn("respinto", str(c))


# ------------------------------------------------------------------ I-50: i nomi dei test non superati
class TestNomiDeiTestFalliti(unittest.TestCase):
    def test_names_from_unittest_and_pytest_output(self):
        out = ("test_a (t.T.test_a) ... FAIL\ntest_b (t.T.test_b) ... ERROR\ntest_c (t.T.test_c) ... ok\n\n"
               "======\nFAIL: test_a (t.T.test_a)\n------\nTraceback (most recent call last):\nAssertionError\n\n"
               "======\nERROR: test_b (t.T.test_b)\n------\nTraceback (most recent call last):\nValueError\n\n"
               "------\nRan 3 tests in 0.001s\n\nFAILED (failures=1, errors=1)\n")
        self.assertEqual(testgate.failing(out), ["test_a", "test_b"])          # non "(failures=1," dell'ultima riga
        self.assertEqual(testgate.failing("FAILED demo/test_x.py::test_uno - assert 1 == 2\n"
                                          "FAILED demo/test_x.py::test_uno - di nuovo\n1 failed in 0.1s\n"),
                         ["demo/test_x.py::test_uno"])
        self.assertEqual(testgate.failing("Ran 2 tests in 0.001s\n\nOK\n"), [])

    def test_verdict_names_every_failing_test_not_only_the_last_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            gate = testgate.TestGate(ws)
            gate.begin()
            (ws / "demo").mkdir()
            (ws / "demo" / "calc.py").write_text(BAD, encoding="utf-8")
            (ws / "demo" / "test_calc.py").write_text(
                "import unittest\nfrom calc import somma\n\n\nclass T(unittest.TestCase):\n" + "".join(
                    f"    def test_f{i}(self):\n        self.assertEqual(somma({i}, 1), {i + 1})\n" for i in range(6)),
                encoding="utf-8")
            plan = gate.plan()
            runs = [gate.run(pr, plan["tests"][pr]) for pr in plan["projects"]]
            v = gate.verdict(plan, runs)
        names = [f"test_f{i}" for i in range(6)]
        self.assertEqual((v["ok"], v["bad"]), (False, names))
        self.assertIn("Test non superati: " + ", ".join(names), v["message"])
        self.assertNotIn("test_f0", runs[0]["tail"])       # le ultime righe da sole non lo nominavano
        self.assertNotIn("bad", v["runs"][0])              # negli eventi i nomi stanno una volta sola, in "bad"

    def test_coloured_output_still_gives_the_names(self):
        """Visto dal vivo (20/12, 19:35): sotto il server l'uscita di unittest era colorata, 9 test falliti e
        nessun nome riconosciuto. I processi figli partono senza colori e l'uscita viene ripulita comunque."""
        self.assertEqual(testgate.failing(testgate.plain("\x1b[1;31mFAIL\x1b[0m: \x1b[1mtest_a\x1b[0m (t.T.test_a)\n")),
                         ["test_a"])
        with coloured():
            env = testgate.plain_env(X="1")
            self.assertEqual((env.get("FORCE_COLOR"), env["NO_COLOR"], env["PYTHON_COLORS"], env["X"]), (None, "1", "0", "1"))
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp)
                gate = testgate.TestGate(ws)
                gate.begin()
                (ws / "demo").mkdir()
                (ws / "demo" / "calc.py").write_text(BAD, encoding="utf-8")
                (ws / "demo" / "test_calc.py").write_text(TEST2, encoding="utf-8")
                plan = gate.plan()
                runs = [gate.run(pr, plan["tests"][pr]) for pr in plan["projects"]]
                v = gate.verdict(plan, runs)
        self.assertEqual(sorted(v["bad"]), ["test_somma_grande", "test_somma_piccola"])
        self.assertNotIn("\x1b", v["message"])

    def test_commands_run_by_agents_come_back_without_colour_codes(self):
        from tools import Tools

        async def go():
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp)
                (ws / "t.py").write_text(      # un colore scritto a mano e un test fallito, che unittest colorerebbe
                    "import os, unittest\nprint('\\x1b[31mrosso\\x1b[0m', os.environ.get('FORCE_COLOR'), "
                    "os.environ.get('NO_COLOR'))\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n"
                    "        self.assertEqual(1, 2)\n\n\nunittest.main()\n", encoding="utf-8")

                async def yes(agent, command, cwd):
                    return True, ""
                tools = Tools({"workspace": str(ws), "read_roots": [str(ws)], "write_roots": [str(ws)],
                               "blocked_patterns": []}, yes)
                with coloured():
                    return await tools.t_run_command("Coder", "python t.py")
        out = asyncio.run(go())
        self.assertIn("rosso None 1", out)
        self.assertIn("FAIL: test_a", out)
        self.assertNotIn("\x1b", out)


# ------------------------------------------------------------------ il server, con il controllo vero
class TestServer(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.ws = self.base / "workspace"
        (self.ws / "demo").mkdir(parents=True)
        (self.base / "sessions").mkdir()
        mem = self.base / "memory"
        self.patches = [mock.patch.object(server, n, v) for n, v in (
            ("SESS_DIR", self.base / "sessions"), ("SNAP_DIR", self.base / "snapshots"),
            ("PROJECTS_PATH", mem / "progetti.jsonl"), ("MEMORY_PATH", mem / "episodes.jsonl"),
            ("STATE_PATH", mem / "stato.json"), ("PROPOSALS_PATH", mem / "proposte.json"),
            ("PLANS_DIR", self.base / "piani"), ("STAGES_PATH", mem / "tappe.json"),
            ("DEMAND_PATH", mem / "turn_demand.json"), ("REPLAY_DIR", mem / "replay"),
            ("REPLAY_ARCHIVE", self.base / "archive"), ("CPM_PATH", mem / "cpm01.json"),
            ("CFG_PATH", self.base / "config.json"), ("load_cfg", self.load_cfg))]
        for p in self.patches:
            p.start()
        self.turns = 6
        self.s = None

    def load_cfg(self):
        cfg = json.loads(json.dumps(CFG))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)],
                   energy_baseline_s=0, replay_records=False, cpm01={"enabled": False},
                   max_auto_turns=self.turns, verify_reserve_turns=0)
        return cfg

    async def asyncTearDown(self):
        if self.s:
            self.s.shutting_down = True
            await self.s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    async def run_task(self, steps, turns=6):
        """steps: (agente atteso, testo, file da scrivere). Restituisce cio' che ogni agente ha letto."""
        self.turns = turns
        s = self.s = server.Swarm()
        s.energy = energy.TaskEnergy(lambda: None)
        self.asked, seen = [], []

        async def approval(agent, command, cwd):
            self.asked.append((agent, command))
            return True, ""

        async def classify(profile, msgs, options):
            return "ESECUTIVO"

        async def run_agent(agent, env):
            self.assertTrue(steps, f"turno non previsto di {agent['name']}")
            name, text, files = steps.pop(0)
            self.assertEqual(agent["name"], name)
            hist = s.history_for(name, len(s.transcript), env["trace_id"])
            seen.append((name, "\n".join(m["content"] for m in hist)))
            for rel, content in (files or {}).items():
                (self.ws / rel).write_text(content, encoding="utf-8")
            s.transcript.append({"kind": "agent", "agent": name, "text": text, "trace_id": env["trace_id"],
                                 "tools": [], "ts": time.time()})
            return text
        s.request_approval = approval
        s.brain.services["llm"] = classify
        s.brain.run_agent = run_agent
        await s.user_message("Scrivi demo/calc.py con la funzione somma e i suoi test.")
        await asyncio.wait_for(s.run_task, 120)
        self.assertEqual(steps, [], "non tutti i turni previsti sono avvenuti")
        return seen

    def gates(self):
        return [(e["motivo"], e["ok"]) for e in eventlog.load(self.s.events.path) if e["ev"] == "gate"]

    def notes(self):
        return " | ".join(e.get("text", "") for e in self.s.transcript if e.get("kind") == "system")

    async def test_rejected_done_reaches_the_coder_with_the_reason(self):
        seen = await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": BAD, "demo/test_calc.py": TEST}),
            ("Revisore", "I test passano. [FATTO]", None),
            ("Coder", "ora e' corretto", {"demo/calc.py": GOOD}),
            ("Revisore", "Riverificato. [FATTO]", None)])
        coder_second = seen[3][1]
        self.assertIn("[Sistema]: [FATTO] respinto dal controllo automatico dei test", coder_second)
        self.assertIn("test_somma_piccola", coder_second)                # il nome del test fallito, non solo il titolo
        self.assertNotIn("[Sistema]", seen[1][1])                        # al primo turno non c'era ancora niente
        self.assertEqual(self.gates(), [(GATE_DONE, False), (GATE_DONE, True)])
        self.assertEqual((self.s.task_gate, self.s.task_gate_why), (True, GATE_DONE))
        shown = [e["text"] for e in self.s.transcript if e.get("per_agenti")]
        self.assertEqual(len(shown), 1)
        self.assertNotIn("\n", shown[0])                                 # in chat una riga, agli agenti tutto
        self.assertIn("non superati", shown[0])

    async def test_failed_check_after_a_review_reaches_the_agents_with_the_failing_tests(self):
        """I-50. Dal vivo: il Revisore scriveva "2 errori" senza eseguire i test, i falliti erano 10, e nessun
        agente riceveva l'esito vero del controllo."""
        seen = await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": BAD, "demo/test_calc.py": TEST2}),
            ("Revisore", "Ho trovato 1 errore in calc.py: correggi la riga 2.", None),
            ("Coder", "corretto", {"demo/calc.py": GOOD}),
            ("Revisore", "Riverificato. [FATTO]", None)])
        for who, text in (seen[3], seen[4]):                             # il Coder che corregge e il Revisore che rivede
            self.assertIn("[Sistema]: Dopo la revisione, senza [FATTO]. Controllo automatico dei test non superato", text, who)
            self.assertIn("0 passati, 2 falliti", text)
            self.assertIn("Test non superati: test_somma_grande, test_somma_piccola", text)
            self.assertIn("vale piu' dei conteggi scritti nei messaggi", text)
        self.assertNotIn("[Sistema]", seen[2][1])                        # prima del controllo non c'era niente
        self.assertEqual(self.gates(), [(GATE_REVIEW, False), (GATE_DONE, True)])
        shown = [e["text"] for e in self.s.transcript if e.get("per_agenti")]
        self.assertEqual(len(shown), 1)
        self.assertNotIn("\n", shown[0])                                 # in chat resta una riga
        gate = [e for e in eventlog.load(self.s.events.path) if e["ev"] == "gate"]
        self.assertEqual([sorted(e["bad"]) for e in gate], [["test_somma_grande", "test_somma_piccola"], []])
        self.assertEqual(self.s.task_bad, [])                            # l'ultimo controllo e' passato

    async def test_halted_task_keeps_the_failing_names_for_the_next_attempt(self):
        await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": BAD, "demo/test_calc.py": TEST2})], turns=2)
        self.assertEqual(self.gates(), [(GATE_END, False)])
        self.s.run_project = "demo"
        self.s.project_done("t", "limite turni", 1.0)
        rec = self.s.project_last["demo"]
        self.assertEqual((rec["verified"], sorted(rec["non_superati"])), (False, ["test_somma_grande", "test_somma_piccola"]))

    # ------------------------------------------------------------------ I-51: chiamate troncate dal limite di uscita
    CUT = ("Correggo il controllo.\n<tool_call>\n<function=edit_file>\n<parameter=path>\ndemo/calc.py\n</parameter>\n"
           "<parameter=old_text>\ndef somma(a, b):\n    return a - b\n" + "# riga della funzione intera\n" * 50)

    async def turn(self, replies):
        """Un turno vero del Coder (run_turn) con il modello sostituito: replies = (testo, chiamate, motivo di fine)."""
        s = self.s = server.Swarm()
        (self.ws / "demo" / "calc.py").write_text(BAD, encoding="utf-8")
        sent = []

        async def no_model(model):
            s.loaded_model = model

        async def chat(a, msgs, eid, use_tools, think=None):
            sent.append(msgs)
            text, calls, reason = replies.pop(0)
            s.last_stats = {"model": a["model"], "gen_tokens": 4096 if reason == "length" else 40, "done_reason": reason}
            return text, "", calls
        s.ensure_model, s.chat = no_model, chat
        text = await s.run_turn("Coder", env={"trace_id": "t-cut"})
        self.assertEqual(replies, [], "non tutte le risposte previste sono state chieste")
        return text, sent

    async def test_cut_tool_call_is_told_to_the_agent_who_retries_in_small_pieces(self):
        """Dal vivo (20/12): 7 turni del Coder con edit_file sull'intera funzione, fermati a 4096 token. La chiamata
        restava nel testo, nessun file veniva scritto e nessuno lo diceva all'agente."""
        small = [{"function": {"name": "edit_file", "arguments": {
            "path": "demo/calc.py", "old_text": "return a - b", "new_text": "return a + b"}}}]
        text, sent = await self.turn([(self.CUT, [], "length"), ("", small, "stop"), ("Corretta la riga 2.", [], "stop")])
        self.assertEqual((self.ws / "demo" / "calc.py").read_text(encoding="utf-8"), GOOD)
        second = "\n".join(m["content"] for m in sent[1])
        for piece in ("troncata dal limite di uscita (4096 token)", "una chiamata a edit_file", "NON e' partita",
                      "SOLO le poche righe da cambiare"):
            self.assertIn(piece, second)
        self.assertNotIn("<parameter=", second)                          # la chiamata a meta' non torna nel contesto
        self.assertIn("(chiamata a edit_file troncata dal limite di uscita: NON eseguita", text)
        self.assertNotIn("<tool_call>", text)
        self.assertTrue(text.startswith("Correggo il controllo.") and text.endswith("Corretta la riga 2."))
        cut = [e for e in eventlog.load(self.s.events.path) if e["ev"] == "cut"]
        self.assertEqual([(e["agent"], e["tool"], e["gen_tokens"], e["retry"]) for e in cut], [("Coder", "edit_file", 4096, True)])
        self.assertIn("chiamata a edit_file troncata dal limite di uscita, non eseguita", self.notes())

    async def test_cut_call_that_keeps_coming_ends_the_turn_saying_nothing_was_written(self):
        text, sent = await self.turn([(self.CUT, [], "length")] * 3)
        self.assertEqual(len(sent), 3)                                   # due avvisi, poi basta
        self.assertEqual((self.ws / "demo" / "calc.py").read_text(encoding="utf-8"), BAD)
        self.assertEqual(text.count("NON eseguita, nessun file modificato"), 3)
        self.assertNotIn("<function=", text)                             # chi legge dopo non vede codice mai scritto
        self.assertLess(len(text), 600)
        cut = [e["retry"] for e in eventlog.load(self.s.events.path) if e["ev"] == "cut"]
        self.assertEqual(cut, [True, True, False])

    async def test_cut_after_complete_calls_runs_them_and_reports_the_lost_one(self):
        ok = [{"function": {"name": "edit_file", "arguments": {
            "path": "demo/calc.py", "old_text": "return a - b", "new_text": "return a + b"}}}]
        text, sent = await self.turn([("Prima modifica.\n" + self.CUT.split("\n", 1)[1], ok, "length"),
                                      ("Finito.", [], "stop")])
        self.assertEqual((self.ws / "demo" / "calc.py").read_text(encoding="utf-8"), GOOD)       # quella completa e' partita
        self.assertIn("mentre scrivevi una chiamata a edit_file", sent[1][-1]["content"])
        self.assertEqual(sent[1][-1]["role"], "user")

    async def test_cut_answer_without_a_call_is_marked_and_repetitions_are_removed(self):
        loop = "Analisi.\n" + "Leggo il file validatore.py attuale per vedere cosa c'e':\n" * 200
        text, _ = await self.turn([(loop, [], "length")])
        self.assertEqual(text.count("Leggo il file validatore.py"), 1)
        self.assertIn("frase ripetuta piu' volte: tolta", text)
        self.assertTrue(text.endswith("(risposta troncata dal limite di uscita)"))
        text, _ = await self.turn([("Risposta normale, " * 30, [], "stop")])                       # non tagliata: intatta
        self.assertEqual(text.count("Risposta normale"), 30)

    def test_cut_call_and_squeeze(self):
        self.assertIsNone(server.cut_call("testo normale con <b>tag</b>"))
        self.assertEqual(server.cut_call("Prima.\n\n<tool_call>\n<function=write_file>\n<parameter=path>"), ("Prima.", "write_file"))
        self.assertEqual(server.cut_call("<function=run_command"), None)
        self.assertEqual(server.cut_call("x <tool_call>\n{\"name\": \"edit"), ("x", "uno strumento"))
        self.assertEqual(server.squeeze("a b c. " * 3), "a b c. " * 3)                             # frasi corte: non toccate
        s = server.squeeze("Inizio. " + "Questa frase si ripete identica. " * 8 + "Fine.")
        self.assertEqual(s.count("Questa frase si ripete identica"), 1)
        self.assertTrue(s.startswith("Inizio.") and s.endswith("Fine."))
        self.assertLess(len(s), 110)

    async def test_words_only_approval_is_settled_in_one_more_reviewer_turn(self):
        seen = await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": GOOD, "demo/test_calc.py": TEST}),
            ("Revisore", "Ho eseguito i test, passano tutti. Il lavoro e' conforme.", None),
            ("Revisore", "[FATTO] calc.py e i test sono conformi alla consegna.", None)])
        self.assertIn("[Sistema]: CONTROLLO AUTOMATICO DEI TEST: Controllo test superato: demo: 1 test passati", seen[3][1])
        self.assertEqual(self.gates(), [(GATE_REVIEW, True), (GATE_DONE, True)])
        self.assertEqual(self.s.brain.outcome["type"], "result")
        self.assertEqual((self.s.task_gate, self.s.task_gate_why), (True, GATE_DONE))

    async def test_task_halted_by_the_selection_is_still_judged_by_the_tests(self):
        same = "Ho eseguito i test, passano tutti. Il lavoro e' conforme alla consegna, per me va bene."
        await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": GOOD, "demo/test_calc.py": TEST}),
            ("Revisore", same, None),
            ("Revisore", same, None)])                                   # si ripete: la Selezione ferma il compito
        self.assertEqual(self.s.brain.outcome["from"], "Selezione")
        self.assertEqual(self.gates(), [(GATE_REVIEW, True), (GATE_END, True)])
        self.assertEqual((self.s.task_gate, self.s.task_gate_why), (True, GATE_END))
        self.assertIn("Controllo finale (compito fermato senza [FATTO]). Controllo test superato", self.notes())
        self.assertNotIn("Compito completato e verificato dal Revisore", self.notes())   # non l'ha chiuso il Revisore

    async def test_turn_limit_with_failing_tests_gets_a_negative_verdict(self):
        await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": BAD, "demo/test_calc.py": TEST})], turns=2)
        self.assertIsNone(self.s.brain.outcome)                          # limite di turni: nessun messaggio finale
        self.assertEqual(self.gates(), [(GATE_END, False)])
        self.assertEqual((self.s.task_gate, self.s.task_gate_why), (False, GATE_END))
        self.assertIn("Controllo finale (compito fermato senza [FATTO]). Controllo automatico dei test non superato", self.notes())
        self.assertEqual([e for e in self.s.transcript if e.get("per_agenti")], [])   # nessun agente deve leggerlo

    async def test_turn_limit_with_passing_tests_is_recorded_as_verified_by_the_final_check(self):
        self.turns = 2
        await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "scritto", {"demo/calc.py": GOOD, "demo/test_calc.py": TEST})], turns=2)
        self.assertEqual(self.gates(), [(GATE_END, True)])
        self.s.run_project = "demo"                                      # come quando il compito viene dalla coda
        self.s.project_done("t", "limite turni", 1.0)
        rec = self.s.project_last["demo"]
        self.assertEqual((rec["esito"], rec["verified"], rec["controllo"]), ("limite turni", True, GATE_END))

    async def test_a_question_to_the_moderator_gets_no_final_check(self):
        await self.run_task([
            ("Architetto", "piano", None),
            ("Coder", "@Moderatore la somma deve accettare anche le stringhe?", {"demo/calc.py": BAD, "demo/test_calc.py": TEST})])
        self.assertEqual(self.s.brain.outcome["type"], "signal")
        self.assertEqual(self.gates(), [])
        self.assertIsNone(self.s.task_gate)

    async def test_no_python_touched_means_no_verdict_and_no_notice(self):
        await self.run_task([("Architetto", "piano", None), ("Coder", "ho solo letto", None)], turns=2)
        self.assertEqual(self.gates(), [(GATE_END, True)])               # il controllo guarda, ma non c'e' nulla
        self.assertIsNone(self.s.task_gate)
        self.assertNotIn("Controllo finale", self.notes())
        self.assertEqual(self.asked, [])


if __name__ == "__main__":
    unittest.main()
