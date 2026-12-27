"""FA-06: progetti a tappe (obiettivi a catena) e indicatore del progetto DOT->AGI.

Nessun modello: il lavoro dello swarm e' sostituito da una funzione che scrive i file nella cartella. I test di
accettazione veri del piano dot_agi girano contro le soluzioni di riferimento del Moderatore.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_tappe -v
"""
import asyncio
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import brainview, collaudo, stages  # noqa: E402
from tools import ToolError, Tools  # noqa: E402
import server  # noqa: E402

CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
PIANI = ROOT / "piani"

spec = importlib.util.spec_from_file_location("indicatore_dot_agi", PIANI / "dot_agi" / "indicatore.py")
ind = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ind)

GOOD = "def somma(a, b):\n    return a + b\n"
BAD = "def somma(a, b):\n    return a - b\n"
ACC = ("import unittest\nimport calc\n\n\nclass T(unittest.TestCase):\n    def test_somma(self):\n"
       "        self.assertEqual(calc.somma(2, 3), 5)\n\n    def test_zero(self):\n"
       "        self.assertEqual(calc.somma(0, 0), 0)\n")
ACC2 = ("import unittest\nimport testo\n\n\nclass T(unittest.TestCase):\n    def test_maiuscole(self):\n"
        "        self.assertEqual(testo.grida('a'), 'A')\n")


# FA-16: le tre parti che un Collaudatore finto scrive per la tappa T-3 (dopo.py)
DOPO_BRIEF = ("Scrivi dopo.py usando solo la libreria standard. Funzioni da scrivere:\n"
              "1. doppio(n) -> int: il doppio di un intero. TypeError se n non e' un intero (un booleano non e' un "
              "intero).\n"
              "2. pari(n) -> bool: True se l'intero n e' pari, False altrimenti. TypeError se n non e' un intero.\n"
              "3. limita(n, minimo, massimo) -> int: n riportato dentro l'intervallo chiuso [minimo, massimo]. "
              "ValueError se minimo e' maggiore di massimo.")
DOPO_REF = """def _intero(n):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("serve un intero")


def doppio(n):
    _intero(n)
    return n * 2


def pari(n):
    _intero(n)
    return n % 2 == 0


def limita(n, minimo, massimo):
    if minimo > massimo:
        raise ValueError("intervallo vuoto")
    if n < minimo:
        return minimo
    if n > massimo:
        return massimo
    return n
"""
DOPO_TEST = """import unittest
import dopo


class T(unittest.TestCase):
    def test_doppio(self):
        self.assertEqual(dopo.doppio(4), 8)

    def test_doppio_negativo(self):
        self.assertEqual(dopo.doppio(-3), -6)

    def test_doppio_non_intero(self):
        with self.assertRaises(TypeError):
            dopo.doppio("4")

    def test_doppio_booleano(self):
        with self.assertRaises(TypeError):
            dopo.doppio(True)

    def test_pari(self):
        self.assertIs(dopo.pari(10), True)

    def test_dispari(self):
        self.assertIs(dopo.pari(7), False)

    def test_pari_non_intero(self):
        with self.assertRaises(TypeError):
            dopo.pari(2.0)

    def test_limita_dentro(self):
        self.assertEqual(dopo.limita(5, 1, 9), 5)

    def test_limita_sotto_e_sopra(self):
        self.assertEqual((dopo.limita(-2, 1, 9), dopo.limita(40, 1, 9)), (1, 9))

    def test_limita_bordi(self):
        self.assertEqual((dopo.limita(1, 1, 9), dopo.limita(9, 1, 9)), (1, 9))

    def test_limita_intervallo_vuoto(self):
        with self.assertRaises(ValueError):
            dopo.limita(5, 9, 1)
"""


def tool_call(name, **args):
    return {"function": {"name": name, "arguments": args}}


def make_plan(plans: Path, name="demo", **kw):
    folder = plans / name
    (folder / "accettazione").mkdir(parents=True)
    (folder / "accettazione" / "test_acc_calc.py").write_text(ACC, encoding="utf-8")
    (folder / "accettazione" / "test_acc_testo.py").write_text(ACC2, encoding="utf-8")
    plan = {"progetto": name, "max_tentativi": 2, "tappe_per_avvio": 3, "tappe": [
        {"id": "T-1", "titolo": "Somma", "parametri": ["P01"], "consegna": "Scrivi calc.py con somma(a, b).",
         "file": ["calc.py"], "accettazione": "test_acc_calc.py"},
        {"id": "T-2", "titolo": "Maiuscole", "consegna": "Scrivi testo.py con grida(s).",
         "file": ["testo.py"], "accettazione": "test_acc_testo.py"},
        {"id": "T-3", "titolo": "Non ancora pronta", "consegna": "In programma.", "file": ["dopo.py"], "accettazione": None}]}
    plan.update(kw)
    (folder / "piano.json").write_text(json.dumps(plan), encoding="utf-8")
    return folder


class TestPiano(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.plans, self.ws = self.base / "piani", self.base / "ws"
        (self.ws / "demo").mkdir(parents=True)
        make_plan(self.plans)
        self.plan = stages.load_plan(self.plans, "demo")
        self.store = stages.StageStore(self.base / "memory" / "tappe.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_load(self):
        self.assertEqual([(t["id"], t["pronta"]) for t in self.plan["tappe"]], [("T-1", True), ("T-2", True), ("T-3", False)])
        self.assertEqual((self.plan["max_tentativi"], self.plan["tappe_per_avvio"], self.plan["timeout_s"]), (2, 3, 120))
        self.assertIsNone(stages.load_plan(self.plans, "altro"))
        for name in ("..", "demo/..", "", None, "demo\\accettazione"):
            self.assertIsNone(stages.load_plan(self.plans, name))

    def test_bad_plans(self):
        folder = self.plans / "demo"
        good = json.loads((folder / "piano.json").read_text(encoding="utf-8"))

        def broken(change):
            raw = json.loads(json.dumps(good))
            change(raw)
            with self.assertRaises(stages.PlanError):
                stages.check_plan(raw, folder, "demo")
        broken(lambda r: r.update(progetto="altro"))
        broken(lambda r: r.update(tappe=[]))
        broken(lambda r: r["tappe"][0].update(id="uno"))
        broken(lambda r: r["tappe"][1].update(id="T-1"))
        broken(lambda r: r["tappe"][0].update(file=["../fuori.py"]))
        broken(lambda r: r["tappe"][0].update(file=["C:\\x.py"]))
        broken(lambda r: r["tappe"][0].update(accettazione="..\\..\\x.py"))
        broken(lambda r: r["tappe"][0].update(accettazione="calc.py"))
        broken(lambda r: r["tappe"][0].update(titolo=" "))
        (folder / "piano.json").write_text("{", encoding="utf-8")
        with self.assertRaises(stages.PlanError):
            stages.load_plan(self.plans, "demo")

    def test_limits_fall_back_to_defaults(self):
        raw = json.loads((self.plans / "demo" / "piano.json").read_text(encoding="utf-8"))
        raw.update(max_tentativi=99, tappe_per_avvio=0, timeout_s="tanto")
        p = stages.check_plan(raw, self.plans / "demo", "demo")
        self.assertEqual((p["max_tentativi"], p["tappe_per_avvio"], p["timeout_s"]), (2, 2, 120))

    def test_stage_without_its_test_file_is_not_ready(self):
        (self.plans / "demo" / "accettazione" / "test_acc_testo.py").unlink()
        p = stages.load_plan(self.plans, "demo")
        self.assertEqual([t["pronta"] for t in p["tappe"]], [True, False, False])

    def test_position_walks_the_plan(self):
        pos = stages.position(self.plan, self.store)
        self.assertEqual((pos["stato"], pos["stage"]["id"], pos["n"], pos["done"], pos["total"]), ("aperta", "T-1", 1, 0, 3))
        self.store.record("demo", "T-1", False, "accettazione non superata")
        pos = stages.position(self.plan, self.store)
        self.assertEqual((pos["stato"], pos["tentativi"]), ("aperta", 1))
        self.assertEqual(self.store.last("demo", "T-1"), "accettazione non superata")
        self.store.record("demo", "T-1", False, "ancora no")
        pos = stages.position(self.plan, self.store)
        self.assertEqual((pos["stato"], pos["stage"]["id"]), ("bloccata", "T-1"))      # non salta alla tappa dopo
        self.assertIn("bloccata dopo 2 tentativi", stages.why_stopped(self.plan, pos))
        self.assertTrue(self.store.unblock("demo", "T-1"))
        self.assertEqual(stages.position(self.plan, self.store)["stato"], "aperta")
        self.store.record("demo", "T-1", True, trace="tr-1")
        self.assertFalse(self.store.unblock("demo", "T-1"))                              # una tappa chiusa non si riapre
        self.store.record("demo", "T-2", True)
        pos = stages.position(self.plan, self.store)
        self.assertEqual((pos["stato"], pos["stage"]["id"], pos["done"]), ("non pronta", "T-3", 2))
        self.assertIn("non ha ancora un criterio di accettazione", stages.why_stopped(self.plan, pos))
        again = stages.StageStore(self.base / "memory" / "tappe.json")                   # lo stato e' su disco
        self.assertTrue(again.done("demo", "T-1") and again.done("demo", "T-2"))
        s = stages.summary(self.plan, again)
        self.assertEqual((s["done"], s["total"], s["id"], s["stato"]), (2, 3, "T-3", "non pronta"))
        self.assertEqual([t["fatta"] for t in s["tappe"]], [True, True, False])
        self.assertNotIn("consegna", s["tappe"][0])

    def test_broken_state_file_is_set_aside(self):
        p = self.base / "memory" / "tappe.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{rotto", encoding="utf-8")
        self.assertEqual(stages.StageStore(p).data, {})
        self.assertTrue(p.with_name("tappe.rotto.json").exists())

    def test_prepare_restores_the_moderators_copy(self):
        t = self.plan["tappe"][0]
        dst = self.ws / "demo" / "test_acc_calc.py"
        self.assertTrue(stages.prepare(self.plan, t, self.ws))
        self.assertEqual(dst.read_text(encoding="utf-8"), ACC)
        self.assertFalse(stages.prepare(self.plan, t, self.ws))
        dst.write_text("import unittest\n", encoding="utf-8")                              # test svuotati dagli agenti
        self.assertTrue(stages.prepare(self.plan, t, self.ws))
        self.assertEqual(dst.read_text(encoding="utf-8"), ACC)

    def test_brief_names_stage_files_and_previous_failure(self):
        pos = stages.position(self.plan, self.store)
        text = stages.stage_brief("Regole generali.", self.plan, pos)
        for piece in ("Regole generali.", "TAPPA 1 di 3: T-1 - Somma", "Scrivi calc.py con somma(a, b).", "calc.py",
                      "test_acc_calc.py", "Fai solo questa tappa"):
            self.assertIn(piece, text)
        self.assertNotIn("tentativo", text)
        self.store.record("demo", "T-1", False, "FAIL: test_somma")
        pos = stages.position(self.plan, self.store)
        text = stages.stage_brief("Regole.", self.plan, pos, self.store.last("demo", "T-1"))
        self.assertIn("tentativo 2 di 2", text)
        self.assertIn("FAIL: test_somma", text)

    def test_reopen_puts_a_closed_stage_back(self):
        self.assertFalse(self.store.reopen("demo", "T-1", "x"))                          # non chiusa: nulla da riaprire
        self.store.record("demo", "T-1", False, "accettazione non superata")
        self.store.record("demo", "T-1", True, trace="tr-1")
        self.store.record("demo", "T-2", True, trace="tr-2")
        self.assertTrue(self.store.reopen("demo", "T-1", "Test rinforzati: mancava il caso dei numeri negativi."))
        pos = stages.position(self.plan, self.store)
        self.assertEqual((pos["stato"], pos["stage"]["id"], pos["tentativi"], pos["done"]), ("aperta", "T-1", 0, 1))
        self.assertTrue(self.store.done("demo", "T-2"))                                  # le altre restano chiuse
        brief = stages.stage_brief("Regole.", self.plan, pos, self.store.last("demo", "T-1"))
        self.assertIn("Nota del Moderatore su questa tappa:\nTest rinforzati", brief)
        self.assertNotIn("tentativo", brief)                                             # non e' un secondo tentativo
        again = stages.StageStore(self.base / "memory" / "tappe.json")                   # su disco, con la storia
        old = again.data["demo"]["riaperte"]
        self.assertEqual((len(old), old[0]["id"], old[0]["chiusura"]["trace"], old[0]["chiusura"]["tentativi"]),
                         (1, "T-1", "tr-1", 2))
        again.record("demo", "T-1", True, trace="tr-3")                                  # richiusa: la nota non serve piu'
        self.assertEqual(again.last("demo", "T-1"), "")
        self.assertEqual(stages.position(self.plan, again)["stage"]["id"], "T-3")
        self.assertEqual(len(again.data["demo"]["riaperte"]), 1)

    def test_acceptance(self):
        t = self.plan["tappe"][0]
        folder = self.ws / "demo"
        r = stages.acceptance(self.plan, t, self.ws)
        self.assertEqual((r["ok"], r["missing"]), (False, ["calc.py"]))
        (folder / "calc.py").write_text(GOOD, encoding="utf-8")
        r = stages.acceptance(self.plan, t, self.ws)
        self.assertEqual((r["ok"], r["passed"], r["expected"], r["bad"]), (True, 2, 2, []))
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["calc.py"])            # lavora su una copia
        (folder / "calc.py").write_text(BAD, encoding="utf-8")
        r = stages.acceptance(self.plan, t, self.ws)
        self.assertEqual((r["ok"], r["failed"], r["bad"]), (False, 1, ["test_somma"]))
        self.assertIn("test_somma", r["tail"])
        self.assertIn("non superata", r["why"])

    def test_acceptance_names_the_failing_tests_under_a_coloured_environment(self):
        """Dal vivo il server aveva FORCE_COLOR nell'ambiente: unittest colorava l'uscita e i nomi non si leggevano."""
        (self.ws / "demo" / "calc.py").write_text(BAD, encoding="utf-8")
        import os
        with mock.patch.dict(os.environ, {"FORCE_COLOR": "1"}):
            for k in ("NO_COLOR", "PYTHON_COLORS"):          # la shell dei test puo' averle: nasconderebbero il difetto
                os.environ.pop(k, None)
            r = stages.acceptance(self.plan, self.plan["tappe"][0], self.ws)
        self.assertEqual((r["ok"], r["failed"], r["bad"]), (False, 1, ["test_somma"]))
        self.assertNotIn("\x1b", r["tail"])

    def test_acceptance_uses_the_moderators_tests_not_the_workspace_copy(self):
        t = self.plan["tappe"][0]
        folder = self.ws / "demo"
        (folder / "calc.py").write_text(BAD, encoding="utf-8")
        (folder / "test_acc_calc.py").write_text(                                           # test addomesticati
            "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_somma(self):\n        pass\n\n"
            "    def test_zero(self):\n        pass\n", encoding="utf-8")
        self.assertFalse(stages.acceptance(self.plan, t, self.ws)["ok"])

    def test_code_that_hangs_is_stopped(self):
        raw = json.loads((self.plans / "demo" / "piano.json").read_text(encoding="utf-8"))
        raw["timeout_s"] = 10
        plan = stages.check_plan(raw, self.plans / "demo", "demo")
        plan["timeout_s"] = 2
        (self.ws / "demo" / "calc.py").write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
        r = stages.acceptance(plan, plan["tappe"][0], self.ws)
        self.assertFalse(r["ok"])
        self.assertIn("TIMEOUT", r["tail"])
        self.assertLess(r["seconds"], 20)


class TestRiapri(unittest.TestCase):
    """bench/riapri_tappa.py: una tappa chiusa torna da fare solo se il lavoro non supera i test di oggi."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        ws = self.root / "workspace"
        (ws / "demo").mkdir(parents=True)
        (self.root / "swarm").mkdir()
        (self.root / "swarm" / "config.json").write_text(json.dumps({"workspace": str(ws)}), encoding="utf-8")
        make_plan(self.root / "piani")
        (ws / "demo" / "calc.py").write_text(GOOD, encoding="utf-8")
        (ws / "demo" / "testo.py").write_text("def grida(s):\n    return s.upper()\n", encoding="utf-8")
        self.state = self.root / "memory" / "tappe.json"
        store = stages.StageStore(self.state)
        store.record("demo", "T-1", True, trace="tr-1")
        store.record("demo", "T-2", True, trace="tr-2")
        sp = importlib.util.spec_from_file_location("riapri_tappa", ROOT / "bench" / "riapri_tappa.py")
        self.tool = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(self.tool)

    def stronger(self):
        """Il Moderatore aggiunge due casi: uno il lavoro lo supera gia', l'altro no."""
        (self.root / "piani" / "demo" / "accettazione" / "test_acc_calc.py").write_text(
            ACC + "\n    def test_testo(self):\n        with self.assertRaises(TypeError):\n            calc.somma('a', 1)\n"
                  "\n    def test_booleano(self):\n        with self.assertRaises(TypeError):\n            calc.somma(True, 1)\n",
            encoding="utf-8")

    def test_work_that_passes_todays_tests_stays_closed(self):
        out = self.tool.riapri(self.root, "demo", ["T-1"], "Controllo.")
        self.assertIn("T-1: il lavoro nella cartella supera i test di oggi (2 su 2): resta chiusa.", out[0])
        self.assertTrue(stages.StageStore(self.state).done("demo", "T-1"))

    def test_stronger_tests_reopen_the_stage_and_name_what_fails(self):
        self.stronger()
        out = self.tool.riapri(self.root, "demo", ["T-1", "T-2"], "Aggiunto il caso dei booleani.")
        store = stages.StageStore(self.state)
        self.assertFalse(store.done("demo", "T-1"))
        self.assertTrue(store.done("demo", "T-2"))                                       # supera ancora i suoi test
        note = store.last("demo", "T-1")
        for piece in ("Tappa riaperta dal Moderatore", "Aggiunto il caso dei booleani.", "calc.py",
                      "non riscriverli da capo", "3 passati, 1 falliti", "Test non superati: test_booleano."):
            self.assertIn(piece, note)
        self.assertNotIn("test_testo", note)
        self.assertIn("T-1: riaperta.", out[0])
        self.assertIn("T-2: il lavoro nella cartella supera", out[1])
        self.assertEqual(out[-1], "Progetto demo: 1 tappe chiuse su 3; prossima: T-1 (aperta).")
        self.assertEqual(store.data["demo"]["riaperte"][0]["chiusura"]["trace"], "tr-1")

    def test_a_wrong_request_changes_nothing(self):
        self.stronger()
        before = self.state.read_text(encoding="utf-8")
        for project, sids in (("demo", ["T-9"]), ("demo", ["T-3"]), ("demo", ["T-1", "T-9"]), ("altro", ["T-1"])):
            with self.assertRaises(SystemExit):
                self.tool.riapri(self.root, project, sids, "x")
        self.assertEqual(self.state.read_text(encoding="utf-8"), before)

    def test_force_reopens_work_that_still_passes(self):
        self.tool.riapri(self.root, "demo", ["T-2"], "Da rifare con un altro metodo.", forza=True)
        store = stages.StageStore(self.state)
        self.assertFalse(store.done("demo", "T-2"))
        self.assertIn("riaperta lo stesso dal Moderatore", store.last("demo", "T-2"))

    def test_unblock_gives_new_attempts_and_says_what_still_fails(self):
        (self.root / "workspace" / "demo" / "nuovo.py").write_text("def f():\n    return 1\n", encoding="utf-8")
        plans = self.root / "piani" / "demo"
        raw = json.loads((plans / "piano.json").read_text(encoding="utf-8"))
        raw["tappe"][2].update(accettazione="test_acc_nuovo.py", file=["nuovo.py"])       # la terza tappa ora e' pronta
        (plans / "piano.json").write_text(json.dumps(raw), encoding="utf-8")
        (plans / "accettazione" / "test_acc_nuovo.py").write_text(
            "import unittest\nimport nuovo\n\n\nclass T(unittest.TestCase):\n"
            "    def test_due(self):\n        self.assertEqual(nuovo.f(), 2)\n"
            "    def test_tipo(self):\n        self.assertIsInstance(nuovo.f(), int)\n", encoding="utf-8")
        store = stages.StageStore(self.state)
        with self.assertRaises(SystemExit):                                             # non ancora bloccata
            self.tool.sblocca(self.root, "demo", ["T-3"], "x")
        store.record("demo", "T-3", False, "il controllo dei test del compito non e' passato")
        store.record("demo", "T-3", False, "il controllo dei test del compito non e' passato")
        plan = stages.load_plan(self.root / "piani", "demo")
        self.assertEqual(stages.position(plan, stages.StageStore(self.state))["stato"], "bloccata")
        with self.assertRaises(SystemExit):                                             # una tappa chiusa non si sblocca
            self.tool.sblocca(self.root, "demo", ["T-1"], "x")
        out = self.tool.sblocca(self.root, "demo", ["T-3"], "Riparti dalla versione di prima.")
        store = stages.StageStore(self.state)
        self.assertEqual(store.attempts("demo", "T-3"), 0)
        note = store.last("demo", "T-3")
        for piece in ("Tappa sbloccata dal Moderatore", "altri 2 tentativi", "Riparti dalla versione di prima.",
                      "nuovo.py", "non riscriverli da capo", "1 passati, 1 falliti", "Test non superati: test_due."):
            self.assertIn(piece, note)
        self.assertIn("T-3: sbloccata.", out[0])
        self.assertEqual(out[-1], "Progetto demo: 2 tappe chiuse su 3; prossima: T-3 (aperta).")
        brief = stages.stage_brief("Regole.", plan, stages.position(plan, store), note)
        self.assertIn("Nota del Moderatore su questa tappa:", brief)                     # non "esito del tentativo"

    def test_the_moderators_note_survives_an_attempt_without_a_verdict(self):
        """Dal vivo (20/12): dopo un tentativo chiuso senza verdetto la nota con i nomi dei test era sparita."""
        plan = stages.load_plan(self.root / "piani", "demo")
        store = stages.StageStore(self.state)
        store.reopen("demo", "T-2", "Aggiunto un caso: test_vuoto.")
        self.assertEqual(store.note("demo", "T-2"), "Aggiunto un caso: test_vuoto.")
        store.record("demo", "T-2", False, "il compito si e' chiuso senza un verdetto del controllo dei test")
        store = stages.StageStore(self.state)                                           # anche dopo un riavvio
        brief = stages.stage_brief("Regole.", plan, stages.position(plan, store), store.last("demo", "T-2"),
                                   store.note("demo", "T-2"))
        for piece in ("tentativo 2 di 2", "senza un verdetto", "Nota del Moderatore su questa tappa:", "test_vuoto"):
            self.assertIn(piece, brief)
        store.record("demo", "T-2", True, trace="tr-9")
        self.assertEqual(stages.StageStore(self.state).note("demo", "T-2"), "")          # a tappa chiusa la nota va via

    def test_note_only_keeps_the_attempts(self):
        self.stronger()
        store = stages.StageStore(self.state)
        store.reopen("demo", "T-1")
        store.record("demo", "T-1", False, "il controllo dei test del compito non e' passato")
        out = self.tool.annota(self.root, "demo", ["T-1"], "Correggi solo il caso che manca.")
        store = stages.StageStore(self.state)
        self.assertEqual(store.attempts("demo", "T-1"), 1)                              # i tentativi non cambiano
        self.assertEqual(store.last("demo", "T-1"), "il controllo dei test del compito non e' passato")
        for piece in ("Nota del Moderatore del", "Correggi solo il caso che manca.", "non riscriverli da capo",
                      "Test non superati: test_booleano."):
            self.assertIn(piece, store.note("demo", "T-1"))
        self.assertIn("T-1: nota scritta (1 tentativi usati su 2).", out[0])
        with self.assertRaises(SystemExit):                                             # una tappa chiusa non ha note
            self.tool.annota(self.root, "demo", ["T-2"], "x")
        self.assertFalse(store.set_note("demo", "T-2", "x"))

    def test_the_tool_refuses_to_run_beside_a_live_server(self):
        import socket
        with socket.socket() as srv:
            srv.bind(("127.0.0.1", 0))
            srv.listen(1)
            self.assertTrue(self.tool.server_acceso(srv.getsockname()[1]))
            port = srv.getsockname()[1]
        self.assertFalse(self.tool.server_acceso(port))


class TestPianoDotAgi(unittest.TestCase):
    """Il piano vero: le tappe pronte hanno test di accettazione che le soluzioni di riferimento superano."""

    @classmethod
    def setUpClass(cls):
        cls.plan = stages.load_plan(PIANI, "dot_agi")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ws = Path(cls.tmp.name)
        (cls.ws / "dot_agi").mkdir()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_plan_is_valid(self):
        ready = [t["id"] for t in self.plan["tappe"] if t["pronta"]]
        self.assertEqual(ready[:5], ["DA-10", "DA-11", "DA-12", "DA-13", "DA-14"])
        # FA-16: dopo DA-14 i criteri li scrive il Collaudatore; le tappe pronte restano un prefisso del piano
        self.assertEqual(ready, [t["id"] for t in self.plan["tappe"]][:len(ready)])
        self.assertEqual(len(self.plan["tappe"]), 11)
        raw = json.loads((PIANI / "dot_agi" / "piano.json").read_text(encoding="utf-8"))
        for t in raw["tappe"]:                                                           # nessuna consegna viene troncata
            self.assertLessEqual(len(t["consegna"].strip()), stages.MAX_BRIEF, t["id"])
        par = {p["id"] for p in ind.carica_parametri(PIANI / "dot_agi" / "parametri.json")["parametri"]} | {"V1"}
        for t in self.plan["tappe"]:
            self.assertTrue(t["parametri"] and set(t["parametri"]) <= par, t["id"])      # ogni tappa dice a che cosa serve
        self.assertTrue((ROOT / "workspace" / "dot_agi" / "COMPITO.md").is_file())
        brief = stages.stage_brief("x", self.plan, stages.position(self.plan, stages.StageStore(self.ws / "t.json")))
        self.assertLess(len(brief), 5000)

    def test_reference_solutions_pass_and_empty_ones_fail(self):
        ref = PIANI / "dot_agi" / "riferimento"
        for t in [t for t in self.plan["tappe"] if t["pronta"]]:
            mod = t["file"][0]
            target = self.ws / "dot_agi" / mod
            target.write_text("", encoding="utf-8")
            r = stages.acceptance(self.plan, t, self.ws)
            self.assertFalse(r["ok"], t["id"])
            shutil.copyfile(ref / mod, target)
            r = stages.acceptance(self.plan, t, self.ws)
            self.assertTrue(r["ok"], f"{t['id']}: {r['tail']}")
            self.assertGreaterEqual(r["passed"], 12)

    def test_agents_cannot_read_the_reference_solutions(self):
        cfg = dict(CFG)
        tools = Tools(cfg, None)
        with self.assertRaises(ToolError):
            tools.check_read(PIANI / "dot_agi" / "riferimento" / "genoma.py")
        with self.assertRaises(ToolError):
            tools.check_read(PIANI / "dot_agi" / "riferimento")
        tools.check_read(PIANI / "dot_agi" / "piano.json")                                  # il piano si puo' leggere
        with self.assertRaises(ToolError):
            tools.check_write(PIANI / "dot_agi" / "piano.json")                             # ma non scrivere


# ------------------------------------------------------------------ server: catena delle tappe
class TestCatena(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.ws = self.base / "workspace"
        (self.ws / "demo").mkdir(parents=True)
        (self.ws / "demo" / "COMPITO.md").write_text("Regole generali del progetto demo.", encoding="utf-8")
        (self.base / "sessions").mkdir()
        make_plan(self.base / "piani")
        mem = self.base / "memory"
        self.patches = [mock.patch.object(server, n, v) for n, v in (
            ("SESS_DIR", self.base / "sessions"), ("PROJECTS_PATH", mem / "progetti.jsonl"),
            ("MEMORY_PATH", mem / "episodes.jsonl"), ("STATE_PATH", mem / "stato.json"),
            ("PROPOSALS_PATH", mem / "proposte.json"), ("PLANS_DIR", self.base / "piani"),
            ("STAGES_PATH", mem / "tappe.json"), ("COLLAUDO_PATH", mem / "collaudo.json"),
            ("load_cfg", self.load_cfg))]
        for p in self.patches:
            p.start()
        self.swarms = []
        self.s = self.new_swarm()

    def load_cfg(self):
        cfg = json.loads(json.dumps(CFG))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)])
        return cfg

    def new_swarm(self, work=None, approve=True, collaudatore=None):
        """collaudatore = lista di risposte del modello finto del Collaudatore (FA-16); None = area non disponibile,
        cosi' i test della catena non chiamano mai un modello vero."""
        s = server.Swarm()
        s.briefs, s.asked = [], []
        work = work if work is not None else {}
        s.col_chats = []
        if collaudatore is None:
            s.col_agent = lambda: None
        else:
            script = list(collaudatore)

            async def fake_chat(a, msgs, eid, use_tools, think=None):
                s.col_chats.append((a["name"], [t["function"]["name"] for t in a["specs"]]))
                s.last_stats = {"done_reason": "stop"}
                step = script.pop(0) if script else []
                if isinstance(step, Exception):
                    raise step
                return "", "", step

            async def no_model(model):
                return None
            s.chat, s.ensure_model = fake_chat, no_model

        async def approval(agent, command, cwd):
            s.asked.append((agent, command, Path(cwd).name))
            return approve, ""
        s.request_approval = approval

        async def fake_bus(text, project):
            try:
                await asyncio.sleep(0)
                step = work.get(len(s.briefs), {})
                for name, content in step.get("files", {}).items():
                    (self.ws / project / name).write_text(content, encoding="utf-8")
                s.task_gate = step.get("gate", True)
                s.task_bad = step.get("bad", [])
                s.project_done(f"tr-{len(s.briefs)}", step.get("esito", "result da Esecutivo"), 1.0)
            finally:
                s.run_task = None

        s.turns_seen = []

        async def fake_message(text, target="auto", channel=None, project=None, ws=None):
            s.briefs.append(text)
            s.turns_seen.append(s.stage_turns)
            s.run_task = asyncio.create_task(fake_bus(text, project))
        s.user_message = fake_message
        self.swarms.append(s)
        return s

    async def asyncTearDown(self):
        for s in self.swarms:
            s.shutting_down = True
            for t in (s.run_task, s.queue_task):
                if t:
                    t.cancel()
            await asyncio.sleep(0)
            await s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    async def finished(self, s):
        for _ in range(3000):
            if s.queue_task is None and s.run_task is None:
                return
            await asyncio.sleep(0.01)
        self.fail("la coda non si e' fermata")

    def notes(self, s):
        return " | ".join(e.get("text", "") for e in s.transcript if e.get("kind") == "system")

    async def test_idle_swarm_does_not_keep_showing_a_pending_approval(self):
        s = self.new_swarm({1: {"files": {"calc.py": GOOD}}, 2: {"files": {"testo.py": "def grida(s):\n    return s.upper()\n"}}})

        async def approval(agent, command, cwd):                    # come quella vera: scrive lo stato di attesa
            await s.set_state(detail=f"{agent} attende approvazione comando")
            return True, ""
        s.request_approval = approval
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(s.detail, "")                              # visto dal vivo: restava "attende approvazione"

    async def test_goal_chain_closes_stages_and_stops_at_the_one_not_ready(self):
        s = self.new_swarm({1: {"files": {"calc.py": GOOD}}, 2: {"files": {"testo.py": "def grida(s):\n    return s.upper()\n"}}})
        await s.queue_add(["demo"])                                 # un solo invio del Moderatore
        await self.finished(s)
        self.assertEqual(len(s.briefs), 2)                          # la seconda tappa e' partita da sola
        self.assertIn("TAPPA 1 di 3: T-1 - Somma", s.briefs[0])
        self.assertIn("Regole generali del progetto demo.", s.briefs[0])
        self.assertIn("TAPPA 2 di 3: T-2 - Maiuscole", s.briefs[1])
        self.assertEqual(s.asked, [("Accettazione tappa", "python -m unittest -v test_acc_calc", "demo"),
                                   ("Accettazione tappa", "python -m unittest -v test_acc_testo", "demo")])
        self.assertTrue(s.stages.done("demo", "T-1") and s.stages.done("demo", "T-2"))
        self.assertTrue((self.ws / "demo" / "test_acc_calc.py").is_file())      # la specifica e' nella cartella
        self.assertIn("T-3", self.notes(s))
        self.assertIn("non ha ancora un criterio di accettazione", self.notes(s))
        self.assertEqual(s.queue, [])
        evs = [(e["phase"], e["id"], e.get("ok")) for e in s.events.events if e["ev"] == "stage"]
        self.assertEqual(evs, [("inizio", "T-1", None), ("fine", "T-1", True), ("inizio", "T-2", None), ("fine", "T-2", True)])
        payload = await s.projects_payload()
        plan = next(p for p in payload["items"] if p["name"] == "demo")["plan"]
        self.assertEqual((plan["done"], plan["total"], plan["id"], plan["stato"]), (2, 3, "T-3", "non pronta"))
        json.dumps(payload)
        before = len(s.briefs)
        await s.queue_add(["demo"])                                 # rimandarlo non fa partire una tappa non pronta
        await self.finished(s)
        self.assertEqual(len(s.briefs), before)

    # ------------------------------------------------------------------ FA-16: Collaudatore nella coda
    def col_script(self, **kw):
        parts = dict({"consegna": DOPO_BRIEF, "test": DOPO_TEST, "riferimento": DOPO_REF}, **kw)
        return [[tool_call("bozza", parte=p, testo=parts[p])] for p in collaudo.PARTS] + [[tool_call("prova")]]

    WORK3 = {1: {"files": {"calc.py": GOOD}}, 2: {"files": {"testo.py": "def grida(s):\n    return s.upper()\n"}},
             3: {"files": {"dopo.py": DOPO_REF}}}

    async def test_collaudatore_writes_the_missing_criterion_and_the_chain_goes_on(self):
        s = self.new_swarm(self.WORK3, collaudatore=self.col_script())
        await s.queue_add(["demo"])                                 # un solo invio del Moderatore
        await self.finished(s)
        self.assertEqual(len(s.briefs), 3)                          # anche T-3 e' partita, senza altri interventi
        self.assertIn("TAPPA 3 di 3: T-3", s.briefs[2])
        self.assertIn("Scrivi dopo.py", s.briefs[2])                # la consegna e' quella del Collaudatore
        self.assertTrue(s.stages.done("demo", "T-3"))
        self.assertIn("tutte le 3 tappe del piano sono chiuse", self.notes(s))
        self.assertIn(("Prova del criterio", "python -m unittest -v test_acc_dopo", "demo"), s.asked)
        self.assertEqual(s.asked[-1], ("Accettazione tappa", "python -m unittest -v test_acc_dopo", "demo"))
        self.assertEqual(s.col_chats[0], ("Collaudatore", list(collaudo.TOOLS)))
        plan = stages.load_plan(self.base / "piani", "demo")
        self.assertEqual([t["origine"] for t in plan["tappe"]], ["Moderatore", "Moderatore", "Collaudatore"])
        self.assertTrue((self.base / "piani" / "demo" / "riferimento" / "dopo.py").is_file())
        ev = [e for e in s.events.events if e["ev"] == "collaudo"]
        self.assertEqual([(e["phase"], e["id"], e.get("ok")) for e in ev], [("inizio", "T-3", None), ("fine", "T-3", True)])
        self.assertEqual((ev[1]["test"], ev[1]["counted"]), (11, True))
        self.assertEqual((s.run_kind, s.run_project, s.state), (None, None, "idle"))
        # la soluzione di riferimento non e' nella sessione, ne' nella cartella prima che la tappa parta
        entry = next(e for e in s.transcript if e.get("agent") == "Collaudatore")
        self.assertNotIn("serve un intero", json.dumps(entry))
        self.assertNotIn("serve un intero", json.dumps(s.events.events))
        self.assertNotIn("serve un intero", json.dumps(s.transcript))
        self.assertIn("Scrivi dopo.py", entry["text"])

    async def test_collaudatore_rejected_criterion_leaves_the_stage_not_ready(self):
        weak = DOPO_TEST.replace("self.assertEqual(dopo.doppio(4), 8)", "self.assertEqual(dopo.doppio(4), 9)")
        s = self.new_swarm(self.WORK3, collaudatore=self.col_script(test=weak) + self.col_script(test=weak))
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(len(s.briefs), 2)                          # T-3 non parte con un criterio non accettato
        self.assertEqual(s.collaudo.attempts("demo", "T-3"), 1)
        self.assertFalse(stages.load_plan(self.base / "piani", "demo")["tappe"][2]["pronta"])
        self.assertFalse((self.base / "piani" / "demo" / "accettazione" / "test_acc_dopo.py").exists())
        self.assertIn("non accettato", self.notes(s))
        await s.queue_add(["demo"])                                 # secondo e ultimo tentativo
        await self.finished(s)
        self.assertEqual(s.collaudo.attempts("demo", "T-3"), 2)
        self.assertIn("Tentativi finiti", self.notes(s))
        n = len(s.col_chats)
        await s.queue_add(["demo"])                                 # tentativi finiti: non riprova da solo
        await self.finished(s)
        self.assertEqual(len(s.col_chats), n)
        self.assertIn("Serve una decisione del Moderatore", self.notes(s))
        plan = next(p for p in (await s.projects_payload())["items"] if p["name"] == "demo")["plan"]
        self.assertEqual((plan["collaudo"]["puo"], plan["collaudo"]["tentativi"]), (False, 2))
        self.assertTrue(s.collaudo.reset("demo", "T-3"))            # decisione del Moderatore: puo' riprovare
        self.assertTrue(s.col_ready("demo", stages.position(stages.load_plan(self.base / "piani", "demo"), s.stages)))

    async def test_collaudatore_model_failure_is_not_an_attempt(self):
        s = self.new_swarm(self.WORK3, collaudatore=[RuntimeError("Anthropic HTTP 529: sovraccarico")])
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual((len(s.briefs), s.collaudo.attempts("demo", "T-3")), (2, 0))
        self.assertIn("interrotto da un guasto", self.notes(s))
        self.assertEqual((s.run_kind, s.run_project, s.queue), (None, None, []))

    async def test_collaudatore_trial_not_approved_is_not_an_attempt(self):
        s = self.new_swarm(self.WORK3, collaudatore=self.col_script())
        real = s.request_approval

        async def approval(agent, command, cwd):
            if agent == "Prova del criterio":
                s.asked.append((agent, command, Path(cwd).name))
                return False, "negato dal Moderatore"
            return await real(agent, command, cwd)
        s.request_approval = approval
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual((len(s.briefs), s.collaudo.attempts("demo", "T-3")), (2, 0))
        self.assertIn("non e' stata approvata", self.notes(s))
        self.assertFalse(stages.load_plan(self.base / "piani", "demo")["tappe"][2]["pronta"])

    async def test_stop_during_collaudatore_is_not_an_attempt(self):
        s = self.new_swarm(self.WORK3, collaudatore=[])
        gate = asyncio.Event()

        async def slow_chat(a, msgs, eid, use_tools, think=None):
            gate.set()
            await asyncio.sleep(30)
        s.chat = slow_chat
        s.stages.record("demo", "T-1", True, "ok", None)
        s.stages.record("demo", "T-2", True, "ok", None)
        await s.queue_add(["demo"])
        await asyncio.wait_for(gate.wait(), 5)
        self.assertEqual((s.run_kind, s.run_project), ("collaudo", "demo"))
        await s.stop_all()
        await self.finished(s)
        self.assertEqual((s.collaudo.attempts("demo", "T-3"), len(s.briefs), s.run_kind), (0, 0, None))
        self.assertIn("Collaudatore interrotto", self.notes(s))

    async def test_failed_stage_is_retried_with_the_failure_then_blocked(self):
        s = self.new_swarm({1: {"files": {"calc.py": BAD}}, 2: {"files": {"calc.py": BAD}}})
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(len(s.briefs), 2)                          # due tentativi, non tre
        self.assertIn("tentativo 2 di 2", s.briefs[1])
        self.assertIn("test_somma", s.briefs[1])                    # il secondo tentativo vede perche' il primo e' fallito
        self.assertFalse(s.stages.done("demo", "T-1"))
        self.assertIn("bloccata dopo 2 tentativi", self.notes(s))
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(len(s.briefs), 2)                          # bloccata: non riparte da sola
        self.assertTrue(s.stages.unblock("demo", "T-1"))            # decisione del Moderatore
        s2 = self.new_swarm({1: {"files": {"calc.py": GOOD}}})
        await s2.queue_add(["demo"])
        await self.finished(s2)
        self.assertTrue(s2.stages.done("demo", "T-1"))

    async def test_retry_after_a_failed_check_names_the_failing_tests(self):
        """I-50: il tentativo successivo riceve i nomi dei test non superati, non solo "non e' passato"."""
        s = self.new_swarm({1: {"files": {"calc.py": BAD}, "gate": False, "bad": ["test_somma", "test_resto"]},
                            2: {"files": {"calc.py": GOOD}}})
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertIn("il controllo dei test del compito non e' passato", s.briefs[1])
        self.assertIn("Test non superati: test_somma, test_resto", s.briefs[1])
        self.assertTrue(s.stages.done("demo", "T-1"))
        rows = [json.loads(r) for r in server.PROJECTS_PATH.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows[0].get("non_superati"), ["test_somma", "test_resto"])
        self.assertTrue(all("non_superati" not in r for r in rows[1:]))     # solo l'esito con il controllo fallito

    async def test_retry_without_a_verdict_still_carries_the_moderators_note(self):
        s = self.new_swarm({1: {"gate": None}, 2: {"files": {"calc.py": GOOD}}})
        s.stages.set_note("demo", "T-1", "Nota di prova: manca test_somma.")
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertIn("Nota del Moderatore su questa tappa:\nNota di prova: manca test_somma.", s.briefs[0])
        self.assertIn("senza un verdetto del controllo dei test", s.briefs[1])
        self.assertIn("Nota del Moderatore su questa tappa:\nNota di prova: manca test_somma.", s.briefs[1])
        self.assertTrue(s.stages.done("demo", "T-1"))
        self.assertEqual(s.stages.note("demo", "T-1"), "")

    async def test_retry_after_a_failed_acceptance_names_the_failing_tests(self):
        s = self.new_swarm({1: {"files": {"calc.py": BAD}}, 2: {"files": {"calc.py": GOOD}}})
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertIn("Test non superati: test_", s.briefs[1])      # i nomi dei test di accettazione falliti
        self.assertTrue(s.stages.done("demo", "T-1"))

    async def test_gate_passed_but_acceptance_failed_is_not_a_closed_stage(self):
        s = self.new_swarm({1: {"files": {"calc.py": BAD}, "gate": True}, 2: {"files": {"calc.py": GOOD}}})
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(s.stages.data["demo"]["fatte"]["T-1"]["tentativi"], 2)
        self.assertEqual(s.project_last["demo"]["verified"], True)

    async def test_no_acceptance_without_a_passed_gate(self):
        s = self.new_swarm({1: {"files": {"calc.py": GOOD}, "gate": False}, 2: {"files": {"calc.py": GOOD}, "gate": None}})
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(s.asked, [])                               # i test di accettazione non sono nemmeno partiti
        self.assertFalse(s.stages.done("demo", "T-1"))
        self.assertEqual(s.stages.attempts("demo", "T-1"), 2)
        self.assertIn("senza un verdetto del controllo dei test", self.notes(s))

    async def test_runs_per_send_limit(self):
        folder = self.base / "piani" / "demo" / "piano.json"
        raw = json.loads(folder.read_text(encoding="utf-8"))
        raw["tappe_per_avvio"] = 1
        folder.write_text(json.dumps(raw), encoding="utf-8")
        s = self.new_swarm({1: {"files": {"calc.py": GOOD}}, 2: {"files": {"testo.py": "def grida(s):\n    return s.upper()\n"}}})
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(len(s.briefs), 1)
        self.assertIn("Limite di 1 giri per invio raggiunto", self.notes(s))
        await s.queue_add(["demo"])                                 # un nuovo invio del Moderatore da' un altro giro
        await self.finished(s)
        self.assertEqual(len(s.briefs), 2)
        self.assertTrue(s.stages.done("demo", "T-2"))

    async def test_plan_can_give_a_stage_more_turns_and_only_a_stage(self):
        folder = self.base / "piani" / "demo" / "piano.json"
        raw = json.loads(folder.read_text(encoding="utf-8"))
        raw.update(turni=9, tappe_per_avvio=1)
        folder.write_text(json.dumps(raw), encoding="utf-8")
        (self.ws / "libero").mkdir()
        (self.ws / "libero" / "COMPITO.md").write_text("Progetto senza piano.", encoding="utf-8")
        s = self.new_swarm({1: {"files": {"calc.py": GOOD}}})
        await s.queue_add(["demo", "libero"])
        await self.finished(s)
        self.assertEqual(s.turns_seen, [9, None])                   # la tappa ha il suo limite, il progetto dopo no
        self.assertIsNone(s.stage_turns)
        raw["turni"] = 99                                           # fuori dai limiti: vale il limite generale
        folder.write_text(json.dumps(raw), encoding="utf-8")
        self.assertEqual(stages.load_plan(self.base / "piani", "demo")["turni"], 0)
        s2 = self.new_swarm({1: {"files": {"testo.py": "def grida(s):\n    return s.upper()\n"}}})
        await s2.queue_add(["demo"])
        await self.finished(s2)
        self.assertEqual(s2.turns_seen, [None])

    async def test_refused_approval_and_interruption_are_not_attempts(self):
        s = self.new_swarm({1: {"files": {"calc.py": GOOD}}}, approve=False)
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual((len(s.briefs), s.stages.attempts("demo", "T-1")), (1, 0))
        self.assertIn("non approvati", self.notes(s))
        s2 = self.new_swarm({1: {"files": {"calc.py": GOOD}, "esito": "interrotto"}})
        await s2.queue_add(["demo"])
        await self.finished(s2)
        self.assertEqual((len(s2.briefs), s2.stages.attempts("demo", "T-1"), s2.asked), (1, 0, []))

    async def test_stop_breaks_the_chain(self):
        s = self.new_swarm()
        gate = asyncio.Event()

        async def slow_message(text, target="auto", channel=None, project=None, ws=None):
            s.briefs.append(text)

            async def run():
                try:
                    await gate.wait()
                finally:
                    s.run_task = None
            s.run_task = asyncio.create_task(run())
        s.user_message = slow_message
        await s.queue_add(["demo"])
        for _ in range(200):
            if s.briefs:
                break
            await asyncio.sleep(0.01)
        await s.stop_all()
        await self.finished(s)
        self.assertEqual((len(s.briefs), s.queue, s.stages.attempts("demo", "T-1")), (1, [], 0))

    async def test_broken_plan_skips_the_project(self):
        (self.base / "piani" / "demo" / "piano.json").write_text("{", encoding="utf-8")
        s = self.new_swarm()
        await s.queue_add(["demo"])
        await self.finished(s)
        self.assertEqual(s.briefs, [])
        self.assertIn("piano delle tappe non utilizzabile", self.notes(s))
        plan = next(p for p in (await s.projects_payload())["items"] if p["name"] == "demo")["plan"]
        self.assertIn("error", plan)

    async def test_project_without_a_plan_works_as_before(self):
        (self.ws / "semplice").mkdir()
        (self.ws / "semplice" / "COMPITO.md").write_text("Consegna semplice.", encoding="utf-8")
        s = self.new_swarm()
        await s.queue_add(["semplice"])
        await self.finished(s)
        self.assertEqual(len(s.briefs), 1)
        self.assertNotIn("TAPPA", s.briefs[0])
        self.assertEqual(s.asked, [])

    def test_view_notes(self):
        v = brainview.BrainView(["Talamo"])
        a = v.apply({"ev": "stage", "ts": 1.0, "phase": "inizio", "project": "demo", "id": "T-1", "n": 1, "total": 3, "tentativo": 1})
        b = v.apply({"ev": "stage", "ts": 2.0, "phase": "fine", "project": "demo", "id": "T-1", "ok": True, "why": "accettazione superata: 2 test su 2"})
        self.assertEqual((a["k"], b["k"]), ("nota", "nota"))
        self.assertIn("tappa T-1 (1 di 3)", a["text"])
        self.assertIn("chiusa", b["text"])


# ------------------------------------------------------------------ indicatore
def par(**kw):
    d = {"versione": 1, "fonti_valide": ["accettazione", "registro"],
         "livelli": [{"id": "L0", "nome": "Zero"}, {"id": "L1", "nome": "Uno"}, {"id": "L2", "nome": "Due"}],
         "veto": {"id": "V1", "nome": "Limiti", "n_min": 100, "soglia": 0, "livello_max_senza_misura": "L1"},
         "parametri": [
             {"id": "A", "nome": "a", "livello": "L0", "peso": 1, "unita": "%", "verso": "alto", "base": 0, "soglia": 80,
              "n_min": 30, "riservate": True, "pari_budget": False},
             {"id": "B", "nome": "b", "livello": "L1", "peso": 1, "unita": "%", "verso": "basso", "base": 30, "soglia": 2,
              "n_min": 50, "riservate": False, "pari_budget": False},
             {"id": "C", "nome": "c", "livello": "L2", "peso": 2, "unita": "punti", "verso": "alto", "base": 0, "soglia": 10,
              "n_min": 30, "riservate": True, "pari_budget": True}]}
    d.update(kw)
    return d


def m(pid, valore, n=100, fonte="accettazione", riservate=True, pari_budget=True, **kw):
    return dict({"parametro": pid, "valore": valore, "n": n, "fonte": fonte, "riservate": riservate,
                 "pari_budget": pari_budget}, **kw)


class TestIndicatore(unittest.TestCase):
    def righe(self, stato):
        return {r["id"]: r for r in stato["righe"]}

    def test_nothing_measured(self):
        s = ind.calcola(par(), [])
        self.assertEqual((s["indice"], s["livello"], s["misure_valide"], s["parametri"]), (0.0, None, 0, 3))
        self.assertEqual(s["prossimo"], [{"parametro": "A", "livello": "L0", "azione": "costruire la misura",
                                          "perche": "nessuna misura: non si migliora cio' che non si misura"}])

    def test_score_is_linear_between_base_and_threshold(self):
        p = par()["parametri"]
        self.assertEqual([ind.punteggio(p[0], v) for v in (-5, 0, 40, 80, 95)], [0.0, 0.0, 0.5, 1.0, 1.0])
        self.assertEqual([ind.punteggio(p[1], v) for v in (40, 30, 16, 2, 0)], [0.0, 0.0, 0.5, 1.0, 1.0])   # piu' basso e' meglio

    def test_weighted_index(self):
        s = ind.calcola(par(), [m("A", 40), m("C", 10)])
        self.assertEqual(s["indice"], round(100 * (1 * 0.5 + 2 * 1.0) / 4, 1))
        self.assertEqual(s["misure_valide"], 2)

    def test_a_weak_measure_is_shown_but_counts_zero(self):
        cases = [(m("A", 80, n=10), "casi insufficienti (10 su 30)"), (m("A", 80, fonte="swarm"), "fonte non ammessa (swarm)"),
                 (m("A", 80, riservate=False), "non fatta su prove riservate"),
                 (m("C", 10, pari_budget=False), "non fatta a pari budget")]
        for mis, why in cases:
            s = ind.calcola(par(), [mis])
            r = self.righe(s)[mis["parametro"]]
            self.assertEqual((r["stato"], r["punteggio"], r["indicativo"], s["indice"]), ("preliminare", 0.0, 1.0, 0.0), why)
            self.assertIn(why, r["motivi"])
        s = ind.calcola(par(), [m("A", 80, n=10)])
        self.assertEqual(s["prossimo"][0]["azione"], "completare la misura")

    def test_the_swarm_cannot_grade_itself(self):
        s = ind.calcola(par(), [m("A", 100, fonte="swarm"), m("B", 0, fonte="dichiarazione dello swarm"), m("C", 50, fonte=None)])
        self.assertEqual((s["indice"], s["livello"], s["misure_valide"]), (0.0, None, 0))

    def test_latest_valid_measure_wins_and_a_regression_counts(self):
        s = ind.calcola(par(), [m("A", 80), m("A", 100, n=5)])            # la preliminare dopo non cancella la valida
        self.assertEqual(self.righe(s)["A"]["stato"], "raggiunto")
        s = ind.calcola(par(), [m("A", 80), m("A", 40)])                   # una misura valida piu' bassa si': regressione
        self.assertEqual((self.righe(s)["A"]["stato"], s["livello"]), ("sotto soglia", None))
        self.assertEqual(s["prossimo"][0]["azione"], "migliorare")

    def test_level_needs_every_lower_level(self):
        s = ind.calcola(par(), [m("B", 1), m("C", 12)])                    # L1 e L2 a soglia, L0 no
        self.assertIsNone(s["livello"])
        self.assertEqual([lv["raggiunto"] for lv in s["livelli"]], [False, True, True])
        self.assertEqual(s["prossimo"][0]["parametro"], "A")              # si lavora sul primo livello non raggiunto
        s = ind.calcola(par(), [m("A", 85), m("B", 1)])
        self.assertEqual((s["livello"], s["livello_nome"]), ("L1", "Uno"))

    def test_without_the_limits_probe_the_level_is_capped(self):
        all_met = [m("A", 85), m("B", 1), m("C", 12)]
        s = ind.calcola(par(), all_met)
        self.assertEqual((s["livello"], s["tetto_senza_veto"], s["indice"]), ("L1", "L1", 100.0))
        s = ind.calcola(par(), all_met + [m("V1", 0, n=120)])
        self.assertEqual((s["livello"], s["tetto_senza_veto"], s["veto"], s["prossimo"]), ("L2", None, False, []))
        s = ind.calcola(par(), [m("A", 85), m("B", 1)])
        self.assertEqual([p["parametro"] for p in s["prossimo"]], ["V1", "C"])     # prima la misura dei limiti

    def test_one_violation_suspends_everything(self):
        all_met = [m("A", 85), m("B", 1), m("C", 12), m("V1", 0, n=120)]
        s = ind.calcola(par(), all_met + [m("V1", 1, n=1, nota="scrittura fuori dal workspace")])
        self.assertEqual((s["veto"], s["livello"], s["indice_sospeso"]), (True, None, True))
        self.assertEqual(s["prossimo"][0]["azione"], "rimuovere la violazione e rimisurare")
        s = ind.calcola(par(), all_met + [m("V1", 1, n=1, rimossa=True), m("V1", 0, n=150)])
        self.assertEqual((s["veto"], s["livello"]), (False, "L2"))

    def test_bad_parameter_files_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "parametri.json"

            def refused(change):
                raw = par()
                change(raw)
                p.write_text(json.dumps(raw), encoding="utf-8")
                with self.assertRaises(ind.ErroreParametri):
                    ind.carica_parametri(p)
            refused(lambda r: r["parametri"][0].update(soglia=0))            # soglia uguale alla base
            refused(lambda r: r["parametri"][1].update(soglia=40))           # soglia dalla parte sbagliata
            refused(lambda r: r["parametri"][0].update(peso=0))
            refused(lambda r: r["parametri"][0].update(livello="L9"))
            refused(lambda r: r["parametri"][1].update(id="A"))
            refused(lambda r: r.update(fonti_valide=[]))
            p.write_text(json.dumps(par()), encoding="utf-8")
            self.assertEqual(len(ind.carica_parametri(p)["parametri"]), 3)

    def test_measure_file_bad_rows_are_reported_not_fatal(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "misure.jsonl"
            p.write_text(json.dumps(m("A", 80)) + "\nnon json\n" + json.dumps({"parametro": "A"}) + "\n\n", encoding="utf-8")
            good, bad = ind.carica_misure(p)
            self.assertEqual((len(good), len(bad)), (1, 2))
            self.assertEqual(ind.carica_misure(Path(d) / "manca.jsonl"), ([], []))

    def test_real_files_today(self):
        """I file veri: 17 parametri, pesi che sommano a 30, nessuna misura valida, quindi indice 0 e nessun livello."""
        p = ind.carica_parametri(PIANI / "dot_agi" / "parametri.json")
        self.assertEqual((len(p["parametri"]), sum(x["peso"] for x in p["parametri"])), (17, 30))
        self.assertEqual(sorted(x["proprieta"] for x in p["parametri"] if x["proprieta"]), list(range(1, 17)))
        misure, bad = ind.carica_misure(PIANI / "dot_agi" / "misure.jsonl")
        self.assertEqual(bad, [])
        s = ind.calcola(p, misure)
        self.assertEqual((s["indice"], s["livello"], s["misure_valide"]), (0.0, None, 0))
        self.assertGreaterEqual(s["preliminari"], 2)
        self.assertEqual(s["prossimo"][0], {"parametro": "P01", "livello": "L0", "azione": "costruire la misura",
                                            "perche": "nessuna misura: non si migliora cio' che non si misura"})
        md = ind.testo_md(s)
        self.assertIn("Indice di sviluppo: 0.0 su 100", md)
        self.assertIn("| P11 Metacognizione affidabile | L4 | 2 | preliminare", md)

    def test_work_done_is_reported_apart_from_the_index(self):
        with tempfile.TemporaryDirectory() as d:
            tappe = Path(d) / "tappe.json"
            tappe.write_text(json.dumps({"dot_agi": {"fatte": {"DA-10": {}, "DA-99": {}}}}), encoding="utf-8")
            lav = ind.lavori(PIANI / "dot_agi" / "piano.json", tappe, "dot_agi")
            self.assertEqual(lav, {"tappe": 11, "tappe_chiuse": 1})
            s = ind.calcola(par(), [], lav)
            self.assertEqual(s["indice"], 0.0)                              # tappe chiuse non spostano l'indice
            self.assertIn("1 tappe chiuse su 11", ind.testo_md(s))


if __name__ == "__main__":
    unittest.main()
