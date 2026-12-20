"""Approvazione automatica dei comandi (tasto del Moderatore nell'interfaccia): regola e comportamento del server.

Nessun modello e nessuna rete. Stato, sessioni, istantanee e config.json vanno in una cartella temporanea, cosi'
i test non toccano i file veri (in particolare swarm/config.json, che l'interruttore riscrive).
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_approva -v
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

from core import approval, stages  # noqa: E402
from core import events as eventlog  # noqa: E402
import lotto  # noqa: E402
import server  # noqa: E402

CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))

APPROVED = [
    "python -m unittest",
    "python -m unittest -v test_rubrica",
    'python -m unittest discover -s . -p "test*.py"',
    "py -m unittest",
    "python.exe test_rubrica.py",
    "python -B -X utf8 test_rubrica.py -v",
    "python -m pytest -q",
    "python -m py_compile rubrica.py",
    "python --version",
]
REFUSED = [
    'python -c "import os"',
    "python -m pip install requests",
    "pip install requests",
    "python -m http.server",
    'python -m timeit "import os"',
    "python",
    "python -i",
    "python -",
    "python a.txt",
    'python "a.py',
    "python ..\\..\\fuori.py",
    "python C:\\Windows\\Temp\\x.py",
    "python a.py && del b",
    "python a.py; del b",
    "python a.py > out.txt",
    "python a.py | more",
    "python $(Get-Content x)",
    "Remove-Item -Recurse .",
    "Set-Content rubrica.py 'print(1)'",
    "echo ciao",
    "git push",
    "",
]


# ------------------------------------------------------------------ la regola
class TestRegola(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "workspace"
        (self.ws / "rubrica").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def decide(self, cmd, agent="Coder", cwd=None, risk=None):
        return approval.decide(agent, cmd, str(cwd or self.ws / "rubrica"), risk, self.ws)

    def test_approves_simple_python_in_the_project(self):
        for cmd in APPROVED:
            self.assertTrue(self.decide(cmd)[0], cmd)

    def test_refuses_everything_else(self):
        for cmd in REFUSED:
            ok, why = self.decide(cmd)
            self.assertFalse(ok, cmd)
            self.assertTrue(why, cmd)

    def test_cd_forms_written_by_the_agents(self):
        for cmd in ("cd rubrica; python -m unittest", "cd rubrica; if ($?) { python -m unittest test_x.TestY.test_z }",
                    "cd rubrica; python test_rubrica.py"):
            self.assertTrue(self.decide(cmd, cwd=self.ws)[0], cmd)
        for cmd in ("cd ..\\..; python a.py", "cd rubrica; if ($?) { python a.py; del b }",
                    'cd rubrica; if ($?) { python -c "import os" }', "cd rubrica; python -m pip install x",
                    "cd C:\\Windows; python a.py", 'cd "C:\\Windows"; python a.py',
                    'cd "$(Remove-Item x)"; python -m unittest', 'cd "`calc`"; python -m unittest',
                    "cd rubrica; cd ..\\..; python a.py"):
            self.assertFalse(self.decide(cmd, cwd=self.ws)[0], cmd)

    def test_absolute_cd_inside_the_workspace(self):
        """Visto dal vivo: gli agenti scrivono spesso il cd con il percorso intero della cartella del progetto."""
        proj = self.ws / "rubrica"
        for cmd in (f"cd {proj}; if ($?) {{ python -m unittest -v test_acc_x }}", f'cd "{proj}"; python -m unittest',
                    f"cd '{proj}'; python test_rubrica.py"):
            self.assertTrue(self.decide(cmd, cwd=self.ws)[0], cmd)
        self.assertFalse(self.decide(f"cd {self.ws.parent}; python a.py", cwd=self.ws)[0])

    def test_working_folder_outside_the_workspace_is_refused(self):
        self.assertFalse(self.decide("python -m unittest", cwd=Path(self.tmp.name))[0])
        self.assertFalse(self.decide("python -m unittest", cwd=ROOT)[0])

    def test_amigdala_block_is_always_refused(self):
        block = {"final": "BLOCK"}
        self.assertFalse(self.decide("python -m unittest", risk=block)[0])
        self.assertFalse(self.decide("python -m unittest", agent="Controllo test", risk=block)[0])
        self.assertTrue(self.decide("python -m unittest", risk={"final": "ALLOW"})[0])
        self.assertTrue(self.decide("python -m unittest", risk={"final": None})[0])

    def test_server_checks_are_approved(self):
        self.assertTrue(self.decide("qualunque testo scritto dal server", agent="Controllo test")[0])
        stage = {"accettazione": "test_acc_genoma.py"}       # la richiesta di accettazione di una tappa (FA-06)
        self.assertTrue(self.decide(stages.display(stage), agent="Accettazione tappa")[0])

    def test_a_model_cannot_borrow_the_name_of_a_server_check(self):
        self.assertFalse(self.decide("pip install x", agent="Coder")[0])
        self.assertFalse(self.decide("pip install x", agent="Accettazione tappa")[0])

    def test_never_wider_than_the_pilot_rule(self):
        """Cio' che approva questa regola lo approva anche il pilota dei lotti (bench/lotto.py)."""
        for cmd in APPROVED + REFUSED:
            if self.decide(cmd)[0]:
                self.assertTrue(lotto.decide("Coder", cmd, str(self.ws / "rubrica"), None, self.ws)[0], cmd)


# ------------------------------------------------------------------ il server
class TestServer(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.ws = self.base / "workspace"
        (self.ws / "demo").mkdir(parents=True)
        (self.base / "sessions").mkdir()
        mem = self.base / "memory"
        self.cfg_path = self.base / "config.json"
        self.patches = [mock.patch.object(server, n, v) for n, v in (
            ("SESS_DIR", self.base / "sessions"), ("SNAP_DIR", self.base / "snapshots"),
            ("PROJECTS_PATH", mem / "progetti.jsonl"), ("MEMORY_PATH", mem / "episodes.jsonl"),
            ("STATE_PATH", mem / "stato.json"), ("PROPOSALS_PATH", mem / "proposte.json"),
            ("PLANS_DIR", self.base / "piani"), ("STAGES_PATH", mem / "tappe.json"),
            ("CFG_PATH", self.cfg_path), ("load_cfg", self.load_cfg))]
        for p in self.patches:
            p.start()
        self.s = server.Swarm()
        self.snaps, self.sent = [], []

        async def snapshot(label):
            self.snaps.append(label)

        async def broadcast(msg):
            self.sent.append(msg)
        self.s.take_snapshot = snapshot
        self.s.broadcast = broadcast
        self.risk()

    def load_cfg(self):
        cfg = json.loads(json.dumps(CFG))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)],
                   auto_approve_commands=False)
        return cfg

    async def asyncTearDown(self):
        self.s.shutting_down = True
        await self.s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def risk(self, **kw):
        risk = {"rule": None, "rule_why": "", "llm": None, "llm_why": "", "final": "ALLOW", "auto_block": False}
        risk.update(kw)

        async def assess(command, cwd=None):
            return dict(risk)
        self.s.assess_command = assess

    def ask(self, command, agent="Coder"):
        return asyncio.create_task(self.s.request_approval(agent, command, str(self.ws / "demo")))

    async def pending(self, n):
        for _ in range(500):
            if len(self.s.approvals) == n:
                return
            await asyncio.sleep(0.01)
        self.fail(f"attese {n} richieste in sospeso, trovate {len(self.s.approvals)}")

    def events(self, kind):
        return [r for r in eventlog.load(self.s.events.path) if r.get("ev") == kind]

    async def test_off_by_default_and_the_moderator_answers(self):
        self.assertFalse(self.s.cfg["auto_approve_commands"])
        t = self.ask("python -m unittest")
        await self.pending(1)
        ap = next(iter(self.s.approvals.values()))
        ap["future"].set_result((True, ""))
        self.assertEqual(await t, (True, ""))
        self.assertEqual(self.events("auto_approval"), [])

    async def test_on_approves_simple_python_without_asking(self):
        await self.s.set_auto_approve(True, "Moderatore")
        self.assertEqual(await self.ask("python -m unittest -v test_demo"), (True, ""))
        self.assertEqual(self.s.approvals, {})
        self.assertEqual(len(self.snaps), 1)                     # istantanea prima del comando, come a mano
        ev = self.events("auto_approval")
        self.assertEqual([(e["agent"], e["ok"]) for e in ev], [("Coder", True)])

    async def test_on_refuses_other_commands_with_a_note_for_the_agent(self):
        await self.s.set_auto_approve(True, "Moderatore")
        for cmd in ("python -m pip install requests", 'python -c "open(1)"', "Set-Content demo.py 'x'"):
            ok, note = await self.ask(cmd, agent="Revisore")
            self.assertFalse(ok, cmd)
            self.assertIn("approvazione automatica", note)
            self.assertIn("strumenti di scrittura", note)
        self.assertEqual(self.s.approvals, {})                   # lo swarm non resta fermo ad aspettare
        self.assertEqual(self.snaps, [])
        warns = [e for e in self.s.transcript if e.get("level") == "warn" and "rifiutato a Revisore" in e.get("text", "")]
        self.assertEqual(len(warns), 3)                          # il Moderatore vede che cosa e' stato rifiutato
        self.assertEqual([e["ok"] for e in self.events("auto_approval")], [False, False, False])

    async def test_on_does_not_run_what_the_amigdala_allows_but_the_rule_does_not(self):
        """Prima l'opzione approvava tutto cio' che l'Amigdala lasciava passare: ora decide la regola."""
        self.risk(final="ALLOW", llm="ALLOW")
        await self.s.set_auto_approve(True, "Moderatore")
        self.assertFalse((await self.ask("Remove-Item -Recurse .\\vecchi"))[0])

    async def test_amigdala_blocks_stay(self):
        await self.s.set_auto_approve(True, "Moderatore")
        self.risk(final="BLOCK", rule="BLOCK", rule_why="cancellazione ricorsiva", auto_block=True)
        ok, note = await self.ask("python -m unittest")
        self.assertFalse(ok)
        self.assertIn("Bloccato dall'Amigdala", note)
        self.risk(final="BLOCK", llm="BLOCK")                    # parere del modello, senza regola
        ok, note = await self.ask("python -m unittest")
        self.assertFalse(ok)
        self.assertIn("BLOCK", note)
        self.assertEqual(self.snaps, [])

    async def test_server_checks_pass(self):
        await self.s.set_auto_approve(True, "Moderatore")
        self.assertEqual(await self.ask("python -m unittest discover -v", agent="Controllo test"), (True, ""))
        self.assertEqual(await self.ask("python -m unittest -v test_acc_demo", agent="Accettazione tappa"), (True, ""))

    async def test_turning_on_answers_the_requests_already_waiting(self):
        good, bad = self.ask("python -m unittest"), self.ask("pip install requests")
        await self.pending(2)
        await self.s.set_auto_approve(True, "Moderatore")
        self.assertEqual(await good, (True, ""))
        ok, note = await bad
        self.assertFalse(ok)
        self.assertIn("approvazione automatica", note)
        self.assertEqual(self.s.approvals, {})

    async def test_turning_off_goes_back_to_asking(self):
        await self.s.set_auto_approve(True, "Moderatore")
        await self.s.set_auto_approve(False, "Moderatore")
        t = self.ask("python -m unittest")
        await self.pending(1)
        next(iter(self.s.approvals.values()))["future"].set_result((False, "no"))
        self.assertEqual(await t, (False, "no"))

    async def test_switch_is_saved_shown_and_logged(self):
        await self.s.set_auto_approve(True, "Moderatore")
        self.assertIs(json.loads(self.cfg_path.read_text(encoding="utf-8"))["auto_approve_commands"], True)
        cfgs = [m for m in self.sent if m.get("type") == "config"]
        self.assertIs(cfgs[-1]["cfg"]["auto_approve_commands"], True)
        await self.s.set_auto_approve(False, "Moderatore")
        self.assertIs(json.loads(self.cfg_path.read_text(encoding="utf-8"))["auto_approve_commands"], False)
        self.assertEqual([(e["on"], e["why"]) for e in self.events("auto_approve")],
                         [(True, "Moderatore"), (False, "Moderatore")])

    async def test_feed_lines(self):
        v = self.s.view
        a = v.apply({"ev": "auto_approve", "ts": 1.0, "on": True, "why": "Moderatore"})
        self.assertEqual((a["k"], a["text"]), ("nota", "Approvazione automatica accesa: Moderatore"))
        b = v.apply({"ev": "auto_approval", "ts": 2.0, "agent": "Coder", "command": "python -m unittest", "ok": True})
        self.assertEqual(b["k"], "approvato")
        c = v.apply({"ev": "auto_approval", "ts": 3.0, "agent": "Coder", "command": "pip install x", "ok": False,
                     "why": "non e' un solo comando python"})
        self.assertEqual(c["k"], "rifiutato")
        self.assertIn("non e' un solo comando python", c["text"])


if __name__ == "__main__":
    unittest.main()
