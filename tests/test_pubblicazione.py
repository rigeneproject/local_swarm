"""Test del controllo di pubblicazione (pubblicazione/controllo.py, FA-13).

Il controllo ferma commit e invii quando trova credenziali, indirizzi di posta, cartelle dell'utente fuori dal
progetto o letture fuori dal progetto. Qui si prova che riconosca cio' che deve, che non fermi cio' che e' finto o
gia' pubblicato, e che i ganci di git (.githooks) lo chiamino davvero.

I dati di prova sono costruiti a pezzi: scritti per intero, fermerebbero il commit di questo stesso file.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

RADICE_VERA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE_VERA / "pubblicazione"))
import controllo  # noqa: E402
from controllo import Contesto, Eccezioni, Errore, Riscontro, cerca, maschera, nuovi, rapporto, trova  # noqa: E402

B = "\\"
UTENTE = "C:" + B + "Users" + B + "mario"                      # cartella di un utente finto
PROGETTO = UTENTE + B + "Desktop" + B + "progetto"
POSTA = "mario.rossi" + "@" + "gmail.com"
TOKEN = "ghp" + "_" + "A1b2C3d4" * 5
MINUSCOLO = "c:" + "/users" + "/mario"                         # la stessa cartella come la scrive il controllo
CTX = Contesto([PROGETTO], ["LEGGIMI.md", "swarm/server.py", "workspace/saldo/saldo.py"])


def regole(testo, file="nota.md", ctx=CTX):
    return [(regola, valore) for regola, valore, _ in cerca(testo, file, ctx)]


class TestCredenziali(unittest.TestCase):
    def test_forme_riconosciute(self):
        campioni = {
            "token GitHub": TOKEN,
            "token GitHub a grana fine": "github" + "_pat_" + "A1b2C3d4_" * 5,
            "chiave sk-": "sk" + "-ant-api03-" + "Zx9Qw8Er7Ty6" * 3,
            "chiave AWS": "AKIA" + "ABCDEFGHIJ234567",
            "chiave Google": "AIza" + "Sy" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q",
            "token Slack": "xoxb" + "-123456789012-abcdefABCDEF",
            "token Hugging Face": "hf" + "_" + "AbCdEfGhIjKlMnOpQrStUvWxYz012345",
            "token JWT": "eyJ" + "hbGciOiJIUzI1NiJ9" + "." + "eyJ" + "zdWIiOiIxMjM0NTY3ODkwIn0" + "." + "abcDEF123456_-",
            "chiave privata": "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
            "password in un indirizzo web": "postgres" + "://utente:segreta" + "@db.interno/prova",
        }
        for nome, campione in campioni.items():
            with self.subTest(nome):
                trovate = [v for r, v in regole(f"valore = {campione} fine") if r == "credenziale"]
                self.assertEqual(len(trovate), 1, trovate)
                # della chiave privata e dell'indirizzo web conta l'inizio: il resto non serve a riconoscerli
                self.assertTrue(campione.startswith(trovate[0]) and len(trovate[0]) > len(campione) * 0.6, trovate)

    def test_cio_che_non_e_una_chiave(self):
        innocui = ["ghp_finto", "sk-finta", "task-1234567890abcdefghijklmnop", "sk" + "-learn-estensioni-per-i-modelli",
                   "AKIA" + "CORTA", "http://127.0.0.1:8766/ws", "https://github.com/rigeneproject/local_swarm.git",
                   "-----BEGIN PUBLIC KEY-----", "-----BEGIN CERTIFICATE-----"]
        for testo in innocui:
            with self.subTest(testo):
                self.assertEqual([r for r in regole(testo) if r[0] == "credenziale"], [])


class TestPosta(unittest.TestCase):
    def test_indirizzo_vero(self):
        self.assertEqual(regole(f"Scrivi a {POSTA}, grazie"), [("posta", POSTA)])
        self.assertEqual(regole(f"Autore: Mario <{POSTA.upper()}>"), [("posta", POSTA)])

    def test_il_dominio_finisce_dove_finisce(self):
        self.assertEqual(regole(f"Scrivi a {POSTA}.Poi aspetta"), [("posta", POSTA)])

    def test_indirizzi_di_esempio_e_codice(self):
        innocui = ["mario.rossi" + "@" + "example.com", "p" + "@" + "gateway.example", "a" + "@" + "prova.test",
                   "1+nome" + "@" + "users.noreply.github.com", "y = pesi" + "@" + "x.square",
                   "h = h1" + "@" + "net.out", "logo" + "@" + "2x.png", "@dataclass", "pip install pacchetto@1.2.3"]
        for testo in innocui:
            with self.subTest(testo):
                self.assertEqual(regole(testo), [])


class TestPercorsi(unittest.TestCase):
    def test_fuori_dal_progetto(self):
        self.assertEqual(regole(f"type {UTENTE}{B}Documents{B}cartella{B}nota.txt"),
                         [("percorso", "documents/cartella/nota.txt")])

    def test_altro_account_e_forma_di_git_bash(self):
        self.assertEqual(regole("C:" + "/Users" + "/anna/Downloads/x.pdf"), [("percorso", "downloads/x.pdf")])
        self.assertEqual(regole("/c" + "/Users" + "/mario/Documents/x"), [("percorso", "documents/x")])

    def test_dentro_il_progetto_non_ferma(self):
        for testo in (f"{PROGETTO}{B}workspace{B}saldo{B}saldo.py", f"rootdir: {PROGETTO}",
                      PROGETTO.replace(B, "/") + "/swarm/server.py"):
            with self.subTest(testo):
                self.assertEqual(regole(testo), [])

    def test_solo_il_nome_o_un_pezzo_del_progetto(self):
        for testo in (UTENTE, UTENTE + B, f"rootdir: {UTENTE}{B}Desktop{B}", f"{UTENTE}{B}Desktop{B}prog"):
            with self.subTest(testo):
                self.assertEqual(regole(testo), [])

    def test_percorso_accorciato_da_powershell(self):
        self.assertEqual(regole(f"ObjectNotFound: ({UTENTE}{B}...saldo{B}saldo:String) [Set-Location]"), [])

    def test_nei_json_la_barra_e_doppia(self):
        dentro = json.dumps({"result": f"{PROGETTO}{B}workspace{B}saldo\nCOMPITO.md  (819 B)"})
        self.assertEqual(regole(dentro, "sessions/session_1.json"), [])
        fuori = json.dumps({"result": f"{UTENTE}{B}notes.txt\nfine"})
        self.assertEqual(regole(fuori, "sessions/session_1.json"), [("percorso", "notes.txt")])

    def test_numero_di_riga(self):
        testo = "uno\ndue\n" + f"{UTENTE}{B}Documents{B}x" + "\nquattro\n"
        self.assertEqual(cerca(testo, "nota.md", CTX), [("percorso", "documents/x", 3)])


class TestLetture(unittest.TestCase):
    REGISTRO = "sessions/events_20261221_100000.jsonl"

    @staticmethod
    def evento(strumento, **argomenti):
        return json.dumps({"ev": "tool", "ts": 1.0, "agent": "Coder", "tool": strumento,
                           "args": ", ".join(f"{k}={v!r}" for k, v in argomenti.items()), "result": "..."})

    def letture(self, riga, file=None):
        return [v for r, v in regole(riga, file or self.REGISTRO) if r == "lettura"]

    def test_dentro_la_cartella_condivisa(self):
        for argomenti in ({"path": "saldo/saldo.py"}, {"path": "."}, {"command": "python -m unittest", "cwd": "saldo"},
                          {"path": PROGETTO + B + "workspace" + B + "saldo"}, {"pattern": "import x", "path": "saldo"}):
            with self.subTest(argomenti):
                self.assertEqual(self.letture(self.evento("read_file", **argomenti)), [])

    def test_fuori_dal_progetto(self):
        self.assertEqual(self.letture(self.evento("read_file", path=UTENTE + B + "Documents" + B + "x.txt")),
                         [f"read_file {MINUSCOLO}/documents/x.txt"])
        self.assertEqual(self.letture(self.evento("list_dir", path="D:" + B + "dati")), ["list_dir d:/dati"])
        self.assertEqual(self.letture(self.evento("run_command", command="dir", cwd=UTENTE)),
                         [f"run_command {MINUSCOLO}"])

    def test_risalita_con_i_due_punti(self):
        su = ".." + B + ".." + B + ".." + B + "Documents" + B + "x.txt"
        self.assertEqual(self.letture(self.evento("read_file", path=su)), [f"read_file {MINUSCOLO}/documents/x.txt"])
        self.assertEqual(self.letture(self.evento("read_file", path="saldo/../saldo/saldo.py")), [])

    def test_nel_progetto_conta_se_il_file_e_pubblicato(self):
        self.assertEqual(self.letture(self.evento("read_file", path="../swarm/server.py")), [])
        self.assertEqual(self.letture(self.evento("list_dir", path="..")), [])
        self.assertEqual(self.letture(self.evento("read_file", path="../riservato/elenco.md")),
                         [f"read_file {MINUSCOLO}/desktop/progetto/riservato/elenco.md"])
        self.assertEqual(self.letture(self.evento("read_file", path="../.git/config")),
                         [f"read_file {MINUSCOLO}/desktop/progetto/.git/config"])

    def test_argomenti_scritti_come_dizionario(self):
        riga = json.dumps({"ev": "tool", "tool": "read_file", "args": {"path": "D:/altro/x"}})
        self.assertEqual(self.letture(riga), ["read_file d:/altro/x"])

    def test_solo_nei_registri_degli_eventi(self):
        self.assertEqual(self.letture(self.evento("list_dir", path="D:" + B + "dati"), "doc/esempio.md"), [])

    def test_un_percorso_citato_dentro_un_comando_non_e_una_lettura(self):
        riga = self.evento("run_command", command="python -c \"path='D:/x'; print(path)\"", cwd="saldo")
        self.assertEqual(self.letture(riga), [])


class TestAltreForme(unittest.TestCase):
    def test_account_dei_quaderni_colab(self):
        cella = json.dumps({"executionInfo": {"user": {"displayName": "Mario", "userId": "1" + "0" * 19}}})
        self.assertEqual(regole(cella, "quaderno.ipynb"), [("account", "1" + "0" * 19)])

    def test_gli_avvisi_non_fermano(self):
        trovate = regole("host = " + "192.168" + ".1.20\n" + "pass" + "word = 'segretissima'")
        self.assertEqual(trovate, [("rete", "192.168" + ".1.20"), ("assegnazione", "password")])
        self.assertTrue(all(r in controllo.AVVISA for r, _ in trovate))
        self.assertEqual(regole("Windows 10.0.26300.1234 e 10.300.1.1"), [])


class TestNuovi(unittest.TestCase):
    def test_conta_solo_cio_che_e_in_piu(self):
        a = Riscontro("posta", POSTA, "f.md", 3)
        b = Riscontro("posta", POSTA, "f.md", 9)
        altro = Riscontro("percorso", "documents/x", "f.md", 5)
        self.assertEqual(nuovi([a], [a]), [])
        self.assertEqual(nuovi([a, b], [a]), [b])
        self.assertEqual(nuovi([a, altro], [a]), [altro])
        self.assertEqual(nuovi([a], []), [a])
        self.assertEqual(nuovi([], [a]), [])


class TestEccezioni(unittest.TestCase):
    def crea(self, *voci, **altro):
        return Eccezioni.da_testo(json.dumps({"eccezioni": list(voci), **altro}))

    def test_regola_file_e_valore(self):
        e = self.crea({"regola": "percorso", "file": "bench/*", "valore": "^documents$",
                       "motivo": "comando inventato di una batteria di prova"})
        self.assertTrue(e.ammette(Riscontro("percorso", "documents", "bench/fv/dati.json", 1)))
        self.assertFalse(e.ammette(Riscontro("percorso", "documents/x", "bench/fv/dati.json", 1)))
        self.assertFalse(e.ammette(Riscontro("percorso", "documents", "sessions/s.json", 1)))
        self.assertFalse(e.ammette(Riscontro("posta", "documents", "bench/fv/dati.json", 1)))

    def test_vale_anche_dentro_un_archivio(self):
        e = self.crea({"regola": "credenziale", "file": "dati/prove.zip", "motivo": "chiave finta di un test"})
        self.assertTrue(e.ammette(Riscontro("credenziale", TOKEN, "dati/prove.zip!tests/t.py", 4)))

    def test_file_scritto_male(self):
        buono = {"regola": "posta", "file": "doc/*", "valore": "x", "motivo": "indirizzo di un ente pubblico"}
        guasti = [{**buono, "motivo": "ok"}, {**buono, "regola": "tutto"}, {**buono, "regola": "errore"},
                  {**buono, "valore": "("}, {**buono, "altro": 1}, {"regola": "posta", "motivo": "spegne la regola intera"}]
        for voce in guasti:
            with self.subTest(voce):
                with self.assertRaises(Errore):
                    self.crea(voce)
        for testo in ("{", "[]", json.dumps({"eccezioni": [], "sconosciuta": 1}), json.dumps({"autori": "tutti"})):
            with self.subTest(testo):
                with self.assertRaises(Errore):
                    Eccezioni.da_testo(testo)

    def test_senza_file_nessuna_eccezione(self):
        e = Eccezioni.da_testo(None)
        self.assertFalse(e.ammette(Riscontro("posta", POSTA, "f.md", 1)))
        self.assertTrue(e.autore_ammesso("1+Nome" + "@" + "users.noreply.github.com"))
        self.assertFalse(e.autore_ammesso(POSTA))

    def test_le_eccezioni_del_progetto_sono_valide(self):
        e = Eccezioni.da_testo((RADICE_VERA / "pubblicazione" / "eccezioni.json").read_text(encoding="utf-8"))
        self.assertTrue(e.ammette(Riscontro("percorso", "appdata/local/python/pythoncore-3.14-64/lib/x.py", "sessions/s.json", 1)))
        self.assertFalse(e.ammette(Riscontro("percorso", "documents", "sessions/session_20270101_000000.json", 1)))
        self.assertFalse(e.autore_ammesso(POSTA))


class TestRapporto(unittest.TestCase):
    CASI = [Riscontro("credenziale", TOKEN, "a.py", 2), Riscontro("posta", POSTA, "b.md", 7),
            Riscontro("percorso", "documents/cartella/nota.txt", "c.json", 1),
            Riscontro("lettura", f"read_file {MINUSCOLO}/documents/x.txt", "sessions/events_1.jsonl", 4),
            Riscontro("account", "1" + "0" * 19, "q.ipynb", 3), Riscontro("autore", POSTA, controllo.AUTORE, 0)]

    def test_la_maschera_non_ripete_il_valore(self):
        for r in self.CASI:
            with self.subTest(r.regola):
                self.assertNotIn(r.valore, maschera(r))
        self.assertNotIn("mario.rossi", maschera(self.CASI[1]))
        self.assertNotIn("cartella", maschera(self.CASI[2]))
        self.assertNotIn("mario", maschera(self.CASI[3]))

    def test_ferma_e_non_mostra_i_valori(self):
        testo, codice = rapporto([(r, Eccezioni()) for r in self.CASI], 5, "stage", False)
        self.assertEqual(codice, 1)
        self.assertIn("commit fermato", testo)
        for r in self.CASI:
            self.assertNotIn(r.valore, testo)
        self.assertIn("b.md:7", testo)

    def test_in_chiaro_li_mostra(self):
        testo, _ = rapporto([(self.CASI[1], Eccezioni())], 1, "stage", True)
        self.assertIn(POSTA, testo)

    def test_gli_avvisi_passano(self):
        avvisi = [(Riscontro("binario", "", "foto.png", 0), Eccezioni()), (Riscontro("rete", "192.168" + ".1.2", "x", 1), Eccezioni())]
        testo, codice = rapporto(avvisi, 2, "stage", False)
        self.assertEqual(codice, 0)
        self.assertIn("avviso", testo)
        self.assertIn("foto.png", testo)

    def test_eccezione_si_errore_no(self):
        e = Eccezioni.da_testo(json.dumps({"eccezioni": [
            {"regola": "posta", "file": "*", "valore": "gmail", "motivo": "indirizzo pubblico di prova"}]}))
        testo, codice = rapporto([(self.CASI[1], e)], 1, "stage", False)
        self.assertEqual(codice, 0)
        self.assertIn("1 coperto da eccezioni", testo)
        _, codice = rapporto([(Riscontro("errore", "file non controllato", "x", 0), e)], 1, "stage", False)
        self.assertEqual(codice, 1)

    def test_dice_quando_cambia_il_controllo(self):
        testo, _ = rapporto([], 2, "stage", False, ["pubblicazione/eccezioni.json", "doc/x.md"])
        self.assertIn("cambia il controllo", testo)
        self.assertNotIn("doc/x.md", testo)


class TestArchivi(unittest.TestCase):
    @staticmethod
    def archivio(**voci):
        dati = io.BytesIO()
        with zipfile.ZipFile(dati, "w") as z:
            for nome, contenuto in voci.items():
                z.writestr(nome.replace("__", "/"), contenuto)
        return dati.getvalue()

    def test_guarda_dentro_gli_zip(self):
        trovati = trova(self.archivio(tests__t_py=f"chiave = '{TOKEN}'\n", leggimi_md="niente"), "dati/prove.zip", CTX)
        self.assertEqual([(r.regola, r.valore, r.file, r.riga) for r in trovati],
                         [("credenziale", TOKEN, "dati/prove.zip!tests/t_py", 1)])

    def test_zip_dentro_zip(self):
        interno = self.archivio(a_txt=f"scrivi a {POSTA}")
        trovati = trova(self.archivio(dentro_zip=interno), "fuori.zip", CTX)
        self.assertEqual([(r.regola, r.file) for r in trovati], [("posta", "fuori.zip!dentro_zip!a_txt")])

    def test_i_binari_sono_solo_segnalati(self):
        for dati in (b"\x89PNG\r\n\x1a\n" + b"\0" * 20, b"%PDF-1.7\n%stream", b"MZ\0\0\3\0"):
            with self.subTest(dati[:5]):
                self.assertEqual([r.regola for r in trova(dati, "f.bin", CTX)], ["binario"])
        self.assertEqual([r.regola for r in trova(b"PK\x03\x04rotto", "x.zip", CTX)], ["binario"])


GIT = shutil.which("git") or next((p for p in (r"C:\Program Files\Git\cmd\git.exe",) if os.path.exists(p)), None)
NOREPLY = "1+prova" + "@" + "users.noreply.github.com"


@unittest.skipUnless(GIT, "git non trovato")
class TestConGit(unittest.TestCase):
    """Su un repository vero, creato in una cartella temporanea."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / "progetto"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        for chiave, valore in (("user.name", "Prova"), ("user.email", NOREPLY), ("core.autocrlf", "false"),
                               ("commit.gpgsign", "false"), ("core.hooksPath", "nessuno")):
            self.git("config", chiave, valore)
        self.scrivi("LEGGIMI.md", "# Progetto di prova\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "inizio")

    def git(self, *args, ok=True, **kw):
        p = subprocess.run([GIT, "-C", str(self.repo), *args], capture_output=True, text=True, encoding="utf-8", **kw)
        if ok and p.returncode:
            self.fail(f"git {' '.join(args)}: {p.stderr}")
        return p

    def scrivi(self, nome, testo):
        file = self.repo / nome
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(testo, encoding="utf-8", newline="\n")

    def controllo(self, *args, ingresso=None):
        uscita = io.StringIO()
        codice = controllo.main([*args, "--radice", str(self.repo)], ingresso=io.StringIO(ingresso or ""), uscita=uscita)
        return codice, uscita.getvalue()

    def test_stage_pulito(self):
        self.scrivi("doc/nota.md", "Niente di personale.\n")
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual((codice, "nessun riscontro" in testo), (0, True), testo)

    def test_stage_con_un_indirizzo(self):
        self.scrivi("doc/nota.md", f"riga\nScrivi a {POSTA}\n")
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 1, testo)
        self.assertIn("doc/nota.md:2", testo)
        self.assertNotIn(POSTA, testo)
        self.assertIn(POSTA, self.controllo("--stage", "--chiaro")[1])

    def test_cio_che_non_e_in_stage_non_conta(self):
        self.scrivi("doc/nota.md", f"Scrivi a {POSTA}\n")
        self.assertEqual(self.controllo("--stage")[0], 0)

    def test_un_valore_gia_pubblicato_non_ferma(self):
        self.scrivi("doc/nota.md", f"Scrivi a {POSTA}\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "con indirizzo")
        self.scrivi("doc/nota.md", f"Scrivi a {POSTA}\nUna riga in piu'.\n")
        self.git("add", "-A")
        self.assertEqual(self.controllo("--stage")[0], 0)
        self.scrivi("doc/nota.md", f"Scrivi a {POSTA}\nE anche a {POSTA}\n")
        self.git("add", "-A")
        self.assertEqual(self.controllo("--stage")[0], 1)
        self.scrivi("doc/altra.md", f"Scrivi a {POSTA}\n")
        self.git("reset", "-q", "--hard")
        self.scrivi("doc/altra.md", f"Scrivi a {POSTA}\n")
        self.git("add", "-A")
        self.assertEqual(self.controllo("--stage")[0], 1, "lo stesso valore in un altro file e' nuovo")

    def test_eccezione_dichiarata(self):
        self.scrivi("doc/nota.md", f"Scrivi a {POSTA}\n")
        self.scrivi("pubblicazione/eccezioni.json", json.dumps({"eccezioni": [
            {"regola": "posta", "file": "doc/*", "valore": "^mario", "motivo": "indirizzo pubblico di un ufficio"}]}))
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 0, testo)
        self.assertIn("cambia il controllo", testo)

    def test_eccezioni_scritte_male_fermano(self):
        self.scrivi("pubblicazione/eccezioni.json", "{non e' json")
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 2, testo)
        self.assertIn("mi fermo", testo)

    def test_autore_con_un_indirizzo_personale(self):
        self.git("config", "user.email", POSTA)
        self.scrivi("doc/nota.md", "Niente.\n")
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 1, testo)
        self.assertIn("autore", testo)
        self.assertNotIn(POSTA, testo)

    def test_lettura_fuori_dal_progetto_nel_registro(self):
        riga = TestLetture.evento("read_file", path="D:" + B + "altro" + B + "x.txt")
        dentro = TestLetture.evento("read_file", path="saldo/saldo.py")
        self.scrivi("sessions/events_20261221_100000.jsonl", dentro + "\n" + riga + "\n")
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 1, testo)
        self.assertIn("lettura", testo)
        self.assertIn("events_20261221_100000.jsonl:2", testo)

    def test_lettura_di_un_file_del_progetto_non_pubblicato(self):
        (self.repo / ".git" / "info" / "exclude").write_text("riservato/\n", encoding="utf-8")
        self.scrivi("riservato/elenco.md", "privato\n")
        self.scrivi("sessions/events_20261221_100000.jsonl",
                    TestLetture.evento("read_file", path="../riservato/elenco.md") + "\n"
                    + TestLetture.evento("read_file", path="../LEGGIMI.md") + "\n")
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 1, testo)
        self.assertIn("jsonl:1", testo)
        self.assertNotIn("jsonl:2", testo)

    def test_archivio_e_binario(self):
        (self.repo / "dati.zip").write_bytes(TestArchivi.archivio(a_txt=f"chiave {TOKEN}"))
        (self.repo / "foto.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 16)
        self.git("add", "-A")
        codice, testo = self.controllo("--stage")
        self.assertEqual(codice, 1, testo)
        self.assertIn("dati.zip!a_txt", testo)
        self.assertIn("avviso", testo)
        self.git("rm", "-q", "--cached", "dati.zip")
        self.assertEqual(self.controllo("--stage")[0], 0)

    def test_commit_e_invio(self):
        primo = self.git("rev-parse", "HEAD").stdout.strip()
        self.scrivi("doc/nota.md", f"chiave {TOKEN}\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "con una chiave")
        cattivo = self.git("rev-parse", "HEAD").stdout.strip()
        self.scrivi("doc/nota.md", "chiave tolta\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "chiave tolta")
        ultimo = self.git("rev-parse", "HEAD").stdout.strip()
        self.assertEqual(self.controllo("--commit", cattivo)[0], 1)
        self.assertEqual(self.controllo("--commit", ultimo)[0], 0)
        zeri = "0" * 40
        codice, testo = self.controllo("--push", ingresso=f"refs/heads/main {ultimo} refs/heads/main {primo}\n")
        self.assertEqual(codice, 1, "una chiave tolta da un commit successivo resta nella storia")
        self.assertIn(cattivo[:7], testo)
        self.assertNotIn(TOKEN, testo)
        self.assertEqual(self.controllo("--push", ingresso=f"refs/heads/main {ultimo} refs/heads/main {zeri}\n")[0], 1)
        self.assertEqual(self.controllo("--push", ingresso=f"refs/heads/main {ultimo} refs/heads/main {cattivo}\n")[0], 0)
        self.assertEqual(self.controllo("--push", ingresso=f"(delete) {zeri} refs/heads/vecchio {ultimo}\n")[0], 0)
        self.assertEqual(self.controllo("--push", ingresso="")[0], 0)

    def test_messaggio_e_autore_di_un_commit(self):
        self.scrivi("doc/nota.md", "Niente.\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", f"Nota\n\nChiedere a {POSTA}")
        codice, testo = self.controllo("--commit", "HEAD")
        self.assertEqual(codice, 1, testo)
        self.assertIn(controllo.MESSAGGIO, testo)
        self.scrivi("doc/nota.md", "Altro.\n")
        self.git("add", "-A")
        self.git("-c", "user.email=" + POSTA, "commit", "-q", "-m", "autore sbagliato")
        codice, testo = self.controllo("--commit", "HEAD")
        self.assertEqual(codice, 1, testo)
        self.assertIn(controllo.AUTORE, testo)

    def test_tutto_il_repository(self):
        self.scrivi("doc/nota.md", f"Scrivi a {POSTA}\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "con indirizzo")
        codice, testo = self.controllo("--tutto")
        self.assertEqual(codice, 1, testo)
        self.assertIn("doc/nota.md:1", testo)

    def test_fuori_da_un_repository_si_ferma(self):
        fuori = Path(self._tmp.name) / "vuota"
        fuori.mkdir()
        uscita = io.StringIO()
        self.assertEqual(controllo.main(["--stage", "--radice", str(fuori)], uscita=uscita), 2)
        self.assertIn("mi fermo", uscita.getvalue())


@unittest.skipUnless(GIT, "git non trovato")
class TestGanci(unittest.TestCase):
    """I ganci veri di .githooks, chiamati da git su un repository temporaneo."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / "progetto"
        shutil.copytree(RADICE_VERA / ".githooks", self.repo / ".githooks")
        (self.repo / "pubblicazione").mkdir()
        shutil.copy(RADICE_VERA / "pubblicazione" / "controllo.py", self.repo / "pubblicazione" / "controllo.py")
        # Nella copia non c'e' un ambiente virtuale: il gancio prende «python» dal PATH, cioe' questo interprete.
        self.ambiente = dict(os.environ, PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
        self.git("init", "-q", "-b", "main")
        for chiave, valore in (("user.name", "Prova"), ("user.email", NOREPLY), ("core.autocrlf", "false"),
                               ("commit.gpgsign", "false"), ("core.hooksPath", ".githooks")):
            self.git("config", chiave, valore)

    def git(self, *args, ok=True):
        p = subprocess.run([GIT, "-C", str(self.repo), *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=self.ambiente)
        if ok and p.returncode:
            self.fail(f"git {' '.join(args)}: {p.stdout}{p.stderr}")
        return p

    def commit(self, nome, testo, *opzioni):
        (self.repo / nome).write_text(testo, encoding="utf-8", newline="\n")
        self.git("add", "-A")
        return self.git("commit", "-m", f"aggiunge {nome}", *opzioni, ok=False)

    def test_il_commit_si_ferma_e_poi_riparte(self):
        self.assertEqual(self.commit("pulito.md", "Niente di personale.\n").returncode, 0)
        p = self.commit("nota.md", f"chiave {TOKEN}\n")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("CONTROLLO DI PUBBLICAZIONE", p.stderr)
        self.assertNotIn(TOKEN, p.stdout + p.stderr)
        self.assertEqual(self.git("rev-list", "--count", "HEAD").stdout.strip(), "1", "il commit non e' stato creato")
        p = self.commit("nota.md", "chiave tolta\n")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("nessun riscontro", p.stderr)

    def test_l_invio_ricontrolla_i_commit_fatti_saltando_il_controllo(self):
        remoto = Path(self._tmp.name) / "remoto.git"
        subprocess.run([GIT, "init", "-q", "--bare", "-b", "main", str(remoto)], check=True, capture_output=True)
        self.git("remote", "add", "origin", str(remoto))
        self.assertEqual(self.commit("pulito.md", "Niente di personale.\n").returncode, 0)
        self.assertEqual(self.git("push", "-q", "origin", "main", ok=False).returncode, 0)
        self.assertEqual(self.commit("nota.md", f"Scrivi a {POSTA}\n", "--no-verify").returncode, 0)
        self.assertEqual(self.commit("nota.md", "indirizzo tolto\n").returncode, 0)
        p = self.git("push", "origin", "main", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("invio fermato", p.stderr)
        fuori = subprocess.run([GIT, "-C", str(remoto), "rev-list", "--count", "main"], capture_output=True, text=True)
        self.assertEqual(fuori.stdout.strip(), "1", "al remoto non e' arrivato nulla")

    def test_senza_il_controllo_il_gancio_si_ferma(self):
        (self.repo / "pubblicazione" / "controllo.py").unlink()
        p = self.commit("pulito.md", "Niente.\n")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("mi fermo", p.stderr)

    def test_i_ganci_del_progetto_ci_sono(self):
        for nome in ("pre-commit", "pre-push", "esegui"):
            testo = (RADICE_VERA / ".githooks" / nome).read_bytes()
            self.assertTrue(testo.startswith(b"#!/bin/sh\n"), nome)
            self.assertNotIn(b"\r", testo, f"{nome}: gli a capo di Windows rompono lo script")


if __name__ == "__main__":
    unittest.main()
