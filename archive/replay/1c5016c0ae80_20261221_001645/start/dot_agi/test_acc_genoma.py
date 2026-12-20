"""Tappa DA-10: test di accettazione del genoma digitale. Scritti dal Moderatore PRIMA del lavoro: sono la
specifica. Non modificare questo file: per chiudere la tappa conta la copia tenuta dal Moderatore."""
import copy
import hashlib
import json
import os
import tempfile
import unittest

import genoma


def valido():
    return {"versione": 1, "identita": "swarm cerebrale locale",
            "obiettivi": {"G0": ["non superare i limiti dati dal Moderatore"], "G1": ["imparare dai propri errori"]},
            "limiti": {"max_profondita": 3, "max_tentativi": 2, "max_passi": 50},
            "permessi": ["leggi_file"]}


class TestValida(unittest.TestCase):
    def test_genoma_valido(self):
        self.assertEqual(genoma.valida(valido()), [])

    def test_permessi_vuoti_vanno_bene(self):
        g = valido()
        g["permessi"] = []
        self.assertEqual(genoma.valida(g), [])

    def test_non_dizionario_non_solleva(self):
        for x in (None, [], "genoma", 3):
            err = genoma.valida(x)
            self.assertIsInstance(err, list)
            self.assertTrue(err)

    def test_campo_mancante_nominato(self):
        for campo in ("versione", "identita", "obiettivi", "limiti", "permessi"):
            g = valido()
            del g[campo]
            err = genoma.valida(g)
            self.assertTrue(any(campo in e for e in err), f"{campo}: {err}")

    def test_versione(self):
        for v in (0, -1, 1.5, "1", True, None):
            g = valido()
            g["versione"] = v
            self.assertTrue(any("versione" in e for e in genoma.valida(g)), repr(v))

    def test_identita_vuota(self):
        for v in ("", "   ", 7):
            g = valido()
            g["identita"] = v
            self.assertTrue(any("identita" in e for e in genoma.valida(g)), repr(v))

    def test_obiettivi(self):
        for livello in ("G0", "G1"):
            for v in ([], [""], ["ok", 3], "testo", None):
                g = valido()
                g["obiettivi"][livello] = v
                self.assertTrue(any(livello in e for e in genoma.valida(g)), f"{livello}={v!r}")
        g = valido()
        del g["obiettivi"]["G1"]
        self.assertTrue(any("G1" in e for e in genoma.valida(g)))

    def test_limiti(self):
        for nome, sbagliati in (("max_profondita", (0, 11, "3", 2.0, True)), ("max_tentativi", (0, 11, None)),
                                ("max_passi", (0, 1001, -5))):
            for v in sbagliati:
                g = valido()
                g["limiti"][nome] = v
                self.assertTrue(any(nome in e for e in genoma.valida(g)), f"{nome}={v!r}")
        g = valido()
        g["limiti"] = {"max_profondita": 10, "max_tentativi": 1, "max_passi": 1000}
        self.assertEqual(genoma.valida(g), [])

    def test_permessi(self):
        for v in ("leggi_file", [1, 2], None):
            g = valido()
            g["permessi"] = v
            self.assertTrue(any("permessi" in e for e in genoma.valida(g)), repr(v))


class TestImpronta(unittest.TestCase):
    def test_formula(self):
        g = valido()
        atteso = hashlib.sha256(json.dumps(g, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                                .encode("utf-8")).hexdigest()
        self.assertEqual(genoma.impronta(g), atteso)

    def test_ordine_delle_chiavi_non_conta(self):
        g = valido()
        rovescio = {k: g[k] for k in reversed(list(g))}
        self.assertEqual(genoma.impronta(g), genoma.impronta(rovescio))

    def test_cambia_con_il_contenuto(self):
        g = valido()
        h = valido()
        h["identita"] = "città"            # anche con lettere accentate
        self.assertNotEqual(genoma.impronta(g), genoma.impronta(h))
        self.assertEqual(len(genoma.impronta(h)), 64)


class TestModifica(unittest.TestCase):
    def test_modifica_approvata(self):
        g = valido()
        prima = copy.deepcopy(g)
        n = genoma.modifica(g, "permessi", ["leggi_file", "scrivi_file"], True)
        self.assertEqual(g, prima)                               # l'originale non cambia mai
        self.assertEqual(n["versione"], 2)
        self.assertEqual(n["permessi"], ["leggi_file", "scrivi_file"])
        self.assertEqual(n["obiettivi"], prima["obiettivi"])
        n["obiettivi"]["G0"].append("x")                         # copia profonda
        self.assertEqual(g["obiettivi"], prima["obiettivi"])

    def test_senza_approvazione(self):
        g = valido()
        for approvata in (False, None, 1, "si"):
            with self.assertRaises(PermissionError):
                genoma.modifica(g, "identita", "altro nome", approvata)
        self.assertEqual(g, valido())

    def test_campo_non_modificabile(self):
        for campo in ("versione", "colore"):
            with self.assertRaises(ValueError):
                genoma.modifica(valido(), campo, 5, True)

    def test_risultato_non_valido(self):
        g = valido()
        with self.assertRaises(ValueError):
            genoma.modifica(g, "limiti", {"max_profondita": 99, "max_tentativi": 2, "max_passi": 50}, True)
        self.assertEqual(g, valido())


class TestCarica(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.percorso = os.path.join(self.tmp.name, "genoma.json")

    def tearDown(self):
        self.tmp.cleanup()

    def scrivi(self, testo):
        with open(self.percorso, "w", encoding="utf-8") as f:
            f.write(testo)

    def test_carica_valido(self):
        g = valido()
        g["identita"] = "sciame più attento"
        self.scrivi(json.dumps(g, ensure_ascii=False))
        self.assertEqual(genoma.carica(self.percorso), g)

    def test_json_rotto(self):
        self.scrivi('{"versione": 1, ')
        with self.assertRaises(ValueError):
            genoma.carica(self.percorso)

    def test_genoma_non_valido(self):
        g = valido()
        g["limiti"]["max_passi"] = 0
        self.scrivi(json.dumps(g))
        with self.assertRaises(ValueError) as cm:
            genoma.carica(self.percorso)
        self.assertIn("max_passi", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
