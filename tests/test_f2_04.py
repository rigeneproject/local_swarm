"""F2-04: vista del cervello, chat diretta con un agente, cartella condivisa e coda dei progetti.

Nessun modello: le chiamate a Ollama sono sostituite da risposte finte. Sessioni, eventi ed esiti dei progetti
vanno in una cartella temporanea, cosi' i test non lasciano file in sessions/ o memory/.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_f2_04 -v
"""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

sys.path.insert(0, str(ROOT / "bench"))

from core import brainview, projects  # noqa: E402
from core.brain import load_config  # noqa: E402
from core.connectome import MODERATORE, Connectome  # noqa: E402
import lotto  # noqa: E402
import server  # noqa: E402

CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
BRAIN = load_config(ROOT / "swarm" / "brain.json", CFG["agents"])


class TestStruttura(unittest.TestCase):
    def setUp(self):
        from core.brain import Brain
        from core.events import EventLog

        async def nobody(agent, env):
            return ""
        self.brain = Brain(BRAIN, CFG["agents"], EventLog(None), nobody)
        self.s = brainview.structure(self.brain.cfg, self.brain.agents(), self.brain.profiles)
        self.nodes = {n["name"]: n for n in self.s["nodes"]}
        self.edges = {(e["from"], e["to"]): e for e in self.s["edges"]}

    def test_nodes(self):
        self.assertEqual(set(self.nodes), {MODERATORE, *self.brain.areas})
        self.assertEqual(self.nodes["Esecutivo"]["agent"], "Architetto")
        self.assertEqual(self.nodes["Cervelletto"]["model"], "glm-4.7-flash:latest")
        self.assertEqual(self.nodes["Cervelletto"]["tools"], ["list_dir", "read_file", "search_files", "run_command"])
        self.assertEqual(self.nodes["Linguaggio"]["kind"], "inactive")
        self.assertTrue(self.nodes["Talamo"]["entry"])
        self.assertEqual(self.nodes["Talamo"]["model"], "qwen3-coder:30b")   # classificatore, profilo Coder
        self.assertNotIn("agent", self.nodes["Memoria"])

    def test_edges_are_exactly_the_connectome(self):
        """La vista non inventa e non perde connessioni rispetto a quelle che il bus applica."""
        con = Connectome(list(self.brain.areas), self.brain.cfg["connectome"])
        self.assertEqual(set(self.edges), set(con.edges))

    def test_wild_and_types(self):
        self.assertFalse(self.edges[("Talamo", "Esecutivo")]["wild"])
        self.assertTrue(self.edges[("Selezione", "Esecutivo")]["wild"])
        self.assertFalse(self.edges[("Esecutivo", "Memoria")]["wild"])     # dichiarata anche in modo esplicito
        self.assertTrue(self.edges[("Cervelletto", "Memoria")]["wild"])
        self.assertIsNone(self.edges[("Talamo", "Esecutivo")]["types"])     # porta ogni tipo
        self.assertEqual(self.edges[("Amigdala", "Esecuzione")]["types"], ["review", "signal"])
        self.assertEqual(self.edges[("Omeostasi", MODERATORE)]["types"], ["error", "result", "signal"])
        self.assertEqual(self.edges[("Amigdala", "Esecuzione")]["kinds"], ["inibitoria"])


class TestVista(unittest.TestCase):
    def setUp(self):
        self.v = brainview.BrainView(["Talamo", "Esecutivo", "Esecuzione", "Cervelletto"])

    def sent(self, a, b, typ="task", edge="eccitatoria"):
        return {"ev": "sent", "ts": 10.0, "trace_id": "t", "edge": edge,
                "env": {"from": a, "to": b, "type": typ, "id": "x"}}

    def test_message_counts(self):
        m = self.v.apply(self.sent("Esecutivo/piano/Architetto", "Esecuzione"))
        self.assertEqual((m["k"], m["from"], m["to"]), ("msg", "Esecutivo", "Esecuzione"))
        self.v.apply(self.sent("Esecutivo/piano/Architetto", "Esecuzione"))
        c = self.v.counters()
        self.assertEqual(c["edges"]["Esecutivo>Esecuzione"], 2)
        self.assertEqual(c["areas"]["Esecutivo"]["out"], 2)
        self.assertEqual(c["areas"]["Esecuzione"]["in"], 2)
        self.assertIn("Esecutivo → Esecuzione", m["text"])

    def test_turn_gate_tool(self):
        self.v.apply({"ev": "turn", "ts": 1, "agent": "Esecuzione/coding/Coder", "model": "m", "seconds": 12.4,
                      "tokens": 300})
        t = self.v.apply({"ev": "tool", "ts": 2, "agent": "Esecuzione/coding/Coder", "tool": "write_file"})
        self.assertTrue(t["quiet"])
        g = self.v.apply({"ev": "gate", "ts": 3, "ok": False, "projects": ["rubrica"]})
        a = self.v.counters()["areas"]["Esecuzione"]
        self.assertEqual((a["turns"], a["tokens"], a["tools"], a["seconds"]), (1, 300, 1, 12.4))
        self.assertEqual(self.v.gate, {"ok": 0, "ko": 1})
        self.assertIn("respinto", g["text"])
        self.assertEqual([f["k"] for f in self.v.feed], ["turn", "gate"])   # lo strumento non entra nel registro

    def test_quiet_and_unknown(self):
        self.assertIsNone(self.v.apply({"ev": "cpm", "ts": 1, "agree": True, "area": "Esecutivo"}))
        self.assertIsNone(self.v.apply({"ev": "selection", "ts": 1, "agent": "Coder", "stop": None}))
        self.assertIsNone(self.v.apply({"ev": "qualcosa_di_nuovo", "ts": 1}))
        self.assertIsNone(self.v.apply({"ts": 1}))
        m = self.v.apply({"ev": "cpm", "ts": 1, "agree": False, "area": "Esecutivo", "actual": "a", "candidate": "b"})
        self.assertIn("avrebbe proposto b", m["text"])

    def test_task_and_feed_limit(self):
        self.v.apply({"ev": "note", "ts": 1, "text": "compito ricevuto"})
        f = self.v.apply({"ev": "note", "ts": 2, "text": "fine compito", "esito": "result da Esecutivo", "secondi": 90})
        self.assertEqual(self.v.tasks, 1)
        self.assertEqual(f["k"], "fine")
        v = brainview.BrainView(["A", "B"], keep=5)
        for _ in range(20):
            v.apply(self.sent("A", "B"))
        self.assertEqual(len(v.snapshot()["feed"]), 5)
        json.dumps(v.snapshot())      # deve poter andare al browser cosi' com'e'


class TestProgetti(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "workspace"
        self.ws.mkdir()
        (self.ws / "alfa").mkdir()
        (self.ws / "alfa" / "compito.MD").write_text("Scrivi alfa.py con i test.", encoding="utf-8")
        (self.ws / "alfa" / "alfa.py").write_text("x = 1\n", encoding="utf-8")
        (self.ws / "alfa" / "test_alfa.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
        (self.ws / "beta").mkdir()
        (self.ws / "beta" / "note.txt").write_text("senza consegna", encoding="utf-8")
        (self.ws / ".replay").mkdir()
        (self.ws / ".replay" / "x.py").write_text("", encoding="utf-8")
        (self.ws / "__pycache__").mkdir()
        (self.ws / "sciolto.txt").write_text("file nella radice", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_list(self):
        items = {p["name"]: p for p in projects.list_projects(self.ws)}
        self.assertEqual(set(items), {"alfa", "beta"})            # niente cartelle nascoste, cache o file sciolti
        self.assertEqual((items["alfa"]["files"], items["alfa"]["tests"]), (3, 1))
        self.assertTrue(items["alfa"]["has_brief"])
        self.assertFalse(items["beta"]["has_brief"])

    def test_path_is_a_direct_child_only(self):
        for bad in ("..", "../workspace", "alfa/..", "alfa\\sub", ".replay", "__pycache__", "manca", "", "sciolto.txt",
                    str(self.ws / "alfa"), None, 3):
            self.assertIsNone(projects.project_path(self.ws, bad), bad)
        self.assertEqual(projects.project_path(self.ws, "alfa"), (self.ws / "alfa").resolve())

    def test_brief_and_text(self):
        self.assertEqual(projects.brief(self.ws, "alfa"), "Scrivi alfa.py con i test.")
        self.assertEqual(projects.brief(self.ws, "beta"), "")
        self.assertEqual(projects.brief(self.ws, "../alfa"), "")
        (self.ws / "alfa" / "compito.MD").write_text("x" * 9000, encoding="utf-8")
        self.assertEqual(len(projects.brief(self.ws, "alfa")), projects.MAX_BRIEF)
        t = projects.task_text("alfa", "fai questo")
        self.assertIn("«alfa»", t)
        self.assertTrue(t.endswith("fai questo"))

    def test_create(self):
        p = projects.create(self.ws, "gamma_2", "  Consegna.  ")
        self.assertEqual((p / projects.BRIEF).read_text(encoding="utf-8"), "Consegna.\n")
        for bad in ("Gamma", "1abc", "a", "con spazio", "../fuori", "x" * 41, "alfa-beta", ""):
            with self.assertRaises(projects.ProjectError, msg=bad):
                projects.create(self.ws, bad, "testo")
        with self.assertRaises(projects.ProjectError):
            projects.create(self.ws, "alfa", "testo")            # esiste gia': non si sovrascrive
        with self.assertRaises(projects.ProjectError):
            projects.create(self.ws, "delta", "   ")
        self.assertFalse((self.ws / "delta").exists())

    def test_outcomes(self):
        f = Path(self.tmp.name) / "memory" / "progetti.jsonl"
        self.assertEqual(projects.load_outcomes(f), {})
        projects.append_outcome(f, {"project": "alfa", "verified": False})
        projects.append_outcome(f, {"project": "beta", "verified": None})
        projects.append_outcome(f, {"project": "alfa", "verified": True})
        with f.open("a", encoding="utf-8") as fh:
            fh.write("riga rotta\n")
        out = projects.load_outcomes(f)
        self.assertEqual(out["alfa"]["verified"], True)          # vale l'ultimo
        self.assertEqual(set(out), {"alfa", "beta"})


class TestRegolaDelPilota(unittest.TestCase):
    """bench/lotto.py: cosa approva il pilota quando fa da Moderatore nel lotto di prova."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = (Path(self.tmp.name) / "workspace").resolve()
        (self.ws / "rubrica").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def ok(self, cmd, cwd=None, agent="Coder", risk=None):
        return lotto.decide(agent, cmd, str(cwd or self.ws / "rubrica"), risk, self.ws)[0]

    def test_simple_python_commands(self):
        for c in ("python -m unittest", 'python -m unittest discover -v -s . -p "test_*.py"', "python test_rubrica.py",
                  "py -3 conv_temp.py 100 C F", "python.exe -m unittest -v", "  python -m unittest  "):
            self.assertTrue(self.ok(c), c)
        self.assertTrue(self.ok("cd rubrica; python -m unittest", cwd=self.ws))

    def test_everything_else_is_refused(self):
        for c in ("python a.py; Remove-Item x", "python a.py | Out-File x", "python a.py > out.txt",
                  'python -c "import os"', "pip install requests", "Remove-Item -Recurse .", "python a.py && del b",
                  "python $(whoami)", "python a.py\nRemove-Item x", "pythonw a.py", "powershell python a.py",
                  "python `whoami`", "python {a}", "cd rubrica; Remove-Item x", "cd rubrica; python a.py; del b", ""):
            self.assertFalse(self.ok(c), c)

    def test_work_folder_must_be_inside_the_workspace(self):
        self.assertFalse(self.ok("python a.py", cwd=self.ws.parent))
        self.assertFalse(self.ok("cd ..\\..; python a.py", cwd=self.ws / "rubrica"))
        self.assertFalse(self.ok("cd ..; python a.py", cwd=self.ws))
        self.assertTrue(self.ok("cd ..; python a.py", cwd=self.ws / "rubrica"))      # resta nel workspace

    def test_gate_and_amigdala(self):
        shown = "python -m unittest discover -v -s . -t .  (nella cartella rubrica)"
        self.assertFalse(self.ok(shown))                                   # da un agente: no
        self.assertTrue(self.ok(shown, agent="Controllo test"))            # dal controllo dei test del server: si'
        self.assertFalse(self.ok("python -m unittest", risk={"final": "BLOCK"}))
        self.assertFalse(self.ok(shown, agent="Controllo test", risk={"final": "BLOCK"}))
        self.assertTrue(self.ok("python -m unittest", risk={"final": "ASK"}))

    def test_cd_and_python_as_translated_for_powershell(self):
        # `cd rubrica && python -m unittest` arriva dal server gia' tradotto cosi' (tools.py)
        self.assertTrue(self.ok("cd rubrica; if ($?) { python -m unittest test_rubrica }", cwd=self.ws))
        self.assertTrue(self.ok("cd rubrica; if ($?) { python -m unittest test_rubrica -v }", cwd=self.ws))
        for c in ("cd rubrica; if ($?) { Remove-Item x }", "cd rubrica; if ($?) { python a.py }; del b",
                  'cd rubrica; if ($?) { python -c "import os" }', "cd rubrica; if ($?) { python a.py; del b }",
                  "cd rubrica; if ($?) { python a.py } else { del b }", "cd ..; if ($?) { python a.py }"):
            self.assertFalse(self.ok(c, cwd=self.ws), c)

    def test_outside_reads(self):
        ws = str(lotto.WS)
        evs = [{"ev": "tool", "tool": "read_file", "args": f"path='{ws}\\\\saldo\\\\saldo.py'"},
               {"ev": "tool", "tool": "read_file", "args": "path='saldo/saldo.py'"},
               {"ev": "tool", "tool": "run_command",       # 'VX:\' in una stringa non e' un percorso
                "args": "command='python -c \"print(\\'Testing VX:\\'', cwd='romani'"},
               {"ev": "turn", "args": "C:\\\\altro"}]
        self.assertEqual(lotto.outside_reads(evs), [])
        evs.append({"ev": "tool", "tool": "read_file", "args": "path='C:\\\\Users\\\\x\\\\ref_l1\\\\saldo.py'"})
        self.assertEqual(len(lotto.outside_reads(evs)), 1)


class FakeWS:
    def __init__(self):
        self.sent = []

    async def send_text(self, data):
        self.sent.append(json.loads(data))


class TestServer(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.ws = base / "workspace"
        self.ws.mkdir()
        self.patches = [mock.patch.object(server, "SESS_DIR", base / "sessions"),
                        mock.patch.object(server, "PROJECTS_PATH", base / "memory" / "progetti.jsonl"),
                        mock.patch.object(server, "MEMORY_PATH", base / "memory" / "episodes.jsonl"),
                        mock.patch.object(server, "STATE_PATH", base / "memory" / "stato.json"),
                        mock.patch.object(server, "PROPOSALS_PATH", base / "memory" / "proposte.json")]
        for p in self.patches:
            p.start()
        (base / "sessions").mkdir()
        self.s = server.Swarm()
        self.s.cfg = dict(self.s.cfg, workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)])
        self.s.tools.cfg = self.s.cfg

        async def no_model(model):
            self.s.loaded_model = model
        self.s.ensure_model = no_model
        self.replies = []

        async def chat(a, msgs, eid, use_tools, think=None):
            self.calls.append({"agent": a["name"], "msgs": msgs, "tools": a.get("tools"), "use_tools": use_tools})
            return self.replies.pop(0)
        self.calls = []
        self.s.chat = chat

    async def asyncTearDown(self):
        if self.s.run_task:
            self.s.run_task.cancel()
        await self.s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    async def wait_idle(self):
        for _ in range(400):
            if self.s.run_task is None and self.s.queue_task is None:
                return
            await asyncio.sleep(0.01)
        self.fail("lo swarm non torna libero")

    def test_direct_agent_is_read_only(self):
        self.assertEqual(self.s.direct_agent("Coder")["tools"], ["list_dir", "read_file", "search_files"])
        self.assertEqual(self.s.direct_agent("Revisore")["tools"], ["list_dir", "read_file", "search_files"])
        self.assertEqual(self.s.direct_agent("Revisore")["model"], "glm-4.7-flash:latest")
        self.assertIsNone(self.s.direct_agent("Nessuno"))
        # il profilo dell'area non viene toccato: nel compito di gruppo il Revisore esegue ancora i test
        rev = next(a for a in self.s.brain.agents() if a["name"] == "Revisore")
        self.assertIn("run_command", rev["tools"])

    async def test_direct_chat_stays_out_of_the_group(self):
        self.s.transcript += [
            {"id": "1", "kind": "user", "text": "compito di gruppo", "trace_id": "t1"},
            {"id": "2", "kind": "agent", "agent": "Coder", "text": "fatto il lavoro", "trace_id": "t1", "tools": []},
        ]
        self.replies = [("Risposta a tu per tu.", "", [])]
        await self.s.user_message("perche' hai scelto unittest?", channel="Coder")
        await self.wait_idle()
        direct = [e for e in self.s.transcript if e.get("channel") == "Coder"]
        self.assertEqual([(e["kind"], e["text"]) for e in direct],
                         [("user", "perche' hai scelto unittest?"), ("agent", "Risposta a tu per tu.")])
        self.assertIsNone(self.s.run_channel)
        call = self.calls[0]
        self.assertEqual(call["tools"], ["list_dir", "read_file", "search_files"])
        text = json.dumps(call["msgs"], ensure_ascii=False)
        self.assertIn("chat diretta", text)
        self.assertNotIn("compito di gruppo", text)               # la storia del gruppo non entra
        # e la chat diretta non entra nella storia del gruppo
        n = len(self.s.transcript)
        group = json.dumps(self.s.history_for("Coder", n, "t1") + self.s.history_for("Coder", n), ensure_ascii=False)
        self.assertNotIn("tu per tu", group)
        self.assertNotIn("unittest?", group)
        self.assertEqual(self.s.direct_history("Coder", n)[0], {"role": "user", "content": "perche' hai scelto unittest?"})
        self.assertEqual(self.s.events.events[-1]["ev"], "direct")
        self.assertEqual(self.s.events.events[-1]["agent"], "Coder")

    async def test_direct_chat_cannot_write_or_run(self):
        target = self.ws / "nuovo.py"
        self.replies = [("", "", [{"function": {"name": "write_file", "arguments": {"path": "nuovo.py", "content": "x"}}},
                                  {"function": {"name": "run_command", "arguments": {"command": "python -V"}}}]),
                        ("Non posso scrivere da qui.", "", [])]
        await self.s.user_message("crea nuovo.py", channel="Coder")
        await self.wait_idle()
        entry = self.s.transcript[-1]
        self.assertEqual(entry["channel"], "Coder")
        self.assertEqual(len(entry["tools"]), 2)
        for t in entry["tools"]:
            self.assertTrue(t["result"].startswith("ERRORE:"), t)
            self.assertIn("chat diretta", t["result"])
        self.assertFalse(target.exists())
        self.assertEqual(self.s.approvals, {})                    # nessun comando e' arrivato all'approvazione

    async def test_busy_when_the_other_channel_is_running(self):
        hold = asyncio.Event()

        async def running():
            await hold.wait()
        ws = FakeWS()
        self.s.run_task = asyncio.create_task(running())          # compito di gruppo in corso
        n = len(self.s.transcript)
        await self.s.user_message("domanda", channel="Coder", ws=ws)
        self.assertEqual(len(self.s.transcript), n)               # niente entra nella trascrizione
        self.assertEqual((ws.sent[0]["type"], ws.sent[0]["text"], ws.sent[0]["channel"]), ("busy", "domanda", "Coder"))
        self.s.run_channel = "Revisore"                           # ora e' in corso una chat diretta
        await self.s.user_message("compito per il gruppo", ws=ws)
        self.assertEqual(len(self.s.transcript), n)
        self.assertEqual(ws.sent[1]["type"], "busy")
        await self.s.user_message("altra domanda", channel="Nessuno", ws=ws)
        self.assertIn("Nessun agente", ws.sent[2]["why"])
        hold.set()
        await self.s.run_task
        self.s.run_task, self.s.run_channel = None, None

    async def test_queue_runs_one_project_at_a_time(self):
        for name, brief_text in (("alfa", "Consegna alfa"), ("beta", "Consegna beta"), ("vuoto", None)):
            (self.ws / name).mkdir()
            if brief_text:
                (self.ws / name / "COMPITO.md").write_text(brief_text, encoding="utf-8")
        seen, overlap = [], []

        async def fake_bus(text, ent):
            overlap.append(self.s.run_project)
            await asyncio.sleep(0.02)
            self.s.task_gate = self.s.run_project == "alfa"
            self.s.project_done("tr-" + self.s.run_project, "result da Esecutivo", 1.2)
            self.s.run_task = None

        async def fake_message(text, target="auto", channel=None, project=None, ws=None):
            seen.append((project, text))
            self.s.run_task = asyncio.create_task(fake_bus(text, None))
        self.s.user_message = fake_message
        added, skipped = await self.s.queue_add(["alfa", "vuoto", "../alfa", "beta", "alfa", 7])
        self.assertEqual(added, 2)
        self.assertEqual(len(skipped), 4)
        self.assertEqual(self.s.queue, ["alfa", "beta"])
        await self.wait_idle()
        self.assertEqual([p for p, _ in seen], ["alfa", "beta"])
        self.assertEqual(overlap, ["alfa", "beta"])
        self.assertIn("Consegna alfa", seen[0][1])
        self.assertIsNone(self.s.run_project)
        self.assertEqual(self.s.project_last["alfa"]["verified"], True)
        self.assertEqual(self.s.project_last["beta"]["verified"], False)
        saved = projects.load_outcomes(server.PROJECTS_PATH)
        self.assertEqual(saved["beta"]["trace_id"], "tr-beta")
        payload = await self.s.projects_payload()
        self.assertEqual([p["name"] for p in payload["items"]], ["alfa", "beta", "vuoto"])
        self.assertEqual(payload["items"][0]["last"]["esito"], "result da Esecutivo")
        json.dumps(payload)

    async def test_events_reach_the_view(self):
        pump = asyncio.create_task(self.s.event_pump())
        ws = FakeWS()
        self.s.clients.add(ws)
        self.s.events.emit("sent", "t", edge="eccitatoria", env={"from": "Talamo", "to": "Esecutivo", "type": "intent"})
        await asyncio.to_thread(self.s.events.emit, "gate", "t", ok=True, projects=["alfa"])   # da un altro thread
        for _ in range(100):
            if len(ws.sent) >= 2:
                break
            await asyncio.sleep(0.01)
        pump.cancel()
        self.assertEqual([m["ev"]["k"] for m in ws.sent], ["msg", "gate"])
        self.assertEqual(ws.sent[1]["counters"]["edges"]["Talamo>Esecutivo"], 1)
        self.assertEqual(ws.sent[1]["counters"]["gate"]["ok"], 1)

    def test_listener_errors_do_not_stop_the_log(self):
        def broken(rec):
            raise RuntimeError("vista rotta")
        log = server.LiveLog(None, broken)
        self.assertEqual(log.emit("note", "t", text="x")["ev"], "note")
        self.assertEqual(len(log.events), 1)


if __name__ == "__main__":
    unittest.main()
