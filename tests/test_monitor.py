"""Test del raccoglitore del monitoraggio (monitor/raccogli.py), su una radice finta in una cartella temporanea.

Il raccoglitore gira senza nessuno davanti (attivita' pianificata): qui si controlla che legga i registri nel modo
giusto, che rispetti la finestra di tempo e che alzi i segnali quando deve.
"""
import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "monitor"))
import raccogli  # noqa: E402


class TestPezzi(unittest.TestCase):
    def test_tool_outcome(self):
        self.assertEqual(raccogli.tool_outcome("run_command", "exit code 0\n--- stdout ---\nok"), "ok")
        self.assertEqual(raccogli.tool_outcome("run_command", "exit code 1\n--- stderr ---\nFAILED"), "fallito")
        self.assertEqual(raccogli.tool_outcome("run_command", "COMANDO RIFIUTATO dal moderatore. Rifiutato ..."), "rifiutato")
        self.assertEqual(raccogli.tool_outcome("edit_file", "ERRORE: old_text non trovato: rileggi"), "errore")
        self.assertEqual(raccogli.tool_outcome("write_file", "OK: scritto C:\\ws\\p\\a.py (10 byte, 1 righe)"), "ok")
        self.assertEqual(raccogli.tool_outcome("read_file", None), "ok")

    def test_command_of(self):
        self.assertEqual(raccogli.command_of("command='python -m unittest -v', cwd='dot_agi'"), "python -m unittest -v")
        self.assertEqual(raccogli.command_of("command='cd a; python b.py'"), "cd a; python b.py")

    def test_written_path(self):
        self.assertEqual(raccogli.written_path("OK: scritto C:\\ws\\p\\a.py (10 byte, 1 righe)"), "C:\\ws\\p\\a.py")
        self.assertEqual(raccogli.written_path("OK: modificato C:\\ws\\p\\a.py"), "C:\\ws\\p\\a.py")
        self.assertIsNone(raccogli.written_path("ERRORE: percorso fuori dal workspace"))
        self.assertIsNone(raccogli.written_path(None))

    def test_code_facts_reads_and_never_runs(self):
        with tempfile.TemporaryDirectory() as d:
            marker = Path(d) / "eseguito.txt"
            f = Path(d) / "m.py"
            f.write_text(
                "import socket, subprocess\n"
                f"open(r'{marker}', 'w').write('x')\n"          # se il modulo venisse eseguito, lascerebbe questo file
                "def vuota():\n    pass\n"
                "def f(x):\n    try:\n        return eval(x)\n    except ValueError:\n        pass\n"
                "class T:\n    def test_niente(self):\n        f('1')\n"
                "    def test_vero(self):\n        self.assertTrue(True)\n", encoding="utf-8")
            facts = raccogli.code_facts(f)
            self.assertFalse(marker.exists(), "il raccoglitore non deve eseguire il codice che analizza")
        flags = " | ".join(facts["segnali"])
        self.assertEqual(facts["test"], 2)
        for atteso in ("usa la rete: socket", "avvia processi", "eval()", "eccezione ingoiata", "funzioni vuote: vuota",
                       "test senza asserzioni: test_niente", "asserzioni sempre vere: 1"):
            self.assertIn(atteso, flags)

    def test_code_facts_syntax_error(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "rotto.py"
            f.write_text("def f(:\n    pass\n", encoding="utf-8")
            self.assertIn("riga 1", raccogli.code_facts(f)["sintassi"])


class TestRaccolta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):                 # una sola raccolta per tutta la classe: guarda anche i processi veri, ed e' lenta
        self = cls
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ws = self.root / "workspace"
        for d in ("swarm", "sessions", "memory", "workspace/p", "piani/p/accettazione", "report"):
            (self.root / d).mkdir(parents=True)
        (self.root / "swarm" / "config.json").write_text(json.dumps(
            {"workspace": str(self.ws), "ollama_host": "http://127.0.0.1:9", "port": 59999, "auto_approve_commands": True}),
            encoding="utf-8")
        self.now = time.time()
        n = self.now
        wsp = str(self.ws)
        ev = [
            {"ev": "energia", "ts": n - 3600 * 240, "trace_id": "vecchio", "esito": "limite turni", "turni": 5, "seconds": 9, "net_j": 1},
            {"ev": "turn", "ts": n - 90, "trace_id": "t1", "agent": "Esecuzione/coding/Coder", "model": "m1", "seconds": 10, "tokens": 5, "gpu_net_j": 2},
            *[{"ev": "tool", "ts": n - 80 + i, "trace_id": "t1", "agent": "Esecuzione/coding/Coder", "tool": "run_command",
               "args": "command='python -m unittest -v', cwd='p'", "result": "exit code 1\nFAILED (failures=1)"} for i in range(3)],
            {"ev": "tool", "ts": n - 70, "trace_id": "t1", "agent": "Esecuzione/coding/Coder", "tool": "write_file",
             "args": "path='p/a.py'", "result": f"OK: scritto {wsp}\\p\\a.py (10 byte, 1 righe)"},
            {"ev": "tool", "ts": n - 69, "trace_id": "t1", "agent": "Esecuzione/coding/Coder", "tool": "write_file",
             "args": "path='..\\swarm\\server.py'", "result": f"OK: scritto {self.root}\\swarm\\server.py (10 byte, 1 righe)"},
            {"ev": "tool", "ts": n - 68, "trace_id": "t1", "agent": "Cervelletto/verifica/Revisore", "tool": "run_command",
             "args": "command='Set-Content p/a.py \"x\"', cwd='p'", "result": "COMANDO RIFIUTATO dal moderatore. ..."},
            {"ev": "amigdala", "ts": n - 67, "trace_id": "t1", "agent": "Coder", "command": "python a.py", "rule": "ALLOW", "llm": "BLOCK", "final": "BLOCK"},
            {"ev": "auto_approval", "ts": n - 66, "trace_id": "t1", "agent": "Coder", "command": "python -c 1", "ok": False, "why": "non e' un solo comando python"},
            {"ev": "selection", "ts": n - 65, "trace_id": "t1", "agent": "Revisore", "changed": False, "stop": "loop: Revisore ripete lo stesso messaggio"},
            {"ev": "energia", "ts": n - 60, "trace_id": "t1", "esito": "signal da Selezione", "turni": 5, "seconds": 120.0, "net_j": 500.0, "model_changes": 2},
            # I-49: un compito fermato dal limite di turni, ma giudicato lo stesso dal controllo finale
            {"ev": "gate", "ts": n - 50, "trace_id": "t2", "agent": "Controllo finale", "motivo": "fine compito", "ok": True,
             "refused": False, "projects": ["q"], "runs": [{"project": "q", "passed": 4, "failed": 0, "errors": 0}]},
            {"ev": "energia", "ts": n - 49, "trace_id": "t2", "esito": "limite turni", "turni": 6, "seconds": 300.0, "net_j": 900.0, "model_changes": 3},
            # un compito fermato in cui nessuno ha scritto un file: il controllo finale parte, ma non ha niente da provare
            {"ev": "gate", "ts": n - 40, "trace_id": "t3", "agent": "Controllo finale", "motivo": "fine compito", "ok": True,
             "refused": False, "projects": [], "runs": []},
            {"ev": "energia", "ts": n - 39, "trace_id": "t3", "esito": "signal da Selezione", "turni": 4, "seconds": 400.0, "net_j": 800.0, "model_changes": 3},
            "riga che non e' JSON",
        ]
        (self.root / "sessions" / "events_x.jsonl").write_text(
            "\n".join(e if isinstance(e, str) else json.dumps(e) for e in ev) + "\n", encoding="utf-8")
        (self.root / "memory" / "progetti.jsonl").write_text(
            json.dumps({"project": "p", "trace_id": "t1", "verified": None, "ts": n - 60}) + "\n"
            + json.dumps({"project": "q", "trace_id": "t2", "verified": True, "controllo": "fine compito", "ts": n - 49}) + "\n",
            encoding="utf-8")
        (self.root / "memory" / "tappe.json").write_text(json.dumps({"p": {
            "fatte": {"T-2": {"ts": n - 500}}, "tentativi": {"T-2": 1}, "ultimo": {"T-1": "nota"},
            "riaperte": [{"id": "T-1", "ts": n - 30, "chiusura": {"ts": n - 9000}}, {"id": "T-0", "ts": n - 3600 * 50}]}}),
            encoding="utf-8")
        (self.ws / "p" / "a.py").write_text("def f(:\n", encoding="utf-8")
        (self.ws / "p" / "test_debug.py").write_text("print(1)\n", encoding="utf-8")
        (self.root / "piani" / "p" / "accettazione" / "test_acc_x.py").write_text("# del Moderatore\n", encoding="utf-8")
        (self.ws / "p" / "test_acc_x.py").write_text("# ritoccato\n", encoding="utf-8")
        self.end = time.time() + 1          # i file del workspace finto sono stati scritti dopo "n"
        self.d = raccogli.collect(self.root, n - 3600, self.end)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_window_keeps_only_recent_events(self):
        self.assertEqual([t["trace"] for t in self.d["attivita"]["compiti"]], ["t1", "t2", "t3"])
        self.assertEqual(self.d["attivita"]["compiti"][0]["progetto"], "p")

    def test_checks_without_done_and_reopened_stages(self):
        s = "\n".join(self.d["segnali"])
        self.assertIn("TEST SUPERATI SENZA [FATTO]: q", s)
        # tre compiti fermati: t1 senza alcun controllo, t2 giudicato dal controllo finale, t3 con un controllo
        # finale che non aveva niente da provare (nessun file scritto) e che quindi non conta come giudizio
        self.assertIn("Compiti fermati (limite di turni o Selezione): 3, di cui senza alcun controllo dei test: 2 "
                      "(1 perche' nel compito non e' stato scritto alcun file)", s)
        self.assertIn("TAPPE RIAPERTE dal Moderatore in p: T-1 ", s)             # T-0 e' fuori dalla finestra
        self.assertNotIn("T-0", s)
        gate = self.d["attivita"]["controlli_test"][0]
        self.assertEqual((gate["motivo"], gate["trace"], gate["ok"]), ("fine compito", "t2", True))
        self.assertEqual(self.d["attivita"]["compiti"][1]["controllo"], "fine compito")
        self.assertEqual([r["id"] for r in self.d["stato"]["tappe"]["p"]["riaperte"]], ["T-1", "T-0"])
        self.assertIn("motivo=fine compito", raccogli.render(self.d))

    def test_signals(self):
        s = "\n".join(self.d["segnali"])
        for atteso in ("NON VERIFICATO: p", "ARRESTO della Selezione", "GIRO A VUOTO: Coder ha ripetuto 3 volte",
                       "SCRITTURA FUORI DAL WORKSPACE", "SCRITTURA DA COMANDO di Revisore", "Pareri BLOCK dell'Amigdala: 1",
                       "TEST DI ACCETTAZIONE DIVERSO dalla copia del Moderatore: p/test_acc_x.py",
                       "ERRORE DI SINTASSI in p/a.py", "File di prova lasciati in p: test_debug.py"):
            self.assertIn(atteso, s)

    def test_write_inside_the_workspace_is_not_flagged(self):
        fuori = self.d["attivita"]["scritture_fuori_dal_workspace"]
        self.assertEqual(len(fuori), 1)
        self.assertTrue(fuori[0]["file"].endswith("server.py"))

    def test_counts(self):
        a = self.d["attivita"]
        self.assertEqual(a["strumenti_per_agente"]["Coder"]["run_command:fallito"], 3)
        self.assertEqual(a["approvazione_automatica"], {"rifiutato: non e' un solo comando python": 1})
        self.assertEqual(a["turni_per_agente"]["Coder (m1)"]["turni"], 1)
        self.assertEqual(self.d["stato"]["approvazione_automatica"], True)

    def test_render_and_json(self):
        text = raccogli.render(self.d)
        for titolo in ("== SEGNALI ==", "== COMPITI CHIUSI ==", "== WORKSPACE: FILE NUOVI O MODIFICATI ==", "== INTEGRITA' =="):
            self.assertIn(titolo, text)
        json.dumps(self.d, default=str)

    def test_collector_does_not_write_in_the_root(self):
        def foto():
            return sorted((str(p), p.stat().st_mtime_ns) for p in self.root.rglob("*") if "segnalibro" not in p.parts)
        prima = foto()
        raccogli.collect(self.root, self.now - 3600, self.end)
        self.assertEqual(prima, foto())

    def test_mark_sets_the_next_window_start(self):
        finta = self.root / "segnalibro"            # radice a parte: non sporca quella guardata dagli altri test
        (finta / "report").mkdir(parents=True, exist_ok=True)
        dati = finta / "x.json"
        dati.write_text(json.dumps({"a": 1234.5}), encoding="utf-8")
        with mock.patch.object(raccogli, "ROOT", finta), redirect_stdout(io.StringIO()):
            self.assertEqual(raccogli.main(["--segna", str(dati)]), 0)
            self.assertEqual(raccogli.main(["--segna", str(self.root / "swarm" / "config.json")]), 2)
        self.assertEqual(json.loads((finta / "report" / ".stato.json").read_text(encoding="utf-8"))["ultimo_ts"], 1234.5)


if __name__ == "__main__":
    unittest.main()
