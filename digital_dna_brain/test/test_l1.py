import copy
import json
import pathlib
import random
import sys
import unittest

QUI = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(QUI))
import dna  # noqa: E402
import esperimento  # noqa: E402
import organismo  # noqa: E402
from cervello import Cervello  # noqa: E402

G = dna.carica(QUI / "genomi" / "l1.json")


def cervello(spenti=()):
    n = dna.Nucleo(G, spenti)
    n.sviluppa(G["sviluppo"]["durata"])
    return Cervello(n.espr, G["sviluppo"], random.Random(1)), n


class Genoma(unittest.TestCase):
    def guasto(self, f):
        g = copy.deepcopy(G)
        f(g)
        return dna.controlla(g)

    def test_valido(self):
        self.assertEqual(dna.controlla(G), [])

    def test_errori_rilevati(self):
        casi = [lambda g: g["geni"].pop("CROCE"),
                lambda g: g["geni"]["SINA"].update(base=float("nan")),
                lambda g: g["geni"]["SINA"].update(base=True),
                lambda g: g["geni"]["SINA"]["regola"].update(IGNOTO=1.0),
                lambda g: g["geni"]["SINA"]["segnali"].update(luce=1.0),
                lambda g: g["geni"]["SENS"]["segnali"].update(fame=1.0),
                lambda g: g["geni"]["FAME"]["epi"].update(minimo=2),
                lambda g: g["geni"]["FAME"].update(colore="rosso"),
                lambda g: g["sviluppo"].update(motori_max=0)]
        for i, f in enumerate(casi):
            with self.subTest(i):
                self.assertTrue(self.guasto(f))

    def test_impronta_cambia_con_un_peso(self):
        g = copy.deepcopy(G)
        g["geni"]["SINA"]["base"] += 0.01
        self.assertNotEqual(dna.impronta(g), dna.impronta(G))


class Epigenoma(unittest.TestCase):
    def test_la_fame_apre_il_gene_e_la_marca_resta(self):
        n = dna.Nucleo(G)
        n.sviluppa(20)
        inizio = n.acc["FAME"]
        for _ in range(600):
            n.passo(0.1, {"fame": 1.0, "attivita": 0.0, "pasto": 0.0})
        aperta = n.acc["FAME"]
        for _ in range(100):
            n.passo(0.1, {"fame": 0.0, "attivita": 0.0, "pasto": 0.0})
        self.assertGreater(aperta, inizio + 0.2)
        self.assertGreater(n.acc["FAME"], inizio + 0.15)

    def test_epigenoma_fermo(self):
        n = dna.Nucleo(G, epi_fermo=True)
        for _ in range(100):
            n.passo(0.1, {"fame": 1.0, "attivita": 1.0, "pasto": 1.0})
        self.assertEqual(n.acc["FAME"], 0.5)

    def test_il_genoma_non_cambia_vivendo(self):
        prima = dna.impronta(G)
        organismo.vivi(G, 3, durata=10)
        self.assertEqual(dna.impronta(G), prima)


class Sviluppo(unittest.TestCase):
    def test_otto_neuroni_fibre_crociate(self):
        c, _ = cervello()
        self.assertEqual((c.n, len(c.sinapsi)), (8, 16))
        peso = {True: 0.0, False: 0.0}
        for pre, post, w, _h in c.sinapsi:
            peso[c.neuroni[pre][1] != c.neuroni[post][1]] += w
        self.assertGreater(peso[True], 10 * peso[False])

    def test_mutanti(self):
        self.assertEqual(cervello(["SENS"])[0].n, 4)
        self.assertEqual(cervello(["ARC"])[0].n, 0)
        c, _ = cervello(["CROCE"])
        self.assertTrue(all(w == 0 for pre, post, w, _h in c.sinapsi if c.neuroni[pre][1] != c.neuroni[post][1]))

    def test_gene_sconosciuto_rifiutato(self):
        with self.assertRaises(dna.GenomaNonValido):
            dna.Nucleo(G, ["PIPPO"])


class Comportamento(unittest.TestCase):
    def test_odore_a_sinistra_fa_girare_a_sinistra(self):
        c, n = cervello()
        s = d = 0.0
        for _ in range(4000):
            m = c.passo(0.005, (0.9, 0.3), n.espr)
            s, d = s + m[0], d + m[1]
        self.assertGreater(d, s * 1.2)     # motore destro piu' forte: si gira a sinistra

    def test_apprendere_richiede_il_gene(self):
        for spenti, cambia in (((), True), (("PLAST",), False)):
            c, n = cervello(spenti)
            for _ in range(400):
                c.passo(0.005, (0.9, 0.9), n.espr)
            c.apprendi(n.espr)
            self.assertEqual(any(s[3] != 0 for s in c.sinapsi), cambia)


class Vita(unittest.TestCase):
    def test_ripetibile(self):
        self.assertEqual(organismo.vivi(G, 5, durata=20), organismo.vivi(G, 5, durata=20))
        self.assertNotEqual(organismo.vivi(G, 5, durata=20), organismo.vivi(G, 6, durata=20))

    def test_la_traccia_non_cambia_la_vita(self):
        a = organismo.vivi(G, 5, durata=20, traccia=True)
        t = a.pop("traccia")
        self.assertEqual(a, organismo.vivi(G, 5, durata=20))
        self.assertEqual(len(t["quadri"]), 200)

    def test_senza_cibo_si_muore(self):
        r = organismo.vivi(G, 1, cibi=0)
        self.assertEqual((r["pasti"], r["energia"]), (0, 0.0))
        self.assertLess(r["vita"], 80)

    def test_geni_fissi_restano_fissi(self):
        r = organismo.vivi(G, 5, durata=20, espr_fissa={"FAME": 0.3})
        self.assertEqual(r["espr_media"]["FAME"], 0.3)
        with self.assertRaises(ValueError):
            organismo.vivi(G, 5, durata=1, espr_fissa={"SENS": 0.3})

    def test_incoerenza_fermata(self):
        n = dna.Nucleo(G)
        n.espr["FAME"] = 7.0
        with self.assertRaises(dna.Incoerenza):
            n.passo(0.1, {"fame": 0.0, "attivita": 0.0, "pasto": 0.0})


class Statistica(unittest.TestCase):
    def test_confronto(self):
        self.assertLess(esperimento.confronto([1, 2, 1, 3, 2, 1, 2, 2, 1, 3], n=2000)[3], 0.01)
        self.assertGreater(esperimento.confronto([1, -1, 2, -2, 1, -1], n=2000)[3], 0.5)

    def test_holm(self):
        for a, b in zip(esperimento.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06]):
            self.assertAlmostEqual(a, b)

    def test_semi_riservati_separati_dalla_taratura(self):
        ip = json.loads((QUI / "ipotesi" / "l1.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(ip["semi"][0], 24)


class Stagioni(unittest.TestCase):
    def test_l1_si_riproduce(self):
        v = json.loads((QUI / "risultati" / "l1.json").read_text(encoding="utf-8"))["vite"]["scarso"]["intatto"]
        for s in (1000, 1001, 1002):
            r = organismo.vivi(G, s, cibi=2)
            self.assertEqual([r["pasti"], r["vita"]], v[str(s)])

    def test_il_cibo_cambia_con_la_stagione(self):
        r = organismo.vivi(G, 2, durata=60, stagioni=(6, 1, 15.0), traccia=True)
        numeri = [len(q["c"]) for q in r["traccia"]["quadri"]]
        self.assertEqual(set(numeri), {6, 1})
        self.assertGreaterEqual(sum(a != b for a, b in zip(numeri, numeri[1:])), 3)

    def test_muoversi_costa(self):
        kw = {"cibi": 0, "espr_fissa": {"FAME": 0.6}}
        self.assertLess(organismo.vivi(G, 1, costo_moto=1 / 25, **kw)["vita"], organismo.vivi(G, 1, **kw)["vita"])

    def test_verso_e_guadagno_della_marca(self):
        import esperimento_l1_1 as e
        fame = {"fame": 1.0, "attivita": 0.0, "pasto": 0.2}
        for epi, atteso in (({"segnale": "fame", "minimo": 0.1, "tau": 1.0, "verso": -1}, 0.1),
                            ({"segnale": "pasto", "minimo": 0.1, "tau": 1.0, "guadagno": 10}, 1.0)):
            n = dna.Nucleo(e.con_marca(**epi))
            for _ in range(200):
                n.passo(0.1, fame)
            self.assertAlmostEqual(n.acc["FAME"], atteso, places=3)
        with self.assertRaises(dna.GenomaNonValido):
            e.con_marca(segnale="fame", minimo=0.1, tau=1.0, verso=0)

    def test_genoma_l1_1_ha_la_marca_costante(self):
        import esperimento_l1_1 as e
        g, m = dna.carica(QUI / "genomi" / "l1_1.json"), {**e.MONDO, "durata": 60.0}
        a, b = organismo.vivi(g, 7, **m), organismo.vivi(e.fisse(m)["fissa 0.6"][0], 7, epi_fermo=True, **m)
        self.assertEqual((a["pasti"], a["vita"], a["acc"]["FAME"]), (b["pasti"], b["vita"], 0.6))

    def test_oracolo_segue_la_stagione(self):
        r = organismo.vivi(G, 2, durata=40, stagioni=(6, 1, 10.0), oracolo=(1.0, 0.0), epi_fermo=True, traccia=True)
        i = r["traccia"]["geni"].index("FAME")
        self.assertTrue(all(q["m"][i] == (1.0 if len(q["c"]) == 6 else 0.0) for q in r["traccia"]["quadri"][1:]))


class Db07(unittest.TestCase):
    def test_spegnere_fame_lascia_la_spinta_di_base(self):
        """Spento e quasi spento devono comportarsi allo stesso modo: nessun salto a FAME = 0."""
        a = organismo.vivi(G, 4, durata=30, espr_fissa={"FAME": 0.0})
        b = organismo.vivi(G, 4, durata=30, espr_fissa={"FAME": 1e-12})
        self.assertGreater(a["cammino"], 0)
        self.assertEqual(a["cammino"], b["cammino"])

    def test_freno_facoltativo(self):
        import esperimento_db07 as e
        self.assertNotIn("FRENO", e.genoma()["geni"])
        a = organismo.vivi(e.genoma(), 4, durata=60)
        b = organismo.vivi(e.genoma({}), 4, durata=60, spenti=["FRENO"])
        self.assertEqual((a["vita"], a["pasti"], a["cammino"]), (b["vita"], b["pasti"], b["cammino"]))

    def test_genoma_l1_2_e_quello_provato(self):
        import esperimento_db07 as e
        g = dna.carica(QUI / "genomi" / "l1_2.json")
        self.assertEqual(g["geni"], e.genoma(epi=0.4)["geni"])
        self.assertEqual(g["sviluppo"], e.L11["sviluppo"])

    def test_la_marca_segue_l_odore(self):
        import esperimento_db07 as e
        n = dna.Nucleo(e.genoma(epi=e.odore(0.1, 1.0, 2)))
        for odore, atteso in ((0.5, 1.0), (0.0, 0.1)):
            for _ in range(200):
                n.passo(0.1, {"fame": 0.5, "attivita": 0.0, "pasto": 0.0, "odore": odore})
            self.assertAlmostEqual(n.acc["FAME"], atteso, places=3)

    def test_impronta_copre_script_e_genomi(self):
        import esperimento_db07 as e
        self.assertNotEqual(esperimento.codice(), esperimento.codice(*e.FILE))

    def test_semi_mai_riusati(self):
        usati = [(0, 100)]
        for f in ("l1", "l1_1", "db07"):
            usati.append(tuple(json.loads((QUI / "ipotesi" / f"{f}.json").read_text(encoding="utf-8"))["semi"]))
        usati.sort()
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(usati, usati[1:])))


if __name__ == "__main__":
    unittest.main()
