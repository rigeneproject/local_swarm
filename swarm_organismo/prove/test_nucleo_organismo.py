import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import compiti, metabolismo, sonno  # noqa: E402
from nucleo.epigenoma import INIZIALE, Epigenoma, somiglianza  # noqa: E402
from nucleo.organismo import Organismo  # noqa: E402

GIUSTO = "```python\ndef f(n):\n    q, r = divmod(n, 5)\n    return (q + (1 if 2 * r >= 5 else 0)) * 5\n```"


class Finto:
    """Un modello finto: restituisce le risposte in ordine e conta le accensioni."""
    paralleli, proc = 1, None

    def __init__(self, risposte):
        self.risposte, self.acceso, self.domande = list(risposte), 0, []

    def accendi(self):
        self.acceso += 1
        return 0.0

    def spegni(self):
        pass

    def chiedi(self, messaggi, **k):
        self.domande.append(messaggi)
        return {"testo": self.risposte.pop(0), "token_in": 1, "token_out": 10, "fine": "stop"}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        p = mock.patch.object(metabolismo, "aspetta_via_libera", return_value=None)
        p.start()
        self.addCleanup(p.stop)
        self.c = compiti.crea("multiplo", 0)

    def org(self, rapido=(), lento=()):
        return Organismo(Path(self.d.name), {"rapido": Finto(rapido), "esperto": Finto(lento)}, silenzioso=True)


class Ciclo(Base):
    def test_sale_di_livello_solo_se_serve(self):
        o = self.org([GIUSTO])
        r = o.lotto([self.c])
        self.assertEqual((r["risolti"], o.motori["esperto"].acceso), (1, 0))
        o = self.org(["```python\ndef f(n):\n    return 0\n```"], [GIUSTO])
        r = o.lotto([self.c])
        self.assertEqual((r["risolti"], r["per_livello"]["esperto"]), (1, 1))

    def test_correzione_vede_solo_i_casi_visibili(self):
        o = self.org(["```python\ndef f(n):\n    return 0\n```", GIUSTO])
        fen = copy.deepcopy(INIZIALE)
        fen["tentativi"]["rapido"] = 2
        o.lotto([self.c], fen)
        testo = o.motori["rapido"].domande[1][-1]["content"]
        self.assertIn("doveva dare", testo)
        vis = {f"f({a[0]!r})" for a, _ in self.c.visibili}
        self.assertTrue(all(r.split(" ha dato")[0] in vis for r in testo.splitlines() if " ha dato" in r))

    def test_impara_poi_riflesso_senza_modelli(self):
        o = self.org([GIUSTO])
        o.lotto([self.c], impara=True)
        o2 = self.org()
        r = o2.lotto([self.c])
        self.assertEqual((r["risolti"], r["per_livello"]["riflesso"], o2.motori["rapido"].acceso), (1, 1, 0))

    def test_gli_errori_passati_restano(self):
        male = "```python\ndef f(n):\n    return 0\n```"
        self.org([male], [male]).lotto([self.c], impara=True)
        o = self.org([GIUSTO])
        o.lotto([self.c], impara=True)
        self.assertEqual([t["nascosti_ok"] for t in o.epi.episodi[0]["tentativi"]], [False, False, True])
        self.assertEqual(len(sonno.dati_lora(o.epi.episodi)[1]), 1)

    def test_abilita_alterata_non_si_usa(self):
        o = self.org([GIUSTO])
        o.lotto([self.c], impara=True)
        f = next(o.epi.abilita_dir.glob("*.json"))
        d = json.loads(f.read_text("utf-8"))
        f.write_text(json.dumps(d | {"codice": "def f(n):\n    return 1"}), "utf-8")
        self.assertIsNone(o.epi.abilita(self.c.impronta))

    def test_sentinelle_mai_in_memoria(self):
        s = compiti.crea("multiplo", 4)
        with self.assertRaises(ValueError):
            Epigenoma(Path(self.d.name)).ricorda(s, {"risolto": True, "livello": "rapido", "codice": "x", "passi": []})
        o = self.org([GIUSTO], [GIUSTO])
        o.lotto([s])
        self.assertEqual(o.epi.episodi, [])
        with self.assertRaises(ValueError):
            Epigenoma(Path(self.d.name)).ricorda(compiti.insieme("esperienza", 2)[-1], {"risolto": True})


class Energia(unittest.TestCase):
    def test_netta_toglie_il_fondo_e_non_va_sotto_zero(self):
        for consumo, atteso in ((1000, 1000), (0, 0)):
            with mock.patch.object(metabolismo, "energia_j", side_effect=[0, consumo]), metabolismo.Misura(8.0) as m:
                pass
            self.assertAlmostEqual(m.dati["energia_netta_j"], atteso, delta=5)
            self.assertEqual(m.dati["energia_lorda_j"], consumo)


class Sonno(Base):
    def test_soglie(self):
        s = {"guadagno_min": 0.06, "p_max": 0.10, "guadagno_min_energia": 0.10}

        def m(quanti, e, volte=3, su=32):
            return {"esiti": [{"id": f"c{i}" + (f"#{k + 1}" if k else ""), "risolto": i < quanti} for k in range(volte) for i in range(su)],
                    "misure": {"energia_netta_j": e}}
        self.assertFalse(sonno.accetta(m(20, 100), m(19, 10), s)[0], "una perdita non si compra con l'energia")
        self.assertTrue(sonno.accetta(m(20, 100), m(25, 300), s)[0])
        self.assertFalse(sonno.accetta(m(20, 100), m(22, 95), s)[0], "due compiti in piu' possono essere un caso")
        self.assertTrue(sonno.accetta(m(20, 100), m(20, 89), s)[0])
        with self.assertRaises(ValueError):
            sonno.confronto(m(20, 100), m(20, 100, su=31))

    def test_mutazioni_una_alla_volta_e_ripristino(self):
        for nome, f in sonno.mutazioni(INIZIALE, []):
            self.assertEqual(sum(f[k] != INIZIALE[k] for k in INIZIALE), 1, nome)
        ep = [{"famiglia": "x", "tentativi": [{"livello": "rapido", "nascosti_ok": False}]}] * 3
        self.assertIn({"x": ["rapido"]}, [f["silenziati"] for _, f in sonno.mutazioni(INIZIALE, ep)])
        e = Epigenoma(Path(self.d.name))
        e.promuovi(INIZIALE | {"esempi": 1}, "prova", {})
        e.ripristina(0)
        self.assertEqual((e.stato["generazione"], e.fenotipo), (2, INIZIALE))
        self.assertEqual(Epigenoma(Path(self.d.name)).fenotipo, INIZIALE)

    def test_dati_lora(self):
        o = self.org(["```python\ndef f(n):\n    return 0\n```"], [GIUSTO])
        o.lotto([self.c], impara=True)
        sft, cop = sonno.dati_lora(o.epi.episodi)
        self.assertEqual((len(sft), len(cop), sft[0]["origine"]), (1, 1, "esperto"))
        self.assertIn("return 0", cop[0]["rejected"])

    def test_somiglianza(self):
        a, b, c = (compiti.crea(*x).testo for x in (("corse", 0), ("corse", 1), ("automa", 0)))
        self.assertGreater(somiglianza(a, b), 0.8)
        self.assertGreater(somiglianza(a, b), somiglianza(a, c))


if __name__ == "__main__":
    unittest.main()
