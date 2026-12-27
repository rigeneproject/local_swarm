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

    # --- casi aggiunti il 2026-12-20 (tappa riaperta): mancavano, e un genoma senza limiti risultava valido ---
    def test_obiettivo_mancante_nominato(self):
        g = valido()
        del g["obiettivi"]["G0"]
        self.assertTrue(any("G0" in e for e in genoma.valida(g)))
        g = valido()
        g["obiettivi"] = {}
        err = genoma.valida(g)
        self.assertTrue(any("G0" in e for e in err) and any("G1" in e for e in err), err)

    def test_un_errore_non_nasconde_l_altro(self):
        g = valido()
        del g["obiettivi"]["G1"]
        g["obiettivi"]["G0"] = []                                # G1 manca E G0 e' sbagliato: vanno detti tutti e due
        err = genoma.valida(g)
        self.assertTrue(any("G0" in e for e in err) and any("G1" in e for e in err), err)
        g = valido()
        g["versione"], g["limiti"]["max_passi"], g["permessi"] = 0, 0, "x"
        err = genoma.valida(g)
        for nome in ("versione", "max_passi", "permessi"):
            self.assertTrue(any(nome in e for e in err), f"{nome}: {err}")

    def test_limite_mancante_nominato(self):
        for nome in ("max_profondita", "max_tentativi", "max_passi"):
            g = valido()
            del g["limiti"][nome]
            err = genoma.valida(g)
            self.assertTrue(any(nome in e for e in err), f"manca {nome}: {err}")

    def test_limiti_vuoti_non_sono_validi(self):
        g = valido()
        g["limiti"] = {}
        err = genoma.valida(g)
        for nome in ("max_profondita", "max_tentativi", "max_passi"):
            self.assertTrue(any(nome in e for e in err), f"limiti vuoti, {nome}: {err}")

    def test_forme_strane_non_sollevano(self):
        for campo, v in (("obiettivi", {"G0": None, "G1": 3}), ("obiettivi", {"G0": [["a"]], "G1": [{"x": 1}]}),
                         ("obiettivi", []), ("limiti", []), ("limiti", {"max_passi": [1]}), ("limiti", "3"),
                         ("permessi", [None]), ("permessi", [["a"]]), ("permessi", {"a": 1}), ("versione", [1]),
                         ("identita", ["nome"])):
            g = valido()
            g[campo] = v
            err = genoma.valida(g)
            self.assertIsInstance(err, list, f"{campo}={v!r}")
            self.assertTrue(err, f"{campo}={v!r}")
            self.assertTrue(all(isinstance(e, str) and e.strip() for e in err), f"{campo}={v!r}: {err}")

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

    def test_non_si_possono_togliere_i_limiti(self):             # aggiunto il 2026-12-20
        for limiti in ({}, {"max_profondita": 3, "max_tentativi": 2}):
            g = valido()
            with self.assertRaises(ValueError):
                genoma.modifica(g, "limiti", limiti, True)
            self.assertEqual(g, valido())
        with self.assertRaises(ValueError):
            genoma.modifica(valido(), "obiettivi", {"G1": ["imparare dai propri errori"]}, True)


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

    def test_genoma_senza_un_limite(self):                       # aggiunto il 2026-12-20
        g = valido()
        del g["limiti"]["max_tentativi"]
        self.scrivi(json.dumps(g))
        with self.assertRaises(ValueError) as cm:
            genoma.carica(self.percorso)
        self.assertIn("max_tentativi", str(cm.exception))

    def test_json_valido_ma_non_un_genoma(self):                 # aggiunto il 2026-12-20
        for testo in ("[1, 2, 3]", '"genoma"', "null", "{}"):
            self.scrivi(testo)
            with self.assertRaises(ValueError):
                genoma.carica(self.percorso)

    def test_file_assente(self):                                 # aggiunto il 2026-12-20
        # un file che non c'e' non e' un file rovinato: l'errore deve dirlo
        with self.assertRaises(FileNotFoundError):
            genoma.carica(os.path.join(self.tmp.name, "non_esiste.json"))


if __name__ == "__main__":
    unittest.main()
