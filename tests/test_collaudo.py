"""FA-16: Collaudatore, l'agente che scrive il criterio di accettazione di una tappa che non lo ha.

Nessun modello: le risposte del modello sono una lista di chiamate preparate. Le prove (riferimento, modulo vuoto,
varianti sbagliate) girano davvero, con l'interprete dei test.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_collaudo -v
"""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import brain as brain_mod, collaudo, contract, genome, stages  # noqa: E402

PS = collaudo.settings({"min_test": 5})
STAGE = {"id": "T-2", "titolo": "Media e mediana", "file": ["calcoli.py"], "accettazione": None, "pronta": False}

BRIEF = ("Scrivi calcoli.py usando solo la libreria standard. Funzioni da scrivere:\n"
         "1. media(valori) -> float: la media aritmetica di una lista non vuota di numeri. ValueError se la lista e' "
         "vuota o se valori non e' una lista.\n"
         "2. mediana(valori) -> float: il valore centrale della lista ordinata; con un numero pari di valori, la media "
         "dei due centrali. ValueError se la lista e' vuota o se valori non e' una lista. La lista ricevuta non viene "
         "modificata.\n"
         "3. sopra(valori, soglia) -> list: i valori strettamente maggiori della soglia, nell'ordine in cui compaiono.")
REF = '''def media(valori):
    if not isinstance(valori, list) or len(valori) == 0:
        raise ValueError("lista vuota")
    return sum(valori) / len(valori)


def mediana(valori):
    if not isinstance(valori, list) or len(valori) == 0:
        raise ValueError("lista vuota")
    s = sorted(valori)
    n = len(s)
    if n % 2 == 1:
        return float(s[n // 2])
    return (s[n // 2 - 1] + s[n // 2]) / 2


def sopra(valori, soglia):
    return [v for v in valori if v > soglia]
'''
TEST = '''import unittest
import calcoli


class T(unittest.TestCase):
    def test_media(self):
        self.assertEqual(calcoli.media([1, 2, 3, 6]), 3.0)

    def test_media_vuota(self):
        with self.assertRaises(ValueError):
            calcoli.media([])

    def test_media_non_lista(self):
        with self.assertRaises(ValueError):
            calcoli.media("abc")

    def test_mediana_dispari(self):
        self.assertEqual(calcoli.mediana([9, 1, 5]), 5.0)

    def test_mediana_pari(self):
        self.assertEqual(calcoli.mediana([4, 1, 3, 2]), 2.5)

    def test_mediana_vuota(self):
        with self.assertRaises(ValueError):
            calcoli.mediana([])

    def test_mediana_non_modifica(self):
        v = [3, 1, 2]
        calcoli.mediana(v)
        self.assertEqual(v, [3, 1, 2])

    def test_sopra(self):
        self.assertEqual(calcoli.sopra([1, 5, 3, 7], 3), [5, 7])


if __name__ == "__main__":
    unittest.main()
'''
# test deboli: passano con il riferimento ma non controllano i valori
WEAK = '''import unittest
import calcoli


class T(unittest.TestCase):
    def test_a(self):
        self.assertTrue(callable(calcoli.media))

    def test_b(self):
        self.assertTrue(callable(calcoli.mediana))

    def test_c(self):
        self.assertTrue(callable(calcoli.sopra))

    def test_d(self):
        self.assertIsNotNone(calcoli)

    def test_e(self):
        self.assertTrue(hasattr(calcoli, "media"))
'''


def draft(**kw):
    return dict({"consegna": BRIEF, "test": TEST, "riferimento": REF}, **kw)


def call(name, **args):
    return {"function": {"name": name, "arguments": args}}


class Script:
    """Modello finto: una risposta preparata per ogni chiamata; finite quelle, risponde senza strumenti."""

    def __init__(self, steps):
        self.steps, self.seen = list(steps), []

    async def __call__(self, msgs):
        self.seen.append(msgs)
        if not self.steps:
            return "non so che fare", [], False
        s = self.steps.pop(0)
        return ("", s, False) if isinstance(s, list) else s


class Forma(unittest.TestCase):
    def test_nomi_decisi_dal_codice(self):
        self.assertEqual(collaudo.names(STAGE), ("calcoli.py", "test_acc_calcoli.py"))
        with self.assertRaises(collaudo.CollaudoError):
            collaudo.names({"file": ["note.md"]})
        self.assertTrue(collaudo.can_write(STAGE))
        self.assertFalse(collaudo.can_write(dict(STAGE, accettazione="x.py")))
        self.assertFalse(collaudo.can_write(dict(STAGE, pronta=True)))
        self.assertFalse(collaudo.can_write(dict(STAGE, file=[])))
        self.assertFalse(collaudo.can_write(None))
        self.assertFalse(collaudo.can_write(dict(STAGE, file=["json.py"])))      # coprirebbe la libreria standard

    def test_consegna(self):
        self.assertEqual(collaudo.check_brief(BRIEF, "calcoli.py"), [])
        self.assertTrue(collaudo.check_brief("Scrivi calcoli.py", "calcoli.py"))
        self.assertTrue(collaudo.check_brief(BRIEF.replace("calcoli.py", "altro.py"), "calcoli.py"))
        self.assertTrue(collaudo.check_brief("In programma. " + BRIEF, "calcoli.py"))
        self.assertTrue(collaudo.check_brief(BRIEF + "x" * stages.MAX_BRIEF, "calcoli.py"))

    def test_test_buono(self):
        self.assertEqual(collaudo.check_test(TEST, "calcoli.py", [], 5), [])

    def test_test_rifiutati(self):
        bad = {
            "sintassi": "def (:\n",
            "import": TEST.replace("import unittest\n", "import unittest\nimport subprocess\n"),
            "rete": TEST.replace("import unittest\n", "import unittest\nfrom urllib import request\n"),
            "senza modulo": TEST.replace("import calcoli\n", "").replace("calcoli.", "len"),
            "salto": TEST.replace("    def test_media(self):", "    @unittest.skip('poi')\n    def test_media(self):"),
            "atteso": TEST.replace("    def test_media(self):", "    @unittest.expectedFailure\n    def test_media(self):"),
            "eval": TEST.replace("calcoli.media([1, 2, 3, 6])", "eval('3.0')"),
            "senza assert": TEST.replace("        self.assertEqual(calcoli.sopra([1, 5, 3, 7], 3), [5, 7])",
                                         "        calcoli.sopra([1, 5, 3, 7], 3)"),
            "ripetuto": TEST.replace("def test_media_vuota", "def test_media"),
            "vuoto": "",
        }
        for label, src in bad.items():
            self.assertTrue(collaudo.check_test(src, "calcoli.py", [], 5), label)
        self.assertTrue(collaudo.check_test(TEST, "calcoli.py", [], 20))             # troppo pochi test

    def test_moduli_del_progetto_ammessi(self):
        src = TEST.replace("import calcoli\n", "import calcoli\nimport genoma\n")
        self.assertTrue(collaudo.check_test(src, "calcoli.py", [], 5))
        self.assertEqual(collaudo.check_test(src, "calcoli.py", ["genoma.py"], 5), [])

    def test_riferimento(self):
        self.assertEqual(collaudo.check_reference(REF, "calcoli.py", []), [])
        self.assertTrue(collaudo.check_reference("import socket\n" + REF, "calcoli.py", []))
        self.assertTrue(collaudo.check_reference("import calcoli\n" + REF, "calcoli.py", ["calcoli.py"]))   # non importa se stesso
        self.assertTrue(collaudo.check_reference("X = 1\n", "calcoli.py", []))
        self.assertTrue(collaudo.check_reference(REF + "\nexec('1')\n", "calcoli.py", []))
        self.assertTrue(collaudo.check_reference("", "calcoli.py", []))

    def test_varianti_e_modulo_finto(self):
        ms = collaudo.mutants(REF, 30)
        self.assertGreaterEqual(len(ms), 8)
        self.assertEqual(len({code for _, code in ms}), len(ms))
        for what, code in ms:
            self.assertIn("riga", what)
            compile(code, "<v>", "exec")
        self.assertLessEqual(len(collaudo.mutants(REF, 5)), 5)
        self.assertEqual(collaudo.mutants("X = 'a'\n", 10), [])
        ns = {}
        exec(collaudo.stub(REF), ns)
        self.assertIsNone(ns["media"]([1]))
        self.assertIsNone(ns["sopra"]([1], 0))

    def test_impostazioni(self):
        ps = collaudo.settings({"max_passi": 9999, "min_test": True, "temperature": 0.5, "profile": 7})
        self.assertEqual((ps["max_passi"], ps["min_test"], ps["temperature"], ps["profile"]),
                         (collaudo.LIMITS["max_passi"][0], collaudo.LIMITS["min_test"][0], 0.5, "Coder"))


class Prova(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = Path(self.tmp.name) / "demo"
        self.proj.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def trial(self, d):
        return collaudo.trial(d, STAGE, self.proj, PS)

    def test_criterio_buono(self):
        r = self.trial(draft())
        self.assertTrue(r["ok"], r["problemi"])
        self.assertEqual((r["test"], r["superati"]), (8, 8))
        self.assertGreaterEqual(100 * r["scoperte"], PS["mutanti_min"] * r["varianti"])
        self.assertEqual(list(self.proj.iterdir()), [])            # la cartella del progetto non viene toccata

    def test_riferimento_sbagliato(self):
        r = self.trial(draft(riferimento=REF.replace("v > soglia", "v >= soglia")))
        self.assertFalse(r["ok"])
        self.assertIn("non supera i test", r["problemi"][0])
        self.assertIn("test_sopra", r["problemi"][0])

    def test_test_deboli(self):
        r = self.trial(draft(test=WEAK))
        self.assertFalse(r["ok"])
        self.assertTrue(any("non controllano il comportamento" in p for p in r["problemi"]), r["problemi"])

    def test_varianti_non_scoperte(self):
        # controlla solo mediana: gli errori in media e sopra passano
        only = TEST
        for name in ("test_media", "test_media_vuota", "test_media_non_lista", "test_sopra"):
            only = only.replace(f"def {name}(self):", f"def {name}(self):\n        self.assertTrue(True)\n        return")
        r = collaudo.trial(draft(test=only), STAGE, self.proj, dict(PS, mutanti_min=100))
        self.assertFalse(r["ok"])
        self.assertIn("NON scoperte", r["problemi"][0])
        self.assertLess(r["scoperte"], r["varianti"])

    def test_forma_prima_delle_prove(self):
        r = self.trial(draft(consegna="corta"))
        self.assertFalse(r["ok"])
        self.assertEqual(r["test"], 0)                            # nessuna esecuzione

    def test_usa_i_moduli_delle_tappe_chiuse(self):
        (self.proj / "base.py").write_text("DUE = 2\n", encoding="utf-8")
        ref = "import base\n" + REF.replace("/ 2\n", "/ base.DUE\n")
        r = self.trial(draft(riferimento=ref))
        self.assertTrue(r["ok"], r["problemi"])


class Strumenti(unittest.TestCase):
    def test_bozza_correggi_rileggi(self):
        d = {}
        self.assertIn("non e' ancora scritta", collaudo.apply(d, "rileggi", {"parte": "test"}))
        self.assertTrue(collaudo.apply(d, "bozza", {"parte": "test", "testo": "a = 1\nb = 2"}).startswith("OK"))
        self.assertEqual(d["test"], "a = 1\nb = 2\n")
        self.assertIn("   2| b = 2", collaudo.apply(d, "rileggi", {"parte": "test"}))
        self.assertTrue(collaudo.apply(d, "correggi", {"parte": "test", "vecchio": "b = 2", "nuovo": "b = 3"}).startswith("OK"))
        self.assertEqual(d["test"], "a = 1\nb = 3\n")
        for args in ({"parte": "piano", "testo": "x"}, {"parte": "test", "testo": ""}, {"parte": "test"},
                     {"parte": "test", "testo": "x" * (collaudo.MAX_CODE + 1)}):
            self.assertTrue(collaudo.apply(d, "bozza", args).startswith("ERRORE"), args)
        for args in ({"parte": "test", "vecchio": "zzz", "nuovo": "y"}, {"parte": "test", "vecchio": " = ", "nuovo": "y"},
                     {"parte": "test", "vecchio": "", "nuovo": "y"}):
            self.assertTrue(collaudo.apply(d, "correggi", args).startswith("ERRORE"), args)
        self.assertEqual(d["test"], "a = 1\nb = 3\n")


class Ciclo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.proj = Path(self.tmp.name) / "demo"
        self.proj.mkdir()
        self.tools = []

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, steps, ps=PS, over=None):
        async def prove(d):
            return collaudo.trial(d, STAGE, self.proj, ps)

        async def on_tool(name, args, result):
            self.tools.append((name, result))

        self.chat = Script(steps)
        return asyncio.run(collaudo.run(self.chat, prove, "SISTEMA", ps, on_tool=on_tool, over_budget=over))

    def write_all(self, **kw):
        d = draft(**kw)
        return [[call("bozza", parte=p, testo=d[p])] for p in collaudo.PARTS]

    def test_accettato(self):
        out = self.run_it(self.write_all() + [[call("prova")]])
        self.assertTrue(out["ok"], out["perche"])
        self.assertEqual((out["passi"], out["prove"]), (4, 1))
        self.assertEqual(out["draft"]["consegna"], BRIEF)
        self.assertTrue(self.tools[-1][1].startswith("CRITERIO ACCETTATO"))

    def test_corregge_dopo_una_prova_fallita(self):
        steps = (self.write_all(riferimento=REF.replace("v > soglia", "v >= soglia")) + [[call("prova")]]
                 + [[call("correggi", parte="riferimento", vecchio="v >= soglia", nuovo="v > soglia")], [call("prova")]])
        out = self.run_it(steps)
        self.assertTrue(out["ok"], out["perche"])
        self.assertEqual(out["prove"], 2)
        self.assertTrue(any(r.startswith("PROVA NON SUPERATA") for _, r in self.tools))

    def test_prova_senza_parti(self):
        out = self.run_it([[call("prova")]] + [[call("rileggi", parte="test")]] * 3, ps=dict(PS, max_passi=4))
        self.assertFalse(out["ok"])
        self.assertEqual(out["prove"], 0)
        self.assertIn("prima scrivi", self.tools[0][1])
        self.assertIn("limite di 4 passi", out["perche"])

    def test_modello_muto(self):
        out = self.run_it([])
        self.assertFalse(out["ok"])
        self.assertEqual(out["passi"], 4)
        self.assertIn("non usa gli strumenti", out["perche"])

    def test_risposta_troncata_e_argomenti_a_stringa(self):
        d = draft()
        steps = [("", [call("bozza", parte="test", testo="x")], True)]      # troncata: la chiamata non conta
        steps += [[{"function": {"name": "bozza", "arguments": json.dumps({"parte": p, "testo": d[p]})}}]
                  for p in collaudo.PARTS]
        steps += [[call("prova")]]
        out = self.run_it(steps)
        self.assertTrue(out["ok"], out["perche"])
        self.assertIn("troncata", self.chat.seen[1][-1]["content"])

    def test_strumento_sconosciuto_e_bilancio(self):
        out = self.run_it([[call("write_file", path="x", content="y")]], over=lambda: None, ps=dict(PS, max_passi=4))
        self.assertIn("non disponibile", self.tools[0][1])
        out = self.run_it(self.write_all(), over=lambda: "budget di tempo superato (1 s)")
        self.assertFalse(out["ok"])
        self.assertEqual((out["passi"], out["perche"]), (0, "budget di tempo superato (1 s)"))

    def test_i_testi_vecchi_escono_dal_contesto(self):
        long_ref = REF + "\n" + "\n".join(f"# riga {i}" for i in range(200))
        steps = [[call("bozza", parte="riferimento", testo=long_ref)]] + [[call("rileggi", parte="test")]] * 8
        self.run_it(steps, ps=dict(PS, max_passi=9))
        first = next(m for m in self.chat.seen[-1] if m.get("tool_calls"))
        self.assertIn("omesso", first["tool_calls"][0]["function"]["arguments"]["testo"])

    def test_la_conversazione_cresce_solo_in_coda(self):
        # modelli in cloud: ogni richiesta comincia con la richiesta precedente, intatta
        import copy
        long_ref = REF + "\n" + "\n".join(f"# riga {i}" for i in range(200))
        steps = [[call("bozza", parte="riferimento", testo=long_ref)]] + [[call("rileggi", parte="riferimento")]] * 8

        async def prove(d):
            return collaudo.trial(d, STAGE, self.proj, PS)

        seen = []

        async def chat(msgs):
            seen.append(copy.deepcopy(msgs))
            return ("", steps.pop(0), False) if steps else ("fermo", [], False)

        asyncio.run(collaudo.run(chat, prove, "SISTEMA", dict(PS, max_passi=12), shrink=False))
        self.assertGreater(len(seen), 9)
        for before, after in zip(seen, seen[1:]):
            self.assertEqual(after[:len(before)], before)
        self.assertIn("stato delle parti", seen[2][-1]["content"])


def make_plan(plans: Path):
    folder = plans / "demo"
    (folder / stages.ACC_DIR).mkdir(parents=True)
    (folder / stages.ACC_DIR / "test_acc_base.py").write_text(
        "import unittest\nimport base\n\n\nclass T(unittest.TestCase):\n    def test_due(self):\n"
        "        self.assertEqual(base.DUE, 2)\n", encoding="utf-8")
    raw = {"progetto": "demo", "max_tentativi": 2, "tappe_per_avvio": 2, "turni": 6, "timeout_s": 60, "tappe": [
        {"id": "T-1", "titolo": "Base", "parametri": [], "file": ["base.py"], "accettazione": "test_acc_base.py",
         "consegna": "Scrivi base.py con la costante DUE = 2."},
        {"id": "T-2", "titolo": "Media e mediana", "parametri": [], "file": ["calcoli.py"], "accettazione": None,
         "consegna": "In programma. Media e mediana."},
        {"id": "T-3", "titolo": "Altro", "parametri": [], "file": ["altro.py"], "accettazione": None,
         "consegna": "In programma."}]}
    (folder / stages.PLAN).write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    return folder


class Promozione(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plans = Path(self.tmp.name) / "piani"
        self.folder = make_plan(self.plans)
        self.ws = Path(self.tmp.name) / "ws"
        (self.ws / "demo").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_la_tappa_diventa_pronta(self):
        plan = stages.load_plan(self.plans, "demo")
        self.assertEqual([t["pronta"] for t in plan["tappe"]], [True, False, False])
        self.assertEqual([t["origine"] for t in plan["tappe"]], ["Moderatore", None, None])
        t = collaudo.promote(self.plans, "demo", "T-2", draft(), {"modello": "finto", "test": 8})
        self.assertEqual((t["accettazione"], t["criterio"]["autore"], t["criterio"]["modello"]),
                         ("test_acc_calcoli.py", "Collaudatore", "finto"))
        plan = stages.load_plan(self.plans, "demo")
        self.assertEqual([t["pronta"] for t in plan["tappe"]], [True, True, False])
        self.assertEqual(plan["tappe"][1]["origine"], "Collaudatore")
        self.assertEqual(plan["tappe"][1]["consegna"], BRIEF)
        self.assertEqual((self.folder / stages.ACC_DIR / "test_acc_calcoli.py").read_text(encoding="utf-8"), TEST)
        self.assertEqual((self.folder / "riferimento" / "calcoli.py").read_text(encoding="utf-8"), REF)
        self.assertEqual(list((self.ws / "demo").iterdir()), [])     # il riferimento non entra nel workspace
        # la tappa preparata si chiude con il riferimento e non con un modulo sbagliato
        stage = plan["tappe"][1]
        (self.ws / "demo" / "calcoli.py").write_text(REF, encoding="utf-8")
        self.assertTrue(stages.acceptance(plan, stage, self.ws)["ok"])
        (self.ws / "demo" / "calcoli.py").write_text(REF.replace("v > soglia", "v < soglia"), encoding="utf-8")
        self.assertFalse(stages.acceptance(plan, stage, self.ws)["ok"])

    def test_non_tocca_una_tappa_che_ha_gia_un_criterio(self):
        before = (self.folder / stages.PLAN).read_text(encoding="utf-8")
        with self.assertRaises(collaudo.CollaudoError):
            collaudo.promote(self.plans, "demo", "T-1", draft(), {})
        with self.assertRaises(collaudo.CollaudoError):
            collaudo.promote(self.plans, "demo", "T-9", draft(), {})
        self.assertEqual((self.folder / stages.PLAN).read_text(encoding="utf-8"), before)
        self.assertFalse((self.folder / "riferimento").exists())

    def test_non_sovrascrive_un_test_esistente(self):
        (self.folder / stages.ACC_DIR / "test_acc_calcoli.py").write_text("# del Moderatore\n", encoding="utf-8")
        with self.assertRaises(collaudo.CollaudoError):
            collaudo.promote(self.plans, "demo", "T-2", draft(), {})
        self.assertEqual((self.folder / stages.ACC_DIR / "test_acc_calcoli.py").read_text(encoding="utf-8"),
                         "# del Moderatore\n")

    def test_piano_non_valido_non_lascia_file(self):
        with self.assertRaises(stages.PlanError):
            collaudo.promote(self.plans, "demo", "T-2", draft(consegna=""), {})
        self.assertFalse((self.folder / stages.ACC_DIR / "test_acc_calcoli.py").exists())
        self.assertFalse((self.folder / "riferimento" / "calcoli.py").exists())
        self.assertFalse(stages.load_plan(self.plans, "demo")["tappe"][1]["pronta"])

    def test_quadro(self):
        raw = json.loads((self.folder / stages.PLAN).read_text(encoding="utf-8"))
        (self.ws / "demo" / "base.py").write_text("DUE = 2\n_X = 1\n\n\ndef doppio(n):\n    return n * DUE\n",
                                                  encoding="utf-8")
        facts = collaudo.context(raw, "T-2", self.ws / "demo", self.folder / stages.ACC_DIR, "Progetto di prova.")
        for piece in ("TAPPA DA PREPARARE: T-2 - Media e mediana", "calcoli.py", "base.py: DUE, doppio(n)", "T-3 Altro",
                      "Progetto di prova."):
            self.assertIn(piece, facts)
        self.assertNotIn("_X", facts)
        system = collaudo.system_prompt(facts, "calcoli.py", "test_acc_calcoli.py", PS)
        self.assertIn("import calcoli", system)
        self.assertIn(facts, system)


class Registro(unittest.TestCase):
    def test_tentativi(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m" / "collaudo.json"
            st = collaudo.Store(path)
            self.assertEqual(st.attempts("demo", "T-2"), 0)
            st.record("demo", "T-2", False, "limite di passi", {"passi": 24})
            st.record("demo", "T-2", False, "varianti non scoperte")
            st2 = collaudo.Store(path)
            self.assertEqual((st2.attempts("demo", "T-2"), st2.last("demo", "T-2")), (2, "varianti non scoperte"))
            self.assertEqual(st2.attempts("demo", "T-3"), 0)
            self.assertTrue(st2.reset("demo", "T-2"))
            self.assertFalse(st2.reset("demo", "T-2"))
            self.assertEqual(collaudo.Store(path).attempts("demo", "T-2"), 0)
            path.write_text("{rotto", encoding="utf-8")
            self.assertEqual(collaudo.Store(path).attempts("demo", "T-2"), 0)


class Configurazione(unittest.TestCase):
    """L'area vera in brain.json: valida per contratti, genoma e cervello."""

    @classmethod
    def setUpClass(cls):
        cls.brain = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
        cls.cfg = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
        cls.area = next(a for a in cls.brain["areas"] if a["kind"] == "acceptance")

    def test_area(self):
        self.assertEqual(self.area["name"], collaudo.AREA)
        self.assertEqual(set(self.area["contract"]["operazioni"]), set(collaudo.TOOLS))
        self.assertEqual(self.area["contract"]["tipo"], "collaudo")
        self.assertEqual(contract.check(self.brain), [])
        self.assertEqual(genome.validate(self.cfg, self.brain), [])
        brain_mod.check_config(self.brain, self.cfg["agents"])
        self.assertIn(self.area["params"]["profile"], [a["name"] for a in self.cfg["agents"]])
        ps = collaudo.settings(self.area["params"])
        self.assertEqual({k: ps[k] for k in collaudo.LIMITS}, {k: self.area["params"][k] for k in collaudo.LIMITS})

    def test_niente_strumenti_di_scrittura_o_comandi(self):
        self.assertFalse(set(self.area["contract"]["operazioni"]) & set(contract.STRUMENTI))
        self.assertEqual([s["function"]["name"] for s in collaudo.SPECS], list(collaudo.TOOLS))

    def test_una_sola_area_di_collaudo(self):
        twice = json.loads(json.dumps(self.brain))
        twice["areas"].append(dict(self.area, name="Collaudatore 2"))
        with self.assertRaises(Exception):
            brain_mod.check_config(twice, self.cfg["agents"])


if __name__ == "__main__":
    unittest.main()
