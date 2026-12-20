"""Test F2 senza modelli: controllo deterministico dei test (F2-02, RF-06).
I test del controllo eseguono pytest davvero su workspace temporanei.
python -m unittest tests.test_f2 -v"""
import asyncio
import copy
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core.brain import Brain  # noqa: E402
from core.events import EventLog, load  # noqa: E402
from core.testgate import TestGate, parse  # noqa: E402

BRAIN = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
PROFILES = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))["agents"]

TODO = "def add(items, x):\n    return items + [x]\n"
TEST_OK = "import unittest\nfrom todo import add\n\nclass T(unittest.TestCase):\n" \
          "    def test_add(self):\n        self.assertEqual(add([], 1), [1])\n\n" \
          "    def test_add2(self):\n        self.assertEqual(add([1], 2), [1, 2])\n"
TEST_BAD = "import unittest\nfrom todo import add\n\nclass T(unittest.TestCase):\n" \
           "    def test_add(self):\n        self.assertEqual(add([], 1), [2])\n"


class Workspace:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def write(self, rel, text, old=False):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        if old:  # file presente da prima del compito
            t = time.time() - 600
            os.utime(p, (t, t))
        return p


class TestControlloTest(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        self.gate = TestGate(self.ws.root, timeout=60)

    def tearDown(self):
        self.ws.tmp.cleanup()

    def check(self):
        plan = self.gate.plan()
        runs = [] if plan["missing"] or plan["shrunk"] else [
            self.gate.run(p, plan["tests"][p]) for p in plan["projects"] if plan["tests"][p]]
        return self.gate.verdict(plan, runs)

    def test_tests_pass(self):
        self.gate.begin()
        self.ws.write("todo_cli/todo.py", TODO)
        self.ws.write("todo_cli/test_todo.py", TEST_OK)
        v = self.check()
        self.assertTrue(v["ok"], v["message"])
        self.assertEqual(v["runs"][0]["passed"], 2)
        self.assertIn("2 test passati", v["message"])

    def test_easier_copy_does_not_hide_failure(self):
        """Il caso todo_simple di F1: il test vero fallisce, quello semplificato passa -> respinto."""
        self.gate.begin()
        self.ws.write("todo_cli/todo.py", TODO)
        self.ws.write("todo_cli/test_todo.py", TEST_BAD)
        self.ws.write("todo_cli/test_todo_simple.py", TEST_OK)
        v = self.check()
        self.assertFalse(v["ok"])
        self.assertEqual((v["runs"][0]["passed"], v["runs"][0]["failed"]), (2, 1))
        self.assertIn("[FATTO] respinto", v["message"])

    def test_code_without_tests(self):
        self.gate.begin()
        self.ws.write("todo_cli/todo.py", TODO)
        v = self.check()
        self.assertFalse(v["ok"])
        self.assertIn("nessun file di test", v["message"])

    def test_deleted_test_file(self):
        self.ws.write("todo_cli/todo.py", TODO, old=True)
        self.ws.write("todo_cli/test_todo.py", TEST_OK, old=True)
        self.gate.begin()
        (self.ws.root / "todo_cli" / "test_todo.py").unlink()
        self.ws.write("todo_cli/todo.py", TODO + "\n# modificato\n")
        self.ws.write("todo_cli/test_easy.py", TEST_OK.replace("test_add2", "test_b"))
        v = self.check()
        self.assertFalse(v["ok"])
        self.assertEqual(v["missing"], ["todo_cli/test_todo.py"])

    def test_shrunk_test_file(self):
        self.ws.write("todo_cli/todo.py", TODO, old=True)
        self.ws.write("todo_cli/test_todo.py", TEST_OK, old=True)
        self.gate.begin()
        self.ws.write("todo_cli/test_todo.py", TEST_OK.split("    def test_add2")[0])
        v = self.check()
        self.assertFalse(v["ok"])
        self.assertIn("(2 -> 1)", v["shrunk"][0])

    def test_deletion_between_checks_is_caught(self):
        """Un test creato nel compito e cancellato dopo un controllo resta richiesto."""
        self.gate.begin()
        self.ws.write("todo_cli/todo.py", TODO)
        self.ws.write("todo_cli/test_todo.py", TEST_BAD)
        self.assertFalse(self.check()["ok"])
        (self.ws.root / "todo_cli" / "test_todo.py").unlink()
        self.ws.write("todo_cli/test_new.py", TEST_OK)
        v = self.check()
        self.assertFalse(v["ok"])
        self.assertEqual(v["missing"], ["todo_cli/test_todo.py"])

    def test_untouched_projects_not_run(self):
        self.ws.write("vecchio/vecchio.py", TODO, old=True)
        self.ws.write("vecchio/test_vecchio.py", TEST_BAD.replace("from todo", "from vecchio"), old=True)
        self.gate.begin()
        self.ws.write("nuovo/todo.py", TODO)
        self.ws.write("nuovo/test_todo.py", TEST_OK)
        v = self.check()
        self.assertTrue(v["ok"], v["message"])
        self.assertEqual(v["projects"], ["nuovo"])

    def test_no_python_changes(self):
        self.gate.begin()
        self.ws.write("note/appunti.md", "solo testo")
        v = self.check()
        self.assertTrue(v["ok"])
        self.assertIn("nessun file Python", v["message"])

    def test_package_import_from_workspace_root(self):
        """Test che importano cartella.modulo (caso wordstats di F1) passano dalla radice del workspace."""
        self.gate.begin()
        self.ws.write("wordstats/wordstats.py", TODO)
        self.ws.write("wordstats/test_wordstats.py", TEST_OK.replace("from todo", "from wordstats.wordstats"))
        v = self.check()
        self.assertTrue(v["ok"], v["message"])

    def test_tests_in_subfolder_not_skipped(self):
        """Test in una sottocartella senza __init__.py: non basta che passino quelli trovati in cima."""
        self.gate.begin()
        self.ws.write("todo_cli/todo.py", TODO)
        self.ws.write("todo_cli/test_todo.py", TEST_OK)
        self.ws.write("todo_cli/tests/test_more.py", TEST_BAD)
        v = self.check()
        self.assertFalse(v["ok"], v["message"])

    def test_root_files(self):
        self.gate.begin()
        self.ws.write("todo.py", TODO)
        self.ws.write("test_todo.py", TEST_OK)
        v = self.check()
        self.assertTrue(v["ok"], v["message"])
        self.assertEqual(v["projects"], ["."])

    def test_timeout(self):
        self.gate.timeout = 3
        self.gate.begin()
        self.ws.write("lento/lento.py", TODO)
        self.ws.write("lento/test_lento.py", "import time, unittest\n\nclass T(unittest.TestCase):\n"
                                             "    def test_wait(self):\n        time.sleep(30)\n")
        t0 = time.time()
        v = self.check()
        self.assertFalse(v["ok"])
        self.assertLess(time.time() - t0, 20)

    def test_parse(self):
        self.assertTrue(parse("3 passed in 0.1s", 0)["ok"])
        self.assertFalse(parse("2 passed, 1 failed in 0.1s", 1)["ok"])
        self.assertFalse(parse("no tests ran in 0.01s", 5)["ok"])
        r = parse("Ran 4 tests in 0.0s\n\nFAILED (failures=1)", 1)
        self.assertEqual((r["passed"], r["failed"], r["ok"]), (3, 1, False))


class TestCompletamento(unittest.TestCase):
    """Il [FATTO] del Revisore passa solo con il controllo superato."""

    def make(self, script, verdicts):
        tmp = tempfile.TemporaryDirectory()
        log = EventLog(Path(tmp.name) / "events.jsonl")
        calls, sent = [], []

        async def run_agent(agent, env):
            calls.append(agent["name"])
            sent.append(env["content"])
            return script[agent["name"]].pop(0)

        async def gate(trace_id, agent, why="fatto"):
            return verdicts.pop(0)
        b = Brain(copy.deepcopy(BRAIN), PROFILES, log, run_agent, services={"test_gate": gate})
        b.max_turns = 20
        self.addCleanup(tmp.cleanup)
        return b, calls, sent

    def test_rejected_then_accepted(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto"],
                  "Revisore": ["test ok [FATTO]", "ora passano davvero [FATTO]"]}
        ko = {"ok": False, "message": "[FATTO] respinto dal controllo automatico dei test:\n- 1 fallito"}
        ok = {"ok": True, "message": "Controllo test superato: todo_cli: 7 test passati."}
        b, calls, sent = self.make(script, [ko, ok])
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertIn("[FATTO respinto]", sent[3])  # cio' che riceve il Coder
        self.assertIn("1 fallito", sent[3])
        self.assertEqual(b.outcome["type"], "result")
        self.assertIn("7 test passati", b.outcome["content"])

    def test_refused_goes_to_moderator(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto"], "Revisore": ["[FATTO]"]}
        b, calls, _ = self.make(script, [{"ok": False, "refused": True, "message": "non approvato"}])
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(b.outcome["type"], "signal")
        self.assertEqual(calls, ["Architetto", "Coder", "Revisore"])

    def test_gate_also_after_a_review_without_done(self):
        # fino a I-48 il controllo partiva solo al [FATTO]; da I-49 parte anche dopo una revisione che non lo contiene
        # (i casi sono in tests/test_chiusura.py). Qui: con test non superati il flusso resta quello di prima.
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto"],
                  "Revisore": ["bug alla riga 2", "[FATTO]"]}
        verdicts = [{"ok": False, "projects": ["todo_cli"], "message": "Controllo automatico dei test non superato:\n- 1 fallito"},
                    {"ok": True, "message": "Controllo test superato."}]
        b, calls, sent = self.make(script, verdicts)
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(verdicts, [])  # chiamato due volte: dopo la revisione senza [FATTO] e al [FATTO]
        self.assertEqual(calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertEqual(sent[3], "bug alla riga 2")
        self.assertEqual(b.outcome["type"], "result")


class TestCPM01(unittest.TestCase):
    """F2-07: CPM01 originale in osservazione."""
    Q, G = "qwen3-coder:30b", "glm-4.7-flash:latest"
    STATS = {"ram_free_gb": 14.0, "vram_total_gb": 12.0, "vram_used_gb": 11.0}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "cpm01.json"

    def tearDown(self):
        self.tmp.cleanup()

    def adv(self, **kw):
        from core.advisor import Advisor
        return Advisor(self.path, [self.Q, self.G], {self.Q: 17697, self.G: 18138}, **kw)

    def test_vendor_unchanged(self):
        import hashlib
        from core.advisor import SHA256, VENDOR
        self.assertEqual(hashlib.sha256(VENDOR.read_bytes()).hexdigest(), SHA256)

    def test_modified_copy_refused(self):
        from core.advisor import VENDOR, AdvisorError, load_cpm
        bad = Path(self.tmp.name) / "cpm.py"
        bad.write_bytes(VENDOR.read_bytes() + b"\n# modificato\n")
        with self.assertRaises(AdvisorError):
            load_cpm(bad)

    def test_prefers_loaded_model_without_history(self):
        """Senza storia i profili sono uguali: vince il modello gia' caricato (nessuno scambio)."""
        p = self.adv().consult("Cervelletto", self.G, self.Q, self.STATS, 1000.0)
        self.assertEqual((p["status"], p["candidate"], p["agree"]), ("PROPOSAL", self.Q, False))
        p = self.adv().consult("Cervelletto", self.G, self.G, self.STATS, 1000.0)
        self.assertTrue(p["agree"])

    def test_memory_exclusion(self):
        # scaricando qwen (17.697 MiB) non si fa posto a glm (18.138 MiB) se non resta altro libero
        tight = {"ram_free_gb": 0.0, "vram_total_gb": 12.0, "vram_used_gb": 12.0}
        p = self.adv().consult("Cervelletto", self.G, self.Q, tight, 1000.0)
        self.assertEqual(p["excluded"].get(self.G), "memory")
        self.assertEqual(p["candidate"], self.Q)

    def test_learning_from_verdicts(self):
        a = self.adv()
        for _ in range(6):  # qwen nel Cervelletto fallisce sempre, glm passa sempre
            a.begin()
            a.turn("Cervelletto", self.Q, 30, 100, 3000.0)
            a.finish(False)
            a.begin()
            a.turn("Cervelletto", self.G, 30, 100, 3000.0)
            a.finish(True)
        p = a.consult("Cervelletto", self.G, self.Q, self.STATS, 1000.0)
        self.assertEqual(p["candidate"], self.G)  # la qualita' appresa supera il costo dello scambio
        b = self.adv()  # memoria salvata su disco
        self.assertEqual(b.consult("Cervelletto", self.G, self.Q, self.STATS, 1000.0)["candidate"], self.G)

    def coder_history(self, a, n=7):
        for _ in range(n):   # come i dati F2-07: qwen nel coding, ~137 s e ~7,9 kJ per compito, quasi sempre verificato
            a.begin()
            a.turn("Esecuzione", self.Q, 137, 2400, 7941.0)
            a.finish(True)

    def test_fixed_scale_prefers_untested_model(self):
        """F2-10, il difetto: con le scale fisse un modello mai provato batte quello verificato (anche se caricato)."""
        a = self.adv(scale="fisso")
        self.coder_history(a)
        p = a.consult("Esecuzione", self.Q, self.Q, self.STATS, 1000.0)
        self.assertEqual(p["candidate"], self.G)

    def test_area_scale_keeps_verified_model(self):
        a = self.adv()
        self.coder_history(a)
        p = a.consult("Esecuzione", self.Q, self.Q, self.STATS, 1000.0)
        self.assertEqual((p["candidate"], p["scale"]), (self.Q, "area"))
        ref = a.reference("Esecuzione")
        self.assertAlmostEqual(ref["seconds"], 137, places=3)
        q = next(r for r in p["ranking"] if r["id"] == self.Q)
        self.assertAlmostEqual(q["expected_s"], 137, places=2)     # di nuovo in secondi reali
        self.assertAlmostEqual(q["estimated_j"], 7941, places=0)
        # a costo di riferimento il punteggio e' q/3: costi e qualita' pesano in modo comparabile
        self.assertAlmostEqual(q["score"], q["quality"] / 3, places=4)

    def test_area_scale_cost_still_counts(self):
        """Stessa qualita', costo doppio: vince il modello piu' economico."""
        a = self.adv()
        for _ in range(7):
            a.begin(); a.turn("Esecuzione", self.Q, 200, 100, 8000.0); a.finish(True)
            a.begin(); a.turn("Esecuzione", self.G, 100, 100, 4000.0); a.finish(True)
        self.assertEqual(a.consult("Esecuzione", self.Q, self.Q, self.STATS, 1000.0)["candidate"], self.G)

    def test_gross_joules_migrated(self):
        self.path.write_text(json.dumps({"sha256": __import__("core.advisor", fromlist=["SHA256"]).SHA256,
                                         "memory": {json.dumps([self.Q, self.Q, "Esecuzione"]):
                                                    {"quality": 1.0, "seconds": 137.0, "joules": 7941.0, "count": 7}}}),
                             encoding="utf-8")
        a = self.adv()
        row = a.memory["memory"][json.dumps([self.Q, self.Q, "Esecuzione"])]
        self.assertNotIn("joules", row)
        self.assertEqual((row["count"], a.memory["joules"]), (7, "netti"))
        backup = self.path.with_name("cpm01.lordi.json")
        self.assertIn("7941", backup.read_text(encoding="utf-8"))
        self.adv()   # seconda apertura: niente da migrare, copia intatta
        self.assertIn("7941", backup.read_text(encoding="utf-8"))

    # --- I-36: esiti dei compiti reali e delle prove in differita tenuti separati
    ROOMY = {"ram_free_gb": 32.0, "vram_total_gb": 12.0, "vram_used_gb": 0.0}

    def real_coder(self, a):
        for ok in (True, True, False) + (True,) * 6:   # come la memoria del 2026-12-19: 9 compiti reali, qualita' 0,956
            a.begin(); a.turn("Esecuzione", self.Q, 159, 2400, 6682.0); a.finish(ok)

    def glm_trials(self, a, origin):
        for ok in (True, True, False):                 # 3 prove in differita di glm: un solo turno, 85 s
            a.begin(); a.turn("Esecuzione", self.G, 85, 2000, 3397.0); a.finish(ok, origin=origin)

    def test_replay_mixed_with_real_was_the_defect(self):
        """Il difetto visto con p02: prove in differita imparate come compiti reali; con glm gia' caricato
        (dopo un turno del Revisore) CPM01 proponeva glm come Coder."""
        a = self.adv()
        self.real_coder(a)
        self.glm_trials(a, "real")
        p = a.consult("Esecuzione", self.Q, self.G, self.ROOMY, 1000.0)
        self.assertEqual(p["candidate"], self.G)
        self.assertLess(a.reference("Esecuzione")["seconds"], 159)   # anche il riferimento dell'area si abbassava

    def test_replay_kept_apart(self):
        a = self.adv()
        self.real_coder(a)
        ref = a.reference("Esecuzione")
        self.glm_trials(a, "replay")
        self.assertEqual(a.reference("Esecuzione"), ref)   # il riferimento resta quello dei compiti reali
        for loaded in (None, self.Q, self.G):
            self.assertEqual(a.consult("Esecuzione", self.Q, loaded, self.ROOMY, 1000.0)["candidate"], self.Q)
        p = a.consult("Esecuzione", self.Q, self.G, self.ROOMY, 1000.0)
        glm = next(r for r in p["ranking"] if r["id"] == self.G)
        # qualita' dalle prove: 0,75 su 3 esiti, che CPM01 attenua verso il profilo iniziale (0,4*0,7 + 0,6*0,75)
        self.assertAlmostEqual(glm["quality"], 0.73, places=4)
        # costi: 85 s e 3397 J sono sotto il riferimento (159 s, 6682 J) e non contano; glm e' gia' caricato
        self.assertAlmostEqual(glm["expected_s"], 159, places=2)
        self.assertAlmostEqual(glm["estimated_j"], 6682, places=0)
        ev = a.replay_evidence("Esecuzione")           # le prove restano consultabili
        self.assertEqual((list(ev), ev[self.G]["count"]), ([self.G], 3))
        self.assertAlmostEqual(ev[self.G]["seconds"], 85)
        self.assertAlmostEqual(ev[self.G]["quality"], 0.75)
        self.assertEqual(a.replay_evidence("Cervelletto"), {})
        b = self.adv()                                 # anche dopo il salvataggio su disco
        self.assertEqual(b.replay_evidence("Esecuzione")[self.G]["count"], 3)
        self.assertEqual(b.consult("Esecuzione", self.Q, self.G, self.ROOMY, 1000.0)["candidate"], self.Q)
        a.begin(); a.turn("Esecuzione", self.G, 85, 2000, 3397.0)
        with self.assertRaises(ValueError):
            a.finish(True, origin="altro")

    def test_replay_cost_is_a_floor_and_real_outcomes_win(self):
        a = self.adv()
        for _ in range(6):   # Revisore: glm nei compiti reali, qwen solo in differita e piu' caro
            a.begin(); a.turn("Cervelletto", self.G, 60, 1000, 1800.0); a.finish(True)
            a.begin(); a.turn("Cervelletto", self.Q, 90, 1000, 3600.0); a.finish(True, origin="replay")
        p = a.consult("Cervelletto", self.G, self.Q, self.ROOMY, 1000.0)
        q = next(r for r in p["ranking"] if r["id"] == self.Q)
        # un costo di prova sopra il riferimento (60 s, 1800 J) resta: il compito reale costa almeno quanto la prova
        self.assertAlmostEqual(q["expected_s"], 90, places=2)
        self.assertAlmostEqual(q["estimated_j"], 3600, places=0)
        self.assertEqual(p["candidate"], self.G)       # stessa qualita', costo piu' alto: resta glm anche con qwen caricato
        for _ in range(6):   # poi qwen fa il Revisore in compiti reali, piu' in fretta: contano solo questi
            a.begin(); a.turn("Cervelletto", self.Q, 30, 1000, 900.0); a.finish(True)
        p = a.consult("Cervelletto", self.G, self.Q, self.ROOMY, 1000.0)
        q = next(r for r in p["ranking"] if r["id"] == self.Q)
        self.assertAlmostEqual(q["expected_s"], 30, places=2)
        self.assertEqual(p["candidate"], self.Q)
        self.assertEqual(a.replay_evidence("Cervelletto")[self.Q]["count"], 6)

    def test_mixed_memory_split_once(self):
        """Memoria di prima della correzione: cio' che veniva dalle prove in differita passa nella tabella a parte."""
        from core.advisor import SHA256
        kq, kg, kc = (json.dumps([m, m, ar]) for m, ar in
                      ((self.Q, "Esecuzione"), (self.G, "Esecuzione"), (self.Q, "Cervelletto")))
        old = {"sha256": SHA256, "joules": "netti", "memory": {
            kq: {"quality": 0.9555, "seconds": 159.0, "joules": 6682.0, "count": 9},     # solo compiti reali
            kg: {"quality": 0.75, "seconds": 85.0, "joules": 3397.0, "count": 3},        # solo prove in differita
            kc: {"quality": 1.0, "seconds": 70.0, "joules": 2800.0, "count": 5}}}        # 3 reali + 2 in differita
        self.path.write_text(json.dumps(old, indent=1), encoding="utf-8")

        def trial(model, area, ok):
            return {"model": model, "area": area, "outcome": ok, "seconds": 90.0, "net_j": 3600.0,
                    "turns": [{"seconds": 45.0, "tokens": 500}]}
        trials = [trial(self.G, "Esecuzione", True), trial(self.G, "Esecuzione", True),
                  trial(self.G, "Esecuzione", False), trial(self.Q, "Cervelletto", True),
                  trial(self.Q, "Cervelletto", False), trial(self.G, "Esecutivo", True)]   # l'ultima non e' in memoria
        self.path.with_name("explore_trials.jsonl").write_text(
            "\n".join(json.dumps(t) for t in trials) + "\n", encoding="utf-8")
        a = self.adv()
        self.assertNotIn(kg, a.memory["memory"])
        self.assertEqual(a.memory["replay"][kg], old["memory"][kg])      # spostata intera, valori invariati
        self.assertEqual(a.memory["memory"][kq], old["memory"][kq])      # compiti reali intatti
        self.assertEqual(a.memory["memory"][kc]["replay_mixed"], 2)      # mista: resta, segnata
        rebuilt = a.memory["replay"][kc]                                 # le sue due prove, ricostruite
        self.assertEqual(rebuilt["count"], 2)
        self.assertAlmostEqual(rebuilt["seconds"], 45.0)
        self.assertAlmostEqual(rebuilt["joules"], 1800.0)                # energia netta in proporzione al primo turno
        self.assertAlmostEqual(rebuilt["quality"], 0.75)
        self.assertEqual(set(a.memory["replay"]), {kg, kc})
        self.assertEqual(a.consult("Esecuzione", self.Q, self.G, self.ROOMY, 1000.0)["candidate"], self.Q)
        backup = self.path.with_name("cpm01.misto.json")
        self.assertEqual(json.loads(backup.read_text(encoding="utf-8")), old)
        saved = self.path.read_text(encoding="utf-8")
        self.adv()                                                       # seconda apertura: niente da separare
        self.assertEqual(self.path.read_text(encoding="utf-8"), saved)
        self.assertEqual(json.loads(backup.read_text(encoding="utf-8")), old)

    def test_memory_without_trials_untouched(self):
        from core.advisor import SHA256
        kq = json.dumps([self.Q, self.Q, "Esecuzione"])
        text = json.dumps({"sha256": SHA256, "joules": "netti",
                           "memory": {kq: {"quality": 1.0, "seconds": 137.0, "joules": 7941.0, "count": 7}}})
        self.path.write_text(text, encoding="utf-8")
        a = self.adv()
        self.assertEqual((a.memory["replay"], a.memory["memory"][kq]["count"]), ({}, 7))
        self.assertEqual(self.path.read_text(encoding="utf-8"), text)    # nessuna scrittura, nessuna copia
        self.assertFalse(self.path.with_name("cpm01.misto.json").exists())

    def test_no_verdict_no_learning(self):
        a = self.adv()
        a.begin()
        a.turn("Esecuzione", self.Q, 30, 100, None)
        self.assertEqual(a.finish(None), [])
        self.assertFalse(self.path.exists())

    def test_brain_consults_every_llm_turn(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        asked = []

        async def run_agent(agent, env):
            return {"Architetto": "piano", "Coder": "scritto", "Revisore": "[FATTO]"}[agent["name"]]

        async def advise(trace_id, area, agent):
            asked.append((area, agent["model"]))
        b = Brain(copy.deepcopy(BRAIN), PROFILES, EventLog(Path(tmp.name) / "e.jsonl"), run_agent,
                  services={"advisor": advise})
        b.max_turns = 10
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual([a for a, _ in asked], ["Esecutivo", "Esecuzione", "Cervelletto"])
        self.assertEqual(b.outcome["type"], "result")  # il parere non cambia il flusso


class TestRiservaTurni(unittest.TestCase):
    """F2-11: l'ultimo turno resta alla verifica; domanda di turni per tipo di compito."""

    def make(self, script, max_turns, reserve=1):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        calls, sent = [], []

        async def run_agent(agent, env):
            calls.append(agent["name"])
            sent.append(env["content"])
            return script[agent["name"]].pop(0)
        b = Brain(copy.deepcopy(BRAIN), PROFILES, EventLog(Path(tmp.name) / "e.jsonl"), run_agent)
        b.max_turns, b.reserve = max_turns, reserve
        return b, calls, sent

    def test_last_turn_kept_for_review(self):
        # caso wordstats: prima il Coder prendeva il 6o turno e il suo lavoro restava senza verifica
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto", "ancora"],
                  "Revisore": ["la funzione add non gestisce la lista vuota", "manca il file README e il test di count fallisce"]}
        b, calls, _ = self.make(script, 6)
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertTrue(b.stopped)
        self.assertIsNone(b.outcome)
        self.assertFalse(b.reserve_used)

    def test_unverified_work_goes_to_reviewer(self):
        from core import envelope
        script = {"Revisore": ["manca ancora la funzione count"]}
        b, calls, sent = self.make(script, 3)
        b.turns, b.unverified = 2, True
        b.bus.publish(envelope.make("Cervelletto/verifica/Revisore", "Esecuzione", "review", "correggi x"))
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(calls, ["Revisore"])
        self.assertIn("TURNO DI RISERVA", sent[0])
        self.assertIn("correggi x", sent[0])
        self.assertTrue(b.reserve_used)
        self.assertTrue(b.stopped)  # dopo la verifica il Coder non ha piu' turni

    def test_reserve_done_closes_task(self):
        from core import envelope
        script = {"Revisore": ["i test passano [FATTO]"]}
        b, calls, _ = self.make(script, 3)
        b.turns, b.unverified = 2, True
        b.bus.publish(envelope.make("Cervelletto/verifica/Revisore", "Esecuzione", "review", "correggi x"))
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(b.outcome["type"], "result")

    def test_reserve_zero_old_behaviour(self):
        script = {"Architetto": ["piano"], "Coder": ["scritto", "corretto", "ancora"],
                  "Revisore": ["la funzione add non gestisce la lista vuota", "manca il file README e il test di count fallisce"]}
        b, calls, _ = self.make(script, 6, reserve=0)
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(calls, ["Architetto", "Coder", "Revisore", "Coder", "Revisore", "Coder"])

    def test_turn_demand(self):
        from core.reserve import TurnDemand
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m" / "turn_demand.json"
            r = TurnDemand(p).update("ESECUTIVO", 6, hit_limit=True)
            self.assertEqual((r["Y"], r["D"], r["n"]), (7, 4.75, 1))   # 0,75*4 + 0,25*7
            r = TurnDemand(p).update("ESECUTIVO", 3, hit_limit=False)  # riletto dal file
            self.assertEqual((r["D"], r["n"]), (round(0.75 * 4.75 + 0.25 * 3, 3), 2))
            self.assertEqual(TurnDemand(p).expected("MEMORIA"), 4.0)


class TestEsplorazioneVOI(unittest.TestCase):
    """F2-09: ridge, miglioramento atteso, decisione di provare, copie e archivio dei registri."""
    Q, G = "qwen", "glm"
    AREAS = ["Esecutivo", "Esecuzione", "Cervelletto"]
    REF = {"Esecutivo": 18.0, "Esecuzione": 137.0, "Cervelletto": 69.0}

    def setUp(self):
        from core import explore
        self.x = explore

    def real_rows(self, n=7):
        # come i dati reali: qwen in pianificazione e coding, glm in revisione, sempre verificati
        return [(self.Q, "Esecutivo", 1.0)] * n + [(self.Q, "Esecuzione", 1.0)] * n + [(self.G, "Cervelletto", 1.0)] * n

    def test_ridge_shrinks_and_shares(self):
        fit = self.x.Ridge(self.real_rows(), [self.Q, self.G], self.AREAS)
        mu_q, sd_q = fit.predict(self.Q, "Esecuzione")
        mu_g, sd_g = fit.predict(self.G, "Esecuzione")
        self.assertGreater(mu_q, 0.9)
        self.assertLess(sd_q, sd_g)                  # mai provato in quest'area: piu' incerto
        self.assertGreater(mu_g, 0.7)                # va bene in revisione: la stima ne tiene conto
        empty = self.x.Ridge([], [self.Q], self.AREAS)
        self.assertAlmostEqual(empty.predict(self.Q, "Esecutivo")[0], 0.7)

    def test_expected_improvement(self):
        ei = self.x.expected_improvement
        self.assertAlmostEqual(ei(0.8, 1e-9, 0.7), 0.1, places=6)
        self.assertAlmostEqual(ei(0.5, 1e-9, 0.7), 0.0, places=6)
        self.assertGreater(ei(0.5, 0.3, 0.7), ei(0.5, 0.1, 0.7))   # piu' incertezza, piu' valore

    def test_decide_min_trials_then_voi(self):
        trial = {a: self.REF[a] + 20 for a in self.AREAS}
        dec = self.x.decide(self.real_rows(), [self.Q, self.G], self.AREAS, self.REF, trial)
        by = {(d["model"], d["area"]): d for d in dec}
        self.assertTrue(by[(self.G, "Esecuzione")]["explore"])     # n = 0 < 3
        self.assertFalse(by[(self.Q, "Esecuzione")]["explore"])    # gia' 7 esiti, nessun guadagno atteso
        # dopo 3 fallimenti di glm nel coding il valore dell'informazione scende sotto il costo
        rows = self.real_rows() + [(self.G, "Esecuzione", 0.0)] * 3
        by = {(d["model"], d["area"]): d for d in self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial)}
        d = by[(self.G, "Esecuzione")]
        self.assertEqual(d["n"], 3)
        self.assertFalse(d["explore"])
        self.assertLess(d["voi"], d["cost"])
        # il modello usato davvero non si prova mai, anche se un'alternativa provata una volta stima meglio
        rows = self.real_rows() + [(self.Q, "Cervelletto", 1.0)]
        cur = {"Esecutivo": self.Q, "Esecuzione": self.Q, "Cervelletto": self.G}
        by = {(d["model"], d["area"]): d
              for d in self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial, current=cur)}
        self.assertFalse(by[(self.G, "Cervelletto")]["explore"])
        self.assertTrue(by[(self.Q, "Cervelletto")]["explore"])     # n = 1 < 3

    # ---- regola d'arresto (I-37)
    CUR = {"Esecutivo": "qwen", "Esecuzione": "qwen", "Cervelletto": "glm"}

    def glm_coding(self, outcomes, real=9):
        """Decisione per glm nel coding dopo le prove date; il modello in uso (qwen) ha `real` esiti reali superati."""
        rows = self.real_rows(real) + [(self.G, "Esecuzione", y) for y in outcomes]
        trial = {a: self.REF[a] + 20 for a in self.AREAS}
        dec = self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial, current=self.CUR)
        return next(d for d in dec if (d["model"], d["area"]) == (self.G, "Esecuzione")), rows

    def test_pair_estimate_follows_its_own_outcomes(self):
        # qwen bene nel coding e male in revisione, glm il contrario: ogni coppia segue i propri esiti
        # (con le sole variabili modello + area le quattro stime sarebbero uguali)
        rows = ([(self.Q, "Esecuzione", 1.0)] * 9 + [(self.G, "Esecuzione", 0.0)] * 9
                + [(self.G, "Cervelletto", 1.0)] * 9 + [(self.Q, "Cervelletto", 0.0)] * 9)
        fit = self.x.Ridge(rows, [self.Q, self.G], self.AREAS)
        self.assertGreater(fit.predict(self.Q, "Esecuzione")[0], 0.8)
        self.assertLess(fit.predict(self.G, "Esecuzione")[0], 0.2)
        self.assertGreater(fit.predict(self.G, "Cervelletto")[0], 0.8)
        self.assertLess(fit.predict(self.Q, "Cervelletto")[0], 0.2)

    def test_tie_stops(self):
        # difetto: alla pari con il modello in uso la regola di prima non si fermava mai
        d3, _ = self.glm_coding([1.0] * 3)
        self.assertTrue(d3["explore"])               # dopo le 3 prove minime vale ancora la pena
        many, rows = self.glm_coding([1.0] * 120)
        self.assertFalse(many["explore"])
        self.assertLess(many["voi"], many["cost"])
        mu, sd = self.x.Ridge(rows, [self.Q, self.G], self.AREAS).predict(self.G, "Esecuzione")
        old = self.x.DEFAULTS["horizon"] * self.x.expected_improvement(mu, sd, mu)   # il candidato era il proprio paragone
        self.assertGreater(old, many["cost"])        # la regola di prima avrebbe continuato

    def test_trials_end_by_themselves(self):
        n = {}
        for name, y in (("pari", 1.0), ("perdente", 0.0)):
            out = []
            while len(out) < 200 and self.glm_coding(out)[0]["explore"]:
                out.append(y)
            n[name] = len(out)
        self.assertEqual(n["perdente"], 3)           # tre fallimenti: basta il minimo
        self.assertGreater(n["pari"], 3)
        self.assertLess(n["pari"], 120)              # alla pari perfetta (caso peggiore) servono molte prove, ma finiscono

    def test_clear_winner_stops(self):
        # candidato nettamente avanti (modello in uso 4 su 9): la scelta e' gia' chiara, altre prove non la cambiano
        rows = ([(self.Q, "Esecuzione", 1.0)] * 4 + [(self.Q, "Esecuzione", 0.0)] * 5
                + [(self.G, "Esecuzione", 1.0)] * 20)
        trial = {a: self.REF[a] + 20 for a in self.AREAS}
        dec = self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial, current=self.CUR)
        d = next(d for d in dec if (d["model"], d["area"]) == (self.G, "Esecuzione"))
        self.assertGreater(d["mu"], d["best"])
        self.assertFalse(d["explore"])

    def test_batch_value_below_perfect_information(self):
        # il valore di un lotto di prove non supera mai quello dell'informazione perfetta sullo scarto
        for outcomes in ([1.0] * 3, [1.0, 0.0, 1.0, 1.0], [0.0] * 5, [1.0] * 12):
            d, rows = self.glm_coding(outcomes)
            fit = self.x.Ridge(rows, [self.Q, self.G], self.AREAS)
            delta = [p - q for p, q in zip(fit.x(self.G, "Esecuzione"), fit.x(self.Q, "Esecuzione"))]
            sd_gap = (self.x.NOISE * fit.quad(delta, delta)) ** 0.5
            gap = fit.predict(self.G, "Esecuzione")[0] - fit.predict(self.Q, "Esecuzione")[0]
            perfect = self.x.DEFAULTS["horizon"] * self.x.expected_improvement(-abs(gap), sd_gap, 0.0)
            value, batch = self.x.trial_value(fit, self.G, "Esecuzione", self.Q, self.x.DEFAULTS["horizon"])
            self.assertGreaterEqual(batch, 1)
            self.assertLessEqual(value * batch, perfect + 1e-9)
        # senza alcun esito e senza modello in uso: nessun termine di paragone, si prova per il minimo di prove
        dec = self.x.decide([], [self.Q, self.G], self.AREAS, self.REF, {})
        self.assertTrue(all(d["explore"] and d["voi"] >= 0 for d in dec))

    def test_rows_sources(self):
        ev = [{"ev": "cpm_learn", "verified": True, "learned": [{"model": self.Q, "area": "Esecuzione", "verified": True}]},
              {"ev": "cpm_learn", "verified": None, "learned": []}, {"ev": "turn"}]
        self.assertEqual(self.x.rows_from_events(ev), [(self.Q, "Esecuzione", 1.0)])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.jsonl"
            p.write_text(json.dumps({"model": self.G, "area": "Esecuzione", "outcome": False}) + "\n"
                         + json.dumps({"model": self.G, "area": "Esecuzione", "outcome": None}) + "\n", encoding="utf-8")
            self.assertEqual(self.x.rows_from_trials(p), [(self.G, "Esecuzione", 0.0)])

    def campaign_files(self, d, rows, registered=("p01", "aaa")):
        res, reg = Path(d) / "results", Path(d) / "registro.jsonl"
        res.mkdir()
        reg.write_text(json.dumps({"nome": registered[0], "sha256": registered[1]}) + "\n", encoding="utf-8")
        (res / "campagna_p01.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return res, reg

    def test_rows_from_campaigns(self):
        row = {"protocollo": "p01", "protocollo_sha256": "aaa", "area": "Esecuzione"}
        rows = [dict(row, modello=self.Q, esito=True), dict(row, modello=self.G, esito=False),
                dict(row, modello=self.G, esito=None),                          # prova senza esito
                dict(row, modello=self.G, esito=True, protocollo_sha256="zzz")]  # misurata con un altro protocollo
        with tempfile.TemporaryDirectory() as d:
            res, reg = self.campaign_files(d, rows)
            self.assertEqual(self.x.rows_from_campaigns(res, reg),
                             [(self.Q, "Esecuzione", 1.0), (self.G, "Esecuzione", 0.0)])
            # i blocchi incompleti e i file di protocolli non registrati non contano
            (res / "campagna_p01.incompleti.jsonl").write_text(json.dumps(dict(row, modello=self.G, esito=True)) + "\n",
                                                                encoding="utf-8")
            (res / "campagna_p99.jsonl").write_text(json.dumps(dict(row, modello=self.G, esito=True)) + "\n",
                                                    encoding="utf-8")
            self.assertEqual(len(self.x.rows_from_campaigns(res, reg)), 2)
            self.assertEqual(self.x.rows_from_campaigns(res, Path(d) / "manca.jsonl"), [])

    def test_campaign_outcomes_close_a_pair(self):
        # come i dati reali: modelli in uso 8 su 9, glm nel coding 2 prove su 3 -> la regola chiede altre prove;
        # con gli esiti delle campagne (glm 5 su 34, qwen 21 su 34) la coppia e' chiusa senza altre prove
        rows = (self.real_rows(8) + [(self.Q, "Esecutivo", 0.0), (self.Q, "Esecuzione", 0.0), (self.G, "Cervelletto", 0.0)]
                + [(self.G, "Esecutivo", y) for y in (1.0, 0.0, 0.0)] + [(self.G, "Esecuzione", y) for y in (1.0, 1.0, 0.0)]
                + [(self.Q, "Cervelletto", 1.0)] * 3)
        trial = {a: self.REF[a] + 20 for a in self.AREAS}
        dec = self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial, current=self.CUR)
        self.assertTrue(next(x for x in dec if (x["model"], x["area"]) == (self.G, "Esecuzione"))["explore"])
        row = {"protocollo": "p01", "protocollo_sha256": "aaa", "area": "Esecuzione"}
        camp = ([dict(row, modello=self.G, esito=i < 5) for i in range(34)]
                + [dict(row, modello=self.Q, esito=i < 21) for i in range(34)])
        with tempfile.TemporaryDirectory() as tmp:
            more = self.x.rows_from_campaigns(*self.campaign_files(tmp, camp))
        self.assertEqual(len(more), 68)
        dec = self.x.decide(rows + more, [self.Q, self.G], self.AREAS, self.REF, trial, current=self.CUR)
        d = next(x for x in dec if (x["model"], x["area"]) == (self.G, "Esecuzione"))
        self.assertEqual(d["n"], 37)
        self.assertFalse(d["explore"])
        self.assertLess(d["mu"], d["best"])

    def test_excluded_pair_is_never_tried(self):
        # decisione I-23: il Revisore resta glm; qwen come Revisore non si prova, qualunque sia il VOI (I-39)
        trial = {a: self.REF[a] + 20 for a in self.AREAS}
        why = "I-23: il Revisore resta glm"
        cfg = {"exclude": [{"area": "Cervelletto", "model": self.Q, "reason": why}]}
        for rows in (self.real_rows(9) + [(self.Q, "Cervelletto", 1.0)] * 3,    # VOI sopra il costo
                     self.real_rows(9)):                                         # nessuna prova: sotto il minimo
            free = self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial, current=self.CUR)
            held = self.x.decide(rows, [self.Q, self.G], self.AREAS, self.REF, trial, cfg, self.CUR)
            pair = lambda dec: next(d for d in dec if (d["model"], d["area"]) == (self.Q, "Cervelletto"))
            self.assertTrue(pair(free)["explore"])
            self.assertIsNone(pair(free)["excluded"])
            self.assertFalse(pair(held)["explore"])
            self.assertEqual(pair(held)["excluded"], why)
            self.assertEqual(pair(held)["voi"], pair(free)["voi"])              # stima e VOI restano calcolati
            others = lambda dec: [d for d in dec if (d["model"], d["area"]) != (self.Q, "Cervelletto")]
            self.assertEqual(others(held), others(free))                        # le altre coppie non cambiano

    def test_copy_and_prune(self):
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d) / "ws"
            (ws / "proj").mkdir(parents=True)
            (ws / "proj" / "a.py").write_text("x = 1", encoding="utf-8")
            (ws / ".replay" / "old").mkdir(parents=True)
            (ws / "__pycache__").mkdir()
            self.x.copy_workspace(ws, Path(d) / "copia", {"__pycache__"})
            got = sorted(p.relative_to(Path(d) / "copia").as_posix() for p in (Path(d) / "copia").rglob("*"))
            self.assertEqual(got, ["proj", "proj/a.py"])
            root, arch = Path(d) / "rec", Path(d) / "arch"
            for i in range(4):
                (root / f"r{i}").mkdir(parents=True)
                os.utime(root / f"r{i}", (1000 + i, 1000 + i))
            self.x.prune_records(root, arch, keep=2)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["r2", "r3"])
            self.assertEqual(len(list(arch.iterdir())), 2)           # spostati, non cancellati


class TestEnergiaNetta(unittest.TestCase):
    """F2-05/F2-12: energia lorda e netta per compito e per scambio, con contatore e orologio finti."""

    def setUp(self):
        from unittest import mock
        from core import energy
        self.energy = energy
        self.clock = [0.0]
        self.counter = [1000.0]
        p = mock.patch.object(energy, "_now", lambda: self.clock[0])
        p.start()
        self.addCleanup(p.stop)

    def advance(self, secs, watts):
        self.clock[0] += secs
        self.counter[0] += secs * watts

    def test_net(self):
        net = self.energy.net
        self.assertEqual(net(500.0, 20.0, 10), 300.0)
        self.assertEqual(net(100.0, 20.0, 10), 0.0)       # mai negativa
        self.assertEqual(net(100.0, None, 10), 100.0)     # senza fondo resta la lorda
        self.assertIsNone(net(None, 20.0, 10))

    def test_load_share(self):
        self.assertEqual(self.energy.load_share(900.0, 30.0, 10.0), 300.0)
        self.assertEqual(self.energy.load_share(900.0, 5.0, 10.0), 900.0)   # load_s oltre la durata
        self.assertIsNone(self.energy.load_share(900.0, 30.0, 0.0))
        self.assertIsNone(self.energy.load_share(None, 30.0, 10.0))

    def test_baseline(self):
        async def fake_sleep(s):
            self.advance(s, 18.0)
        from unittest import mock
        with mock.patch.object(self.energy, "_sleep", fake_sleep):
            w = asyncio.run(self.energy.baseline_w(lambda: self.counter[0], 5))
        self.assertEqual(w, 18.0)
        self.assertIsNone(asyncio.run(self.energy.baseline_w(lambda: self.counter[0], 0)))
        self.assertIsNone(asyncio.run(self.energy.baseline_w(lambda: None, 0.01)))

    def test_task_and_swap(self):
        te = self.energy.TaskEnergy(lambda: self.counter[0])
        te.begin(20.0)
        self.advance(10, 200)                       # turno sul primo modello: 2000 J
        mark = te.swap_start("a", "b")
        self.advance(4, 50)                         # scarico e attesa RAM: 200 J
        te.swap_ready(mark)
        self.assertIsNone(te.call_done("a", 999.0, 1.0, 1.0))   # chiamata a un altro modello: non chiude
        rec = te.call_done("b", 3000.0, 30.0, 10.0)             # prima chiamata a b: 1/3 e' caricamento
        self.assertEqual(rec["gross_j"], 1200.0)                # 200 + 1000
        self.assertEqual(rec["seconds"], 14.0)
        self.assertEqual(rec["net_j"], 920.0)                   # 1200 - 20 W x 14 s
        self.assertIsNone(te.call_done("b", 3000.0, 30.0, 10.0))  # lo scambio si chiude una volta sola
        self.advance(30, 100)
        te.stop()
        self.advance(5, 30)                         # finestra del fondo finale: fuori dal compito
        r = te.finish(24.0)
        self.assertEqual(r["seconds"], 44.0)
        self.assertEqual(r["gross_j"], 5200.0)      # 2000 + 200 + 3000
        self.assertEqual(r["base_w"], 22.0)
        self.assertEqual(r["net_j"], round(5200 - 22 * 44, 1))
        self.assertEqual((r["swaps"], r["swap_gross_j"], r["swap_net_j"]), (1, 1200.0, 920.0))
        self.assertEqual(r["model_changes"], 1)
        te2 = self.energy.TaskEnergy(lambda: self.counter[0])
        te2.begin(None)
        te2.swap_ready(te2.swap_start(None, "a"))          # primo caricamento: cambio, non scambio
        te2.call_done("a", 100.0, 10.0, 5.0)
        te2.stop()
        self.assertEqual((te2.report()["model_changes"], te2.report()["swaps"]), (1, 0))

    def test_no_gpu(self):
        te = self.energy.TaskEnergy(lambda: None)
        te.begin(None)
        te.swap_ready(te.swap_start(None, "b"))
        rec = te.call_done("b", None, 10.0, 5.0)
        self.assertIsNone(rec["gross_j"])
        te.stop()
        r = te.finish(None)
        self.assertEqual((r["gross_j"], r["net_j"], r["base_w"], r["swap_net_j"]), (None, None, None, None))


class TestStatisticheAppaiate(unittest.TestCase):
    """F2-12: McNemar esatto e test esatto dei segni, valori calcolati a mano."""

    def setUp(self):
        from core import stats
        self.s = stats

    def test_mcnemar(self):
        self.assertEqual(self.s.mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(self.s.mcnemar_exact(6, 0), 2 / 64)          # 0,03125
        self.assertAlmostEqual(self.s.mcnemar_exact(0, 5), 2 / 32)          # 0,0625: non basta
        self.assertAlmostEqual(self.s.mcnemar_exact(1, 7), 2 * 9 / 256)     # (1 + 8) / 2^8, due code
        self.assertEqual(self.s.mcnemar_exact(3, 3), 1.0)
        self.assertEqual(self.s.min_discordant(0.05), 6)

    def test_segni(self):
        p, exact = self.s.sign_flip([1.0, 2.0, 3.0])
        self.assertTrue(exact)
        self.assertAlmostEqual(p, 2 / 8)                   # solo +++ e --- arrivano a |6|
        self.assertEqual(self.s.sign_flip([0.0, 0.0]), (1.0, True))
        p, _ = self.s.sign_flip([5.0] * 8)
        self.assertAlmostEqual(p, 2 / 256)
        p, exact = self.s.sign_flip([1.0] * 20, rounds=2000)   # oltre MAX_EXACT: Monte Carlo segnalato
        self.assertFalse(exact)
        self.assertLess(p, 0.01)

    def test_riassunti(self):
        r = self.s.paired_binary([(True, False)] * 6 + [(True, True)] * 4)
        self.assertEqual((r["solo_a"], r["solo_b"], r["diff"]), (6, 0, -0.6))
        self.assertAlmostEqual(r["p"], 0.0312, places=4)
        c = self.s.paired_continuous([(100.0, 60.0), (200.0, 150.0), (None, 1.0)])
        self.assertEqual((c["n"], c["mediana_a"], c["mediana_b"], c["media_diff"]), (2, 150.0, 105.0, -45.0))

    def test_holm(self):
        """F2-14: correzione di Holm, valori calcolati a mano."""
        for got, want in zip(self.s.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06]):
            self.assertAlmostEqual(got, want)
        self.assertEqual(self.s.holm([0.5, 0.6]), [1.0, 1.0])
        self.assertEqual(self.s.holm([0.02]), [0.02])
        self.assertEqual(self.s.holm([]), [])

    def test_contro_il_caso(self):
        """F2-14: politica contro scelta a caso. Tabella di p01: 6 solo A, 1 solo B, 1 entrambi, 2 nessuno."""
        table = ([{"A": True, "B": False}] * 6 + [{"A": False, "B": True}] + [{"A": True, "B": True}]
                 + [{"A": False, "B": False}] * 2)
        r = self.s.random_policy_test(table, ["A"] * 10)
        self.assertEqual((r["n"], r["politica_ok"], r["caso_atteso"]), (10, 7, 4.5))
        self.assertAlmostEqual(r["p_sopra"], 8 / 128, places=4)       # P(Bin(7, 1/2) >= 6): test dei segni a una coda
        self.assertAlmostEqual(r["p_sotto"], 127 / 128, places=4)
        r = self.s.random_policy_test(table, ["B"] * 10)               # la scelta opposta e' lo specchio
        self.assertEqual(r["politica_ok"], 2)
        self.assertAlmostEqual(r["p_sotto"], 8 / 128, places=4)
        r = self.s.random_policy_test([{"A": True, "B": False, "C": False}] * 3, ["A"] * 3)
        self.assertAlmostEqual(r["p_sopra"], round(1 / 27, 4), places=4)   # tre candidati: il caso indovina 1 volta su 3
        self.assertEqual(r["caso_atteso"], 1.0)

    def test_pareggio(self):
        self.assertEqual(self.s.break_even(41000, 8200, 4400), 10.8)
        self.assertIsNone(self.s.break_even(41000, 4000, 5000))        # la scelta appresa costa di piu': mai
        self.assertIsNone(self.s.break_even(None, 8200, 4400))
        self.assertIsNone(self.s.break_even(41000, None, 4400))


class TestCampagna(unittest.TestCase):
    """F2-12: protocollo registrato prima, blocchi completi, ripresa senza dati mescolati."""

    def setUp(self):
        from core import campaign
        self.c = campaign
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.p = {"nome": "prova", "scopo": "x", "area": "Esecuzione", "varianti": {"A": "m1", "B": "m2"},
                  "compiti": ["t1", "t2"], "blocchi": 3, "seme": 7,
                  "soglie": {"alfa": 0.05, "diff_min_esito": 0.3, "rapporto_energia_max": 0.8}, "regola": "r"}
        self.path = self.dir / "prova.json"
        self.path.write_text(json.dumps(self.p), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def rows(self, sha, blocks, esito_a=True, esito_b=True, j_a=1000.0, j_b=1000.0):
        out = []
        for units in self.c.plan(self.p):
            if units[0]["blocco"] in blocks:
                for u in units:
                    a = u["variante"] == "A"
                    out.append(dict(u, protocollo_sha256=sha, esito=esito_a if a else esito_b,
                                    net_j=j_a if a else j_b, secondi=60.0))
        return out

    def test_registro_e_modifica(self):
        with self.assertRaises(self.c.ProtocolError):
            self.c.load(self.path)                           # non registrato
        e = self.c.register(self.path)
        p, e2 = self.c.load(self.path)
        self.assertEqual(e2["sha256"], e["sha256"])
        with self.assertRaises(self.c.ProtocolError):
            self.c.register(self.path)                       # una volta sola
        self.path.write_text(json.dumps(dict(self.p, soglie=dict(self.p["soglie"], alfa=0.2))), encoding="utf-8")
        with self.assertRaises(self.c.ProtocolError) as cm:
            self.c.load(self.path)                           # soglie cambiate dopo la registrazione
        self.assertIn("modificato", str(cm.exception))
        bad = dict(self.p, nome="senza_soglie", soglie={"alfa": 0.05})
        (self.dir / "b.json").write_text(json.dumps(bad), encoding="utf-8")
        with self.assertRaises(self.c.ProtocolError):
            self.c.register(self.dir / "b.json")

    def test_piano_bilanciato_e_ripetibile(self):
        pl = self.c.plan(self.p)
        self.assertEqual(pl, self.c.plan(self.p))
        self.assertEqual(len(pl), 3)
        for units in pl:
            arms = [u["variante"] for u in units]
            self.assertEqual(sorted(arms), ["A", "A", "B", "B"])
            self.assertEqual(sum(1 for x, y in zip(arms, arms[1:]) if x != y), 1)   # un solo cambio di modello
            self.assertEqual(sorted(u["compito"] for u in units if u["variante"] == "A"), ["t1", "t2"])

    def test_ripresa(self):
        sha = "abc"
        res = self.dir / "campagna_prova.jsonl"
        partial = self.rows(sha, {2})[:3]                    # blocco 2 interrotto dopo 3 prove su 4
        for r in self.rows(sha, {1}) + partial:
            self.c.append(res, r)
        keep, todo = self.c.resume(res, self.p, sha)
        self.assertEqual(todo, [2, 3])
        self.assertEqual({r["blocco"] for r in keep}, {1})
        lines = [json.loads(x) for x in res.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(lines), 4)
        side = [json.loads(x) for x in res.with_suffix(".incompleti.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(side), 3)                       # spostate, non cancellate
        for r in self.rows(sha, {2}):                        # il blocco 2 si ripete da capo
            self.c.append(res, r)
        keep, todo = self.c.resume(res, self.p, sha)
        self.assertEqual((len(keep), todo), (8, [3]))
        self.c.append(res, dict(self.rows(sha, {3})[0], protocollo_sha256="altro"))
        with self.assertRaises(self.c.ProtocolError):
            self.c.resume(res, self.p, sha)                  # righe di un'altra versione del protocollo

    def test_analisi_e_soglie(self):
        sha = "abc"
        p = dict(self.p, blocchi=4, compiti=["t1", "t2"])
        self.p = p
        a = self.c.analyse(self.rows(sha, {1, 2, 3}, esito_a=True, esito_b=False), p, sha)
        self.assertEqual((a["coppie"], a["esito"]["solo_a"]), (6, 6))
        self.assertEqual(a["decisione"], "A migliore")       # 6 discordanti: p 0,031
        self.assertEqual(a["blocchi_mancanti"], [4])
        a = self.c.analyse(self.rows(sha, {1, 2}, esito_a=True, esito_b=False), p, sha)
        self.assertEqual(a["decisione"], "nessuna differenza dimostrata")    # 4 discordanti: troppo poche
        a = self.c.analyse(self.rows(sha, {1, 2, 3, 4}, j_a=1000.0, j_b=600.0), p, sha)
        self.assertEqual(a["decisione"], "B consuma meno senza esiti peggiori")
        self.assertEqual(a["energia_netta_j"]["rapporto_mediane"], 0.6)
        a = self.c.analyse(self.rows(sha, {1, 2, 3, 4}, j_a=1000.0, j_b=900.0), p, sha)
        self.assertEqual(a["decisione"], "nessuna differenza dimostrata")    # risparmio sotto soglia

    # ---- F2-14
    def table(self, p, sha, fn):
        """Una riga per unita' del piano: fn(unita') -> (esito, joule netti)."""
        out = []
        for units in self.c.plan(p):
            for u in units:
                ok, j = fn(u)
                out.append(dict(u, protocollo_sha256=sha, esito=ok, net_j=j, secondi=60.0))
        return out

    def test_sorgenti_congelati(self):
        src = self.dir / "src"
        src.mkdir()
        (src / "a.py").write_text("x = 1\n", encoding="utf-8")
        with self.assertRaises(self.c.ProtocolError):
            self.c.validate(dict(self.p, schema=2))                  # schema 2 senza elenco dei sorgenti
        p = dict(self.p, nome="congelato", schema=2, sorgenti=["src/a.py"])
        path = self.dir / "congelato.json"
        path.write_text(json.dumps(p), encoding="utf-8")
        e = self.c.register(path, root=self.dir, extra={"compiti": {"t1": "aa"}, "modelli": {"m1": "d1"}})
        self.assertEqual(list(e["sorgenti"]), ["src/a.py"])
        self.c.load(path, root=self.dir)
        self.c.verify(e, {"compiti": {"t1": "aa"}, "modelli": {"m1": "d1"}})
        with self.assertRaises(self.c.ProtocolError) as cm:
            self.c.verify(e, {"compiti": {"t1": "aa"}, "modelli": {"m1": "ALTRO"}})   # modello aggiornato
        self.assertIn("modelli", str(cm.exception))
        with self.assertRaises(self.c.ProtocolError):
            self.c.verify(e, {"modelli": {"m1": "d1"}})              # registro del compito sparito o cambiato
        (src / "a.py").write_text("x = 2\n", encoding="utf-8")
        with self.assertRaises(self.c.ProtocolError) as cm:
            self.c.load(path, root=self.dir)                         # codice cambiato dopo la registrazione
        self.assertIn("sorgenti modificati", str(cm.exception))
        miss = dict(p, nome="manca", sorgenti=["src/non_esiste.py"])
        (self.dir / "manca.json").write_text(json.dumps(miss), encoding="utf-8")
        with self.assertRaises(self.c.ProtocolError):
            self.c.register(self.dir / "manca.json", root=self.dir)
        d1 = self.c.tree_digest(src)
        (src / "b.txt").write_text("nuovo", encoding="utf-8")
        self.assertNotEqual(d1, self.c.tree_digest(src))

    def test_piu_confronti_con_holm(self):
        sha = "abc"
        three = dict(self.p, blocchi=4, varianti={"A": "m1", "B": "m2", "C": "m3"},
                     confronti=[["A", "B"], ["A", "C"]])
        for units in self.c.plan(three):                             # un blocco = ogni compito con ogni variante
            self.assertEqual(sorted(u["variante"] for u in units), ["A", "A", "B", "B", "C", "C"])
        rows = self.table(three, sha, lambda u: (u["variante"] == "A" or u["blocco"] == 4, 1000.0))
        a = self.c.analyse(rows, three, sha)
        self.assertEqual(len(a["confronti"]), 2)
        for c in a["confronti"]:                                     # 6 discordanti su 8: p 0,031, con Holm 0,0625
            self.assertEqual((c["esito"]["solo_a"], c["esito"]["p"], c["esito"]["p_holm"]), (6, 0.0312, 0.0625))
            self.assertEqual(c["decisione"], "nessuna differenza dimostrata")
        one = dict(three, confronti=[["A", "B"]])                    # lo stesso dato con un solo confronto passa
        a = self.c.analyse(rows, one, sha)
        self.assertEqual(a["decisione"], "A migliore")
        self.assertNotIn("p_holm", a["esito"])
        with self.assertRaises(self.c.ProtocolError):
            self.c.validate(dict(three, confronti=[["A", "Z"]]))

    def test_controllo_casuale(self):
        sha = "abc"
        p = dict(self.p, nome="caso", blocchi=5, primario="controllo_casuale",
                 controllo_casuale={"primaria": "primo", "politiche": {"primo": {"tipo": "cpm01", "caricato": "m1"},
                                                                       "dopo": {"tipo": "cpm01", "caricato": "m2"}}})
        path = self.dir / "caso.json"
        path.write_text(json.dumps(p), encoding="utf-8")
        with self.assertRaises(self.c.ProtocolError):
            self.c.register(path)                                    # la scelta va fissata prima delle misure
        with self.assertRaises(self.c.ProtocolError):
            self.c.register(path, extra={"politiche": {"primo": {"scelta": "Z"}, "dopo": {"scelta": "B"}}})
        e = self.c.register(path, extra={"politiche": {"primo": {"scelta": "A"}, "dopo": {"scelta": "B"}},
                                         "apprendimento": {"net_j": 41000}})
        rows = self.table(p, sha, lambda u: (u["variante"] == "A", 3000.0 if u["variante"] == "A" else 5000.0))
        a = self.c.analyse(rows, p, sha, e)
        primo, dopo = a["controllo_casuale"]["primo"], a["controllo_casuale"]["dopo"]
        self.assertEqual((primo["n"], primo["politica_ok"], primo["caso_atteso"]), (10, 10, 5.0))
        self.assertAlmostEqual(primo["p_sopra"], round(1 / 1024, 4), places=4)
        self.assertEqual(primo["esito"], "meglio del caso")
        self.assertEqual((primo["politica_j"], primo["caso_j_atteso"]), (30000, 40000))   # stesso numero di prove
        self.assertEqual((primo["j_per_successo_politica"], primo["j_per_successo_caso"]), (3000, 8000))
        self.assertEqual(primo["pareggio_successi"], 8.2)            # 41000 J / (8000 - 3000) J per successo
        self.assertEqual((dopo["politica_ok"], dopo["esito"], dopo["pareggio_successi"]), (0, "peggio del caso", None))
        self.assertEqual(a["decisione"], "politica primo (A): meglio del caso")
        self.assertEqual(a["confronto_secondario"], "A migliore")
        # esiti uguali fra le varianti: la politica non si distingue dal caso
        same = self.table(p, sha, lambda u: (u["blocco"] % 2 == 0, 1000.0))
        a = self.c.analyse(same, p, sha, e)
        self.assertEqual(a["controllo_casuale"]["primo"]["esito"], "non distinguibile dal caso")


if __name__ == "__main__":
    unittest.main()
