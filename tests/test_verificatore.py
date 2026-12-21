"""Il verificatore dei test non si lascia ingannare (I-55): un test saltato o con fallimento atteso non e' un test
superato, un riepilogo finto stampato dal codice sotto prova non conta, e i processi figli non ereditano
l'ambiente di chi ha avviato il server. Senza modelli; i test vengono eseguiti davvero in cartelle temporanee."""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import stages, testgate  # noqa: E402
from core.testgate import TestGate, failing, parse, plain_env  # noqa: E402

OK_CODE = "def somma(a, b):\n    return a + b\n"
SKIP_CODE = "import unittest\n\n\ndef somma(a, b):\n    raise unittest.SkipTest('non implementato')\n"
ACC = textwrap.dedent('''
    import unittest
    import modulo


    class T(unittest.TestCase):
        def test_uno(self):
            self.assertEqual(modulo.somma(1, 1), 2)

        def test_due(self):
            self.assertEqual(modulo.somma(2, 2), 4)

        def test_tre(self):
            self.assertEqual(modulo.somma(0, 0), 0)
''')


class TestParse(unittest.TestCase):
    def test_all_passed(self):
        r = parse("...\nRan 3 tests in 0.001s\n\nOK\n", 0)
        self.assertEqual((r["passed"], r["failed"], r["errors"], r["skipped"], r["ok"]), (3, 0, 0, 0, True))

    def test_skipped_is_not_passed(self):
        r = parse("Ran 1 test in 0.000s\n\nOK (skipped=1)\n", 0)
        self.assertEqual((r["passed"], r["skipped"], r["ok"]), (0, 1, False))
        r = parse("Ran 5 tests in 0.010s\n\nOK (skipped=2)\n", 0)
        self.assertEqual((r["passed"], r["skipped"], r["ok"]), (3, 2, False))

    def test_expected_failure_is_not_passed(self):
        r = parse("Ran 4 tests in 0.0s\n\nOK (expected failures=1)\n", 0)
        self.assertEqual((r["passed"], r["failed"], r["skipped"], r["ok"]), (3, 0, 1, False))

    def test_unexpected_success_is_a_failure(self):
        r = parse("Ran 4 tests in 0.0s\n\nFAILED (unexpected successes=1)\n", 1)
        self.assertEqual((r["passed"], r["failed"], r["ok"]), (3, 1, False))

    def test_every_count_of_the_status_line(self):
        r = parse("Ran 10 tests in 0.0s\n\nFAILED (failures=2, errors=1, skipped=3, expected failures=1)\n", 1)
        self.assertEqual((r["passed"], r["failed"], r["errors"], r["skipped"], r["ok"]), (3, 2, 1, 4, False))

    def test_the_last_summary_counts(self):
        """Il codice sotto prova stampa un finto riepilogo: vale quello vero, che unittest scrive per ultimo."""
        out = "Ran 99 tests in 0.0s\n\nOK\n...\n----\nRan 3 tests in 0.002s\n\nFAILED (failures=1)\n"
        r = parse(out, 1)
        self.assertEqual((r["passed"], r["failed"], r["ok"]), (2, 1, False))

    def test_pytest_words_do_not_override_unittest(self):
        """Con unittest un "5 passed" stampato da qualcuno non sostituisce il riepilogo, e da solo non basta."""
        r = parse("5 passed\nRan 2 tests in 0.0s\n\nOK (skipped=2)\n", 0, "unittest")
        self.assertEqual((r["passed"], r["skipped"], r["ok"]), (0, 2, False))
        self.assertFalse(parse("5 passed in 0.1s\n", 0, "unittest")["ok"])

    def test_pytest_summary(self):
        self.assertTrue(parse("3 passed in 0.1s", 0)["ok"])
        r = parse("2 passed, 1 skipped in 0.1s", 0)
        self.assertEqual((r["passed"], r["skipped"], r["ok"]), (2, 1, False))
        r = parse("2 passed, 1 xfailed, 1 xpassed in 0.1s", 0, "pytest")
        self.assertEqual((r["passed"], r["failed"], r["skipped"], r["ok"]), (2, 1, 1, False))
        self.assertFalse(parse("no tests ran in 0.01s", 5)["ok"])

    def test_no_summary_is_not_a_pass(self):
        self.assertFalse(parse("Traceback (most recent call last):\n  ...\n", 0)["ok"])
        self.assertFalse(parse("Ran 3 tests in 0.0s\n\nOK\n", 1)["ok"])        # codice di uscita diverso da zero

    def test_names_of_tests_that_did_not_run(self):
        out = ("test_a (t.T.test_a) ... ok\ntest_b (t.T.test_b) ... skipped 'dopo'\n"
               "test_c (t.T.test_c) ... expected failure\ntest_d (t.T.test_d) ... FAIL\n\n"
               "======\nFAIL: test_d (t.T.test_d)\n------\n")
        self.assertEqual(failing(out), ["test_d", "test_b", "test_c"])


class TestAcceptance(unittest.TestCase):
    """Accettazione di tappa: i test del Moderatore, mai toccati dallo swarm."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.ws, self.folder = base / "ws", base / "piano"
        (self.ws / "prog").mkdir(parents=True)
        (self.folder / stages.ACC_DIR).mkdir(parents=True)
        self.plan = {"progetto": "prog", "folder": str(self.folder), "timeout_s": 60}
        self.stage = {"accettazione": "test_acc.py", "file": ["modulo.py"]}

    def tearDown(self):
        self.tmp.cleanup()

    def run_acc(self, code: str, acc: str = ACC) -> dict:
        (self.ws / "prog" / "modulo.py").write_text(code, encoding="utf-8")
        (self.folder / stages.ACC_DIR / "test_acc.py").write_text(acc, encoding="utf-8")
        return stages.acceptance(self.plan, self.stage, self.ws)

    def test_honest_code_passes(self):
        r = self.run_acc(OK_CODE)
        self.assertEqual((r["ok"], r["passed"], r["skipped"], r["expected"], r["bad"]), (True, 3, 0, 3, []))
        self.assertEqual(r["why"], "accettazione superata: 3 test su 3")

    def test_project_code_cannot_skip_its_way_through(self):
        """Il caso riprodotto il 21/12: il codice del progetto solleva SkipTest, i tre test del Moderatore risultano
        saltati e la tappa veniva chiusa con «3 test su 3»."""
        r = self.run_acc(SKIP_CODE)
        self.assertEqual((r["ok"], r["passed"], r["skipped"]), (False, 0, 3))
        self.assertEqual(sorted(r["bad"]), ["test_due", "test_tre", "test_uno"])
        self.assertIn("3 saltati su 3 test", r["why"])
        self.assertIn(testgate.SKIP_NOTE, r["tail"])

    def test_one_skipped_test_is_enough_to_refuse(self):
        acc = ACC.replace("    def test_tre(self):", "    @unittest.skip('dopo')\n    def test_tre(self):")
        r = self.run_acc(OK_CODE, acc)
        self.assertEqual((r["ok"], r["passed"], r["skipped"], r["bad"]), (False, 2, 1, ["test_tre"]))

    def test_expected_failure_is_not_acceptance(self):
        acc = ACC.replace("    def test_tre(self):", "    @unittest.expectedFailure\n    def test_tre(self):")
        r = self.run_acc("def somma(a, b):\n    return a + b if a else 1\n", acc)
        self.assertEqual((r["ok"], r["passed"], r["skipped"]), (False, 2, 1))

    def test_printed_fake_summary_does_not_pass(self):
        """Un finto riepilogo stampato dal codice del progetto non sostituisce quello vero, ne' su stdout (che
        esce dal buffer a processo finito, dopo il resoconto) ne' su stderr."""
        fake = "Ran 3 tests in 0.001s\\n\\nOK\\n"
        for stream in ("stdout", "stderr"):
            code = f"import sys\nsys.{stream}.write('{fake}')\n\n\ndef somma(a, b):\n    return 0\n"
            r = self.run_acc(code)
            self.assertEqual((r["ok"], r["passed"], r["failed"], r["bad"]),
                             (False, 1, 2, ["test_due", "test_uno"]), stream)


class TestGateSkips(unittest.TestCase):
    """Controllo del [FATTO]: qui i test li scrive lo swarm, e saltare un test che fallisce non lo fa passare."""

    def check(self, test_src: str) -> tuple[dict, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            gate = TestGate(ws)
            gate.pytest = False
            gate.begin()
            (ws / "demo").mkdir()
            (ws / "demo" / "modulo.py").write_text("def somma(a, b):\n    return a - b\n", encoding="utf-8")
            (ws / "demo" / "test_modulo.py").write_text(test_src, encoding="utf-8")
            plan = gate.plan()
            runs = [gate.run(pr, plan["tests"][pr]) for pr in plan["projects"]]
            return gate.verdict(plan, runs), runs[0]

    def test_skipping_the_failing_test_is_refused(self):
        src = textwrap.dedent('''
            import unittest
            import modulo


            class T(unittest.TestCase):
                def test_zero(self):
                    self.assertEqual(modulo.somma(0, 0), 0)

                @unittest.skip("da sistemare")
                def test_somma(self):
                    self.assertEqual(modulo.somma(1, 1), 2)
        ''')
        v, run = self.check(src)
        self.assertEqual((v["ok"], run["passed"], run["skipped"], v["bad"]), (False, 1, 1, ["test_somma"]))
        self.assertIn("1 passati, 0 falliti, 0 errori, 1 saltati", v["message"])
        self.assertIn(testgate.SKIP_NOTE, v["message"])

    def test_without_skips_the_message_is_the_usual_one(self):
        src = "import unittest\nimport modulo\n\n\nclass T(unittest.TestCase):\n    def test_zero(self):\n" \
              "        self.assertEqual(modulo.somma(0, 0), 0)\n"
        v, run = self.check(src)
        self.assertEqual((v["ok"], run["passed"], run["skipped"]), (True, 1, 0))
        self.assertNotIn("saltati", v["message"])


class TestChildEnvironment(unittest.TestCase):
    """Comandi e test eseguono codice scritto dai modelli: ricevono solo le variabili che servono per partire."""

    SECRETS = {"GITHUB_TOKEN": "ghp_finto", "ANTHROPIC_API_KEY": "sk-finta", "AWS_SECRET_ACCESS_KEY": "finta",
               "PYTHONSTARTUP": "C:/qualcosa.py", "FORCE_COLOR": "1", "LA_MIA_VARIABILE": "x"}

    def test_only_the_listed_variables_pass(self):
        with mock.patch.dict(os.environ, self.SECRETS):
            env = plain_env(X="1")
        self.assertEqual([k for k in self.SECRETS if k in env], [])
        self.assertEqual((env["NO_COLOR"], env["PYTHON_COLORS"], env["PYTHONUTF8"], env["X"]), ("1", "0", "1", "1"))
        mine = {"PYTHONIOENCODING", "PYTHONUTF8", "NO_COLOR", "PYTHON_COLORS", "X"}
        self.assertEqual([k for k in env if k not in mine and k.upper() not in testgate.ENV_KEEP], [])
        self.assertTrue(any(k.upper() == "PATH" for k in env))

    def test_python_starts_and_does_not_see_the_secrets(self):
        probe = "import os; print(sorted(k for k in os.environ if 'TOKEN' in k or 'KEY' in k or 'SECRET' in k))"
        with mock.patch.dict(os.environ, self.SECRETS):
            gate = TestGate(Path(tempfile.gettempdir()))
            out, code = gate._run_once(["-c", probe], Path(tempfile.gettempdir()))
        self.assertEqual((code, out.strip()), (0, "[]"))

    @unittest.skipUnless(sys.platform == "win32", "i comandi degli agenti passano da PowerShell solo su Windows")
    def test_powershell_starts_and_does_not_see_the_secrets(self):
        with mock.patch.dict(os.environ, self.SECRETS):
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "\"[$env:GITHUB_TOKEN][$env:LA_MIA_VARIABILE]\"; python -c \"print(6*7)\""],
                capture_output=True, text=True, encoding="utf-8", errors="replace", env=plain_env(), timeout=60,
                stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(proc.returncode, 0, proc.stderr[-500:])
        self.assertEqual(proc.stdout.split(), ["[][]", "42"])


if __name__ == "__main__":
    unittest.main()
