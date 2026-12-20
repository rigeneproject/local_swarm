"""Tappa DA-11: test di accettazione del registro di eventi a sola aggiunta. Scritti dal Moderatore PRIMA del
lavoro: sono la specifica. Non modificare questo file: conta la copia tenuta dal Moderatore."""
import hashlib
import json
import os
import tempfile
import unittest

import registro_eventi as reg


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = os.path.join(self.tmp.name, "eventi.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def righe(self):
        with open(self.p, encoding="utf-8") as f:
            return [r for r in f.read().split("\n") if r.strip()]

    def riscrivi(self, righe):
        with open(self.p, "w", encoding="utf-8") as f:
            f.write("\n".join(righe) + "\n")

    def test_genesi(self):
        self.assertEqual(reg.GENESI, "0" * 64)

    def test_formula_impronta(self):
        ev = {"tipo": "prova", "testo": "città", "n": 2}
        atteso = hashlib.sha256(json.dumps([reg.GENESI, 1, ev], sort_keys=True, separators=(",", ":"),
                                           ensure_ascii=False).encode("utf-8")).hexdigest()
        self.assertEqual(reg.impronta(reg.GENESI, 1, ev), atteso)

    def test_file_assente(self):
        self.assertEqual(reg.leggi(self.p), [])
        self.assertEqual(reg.verifica(self.p), (True, None))

    def test_prima_riga(self):
        r = reg.aggiungi(self.p, {"tipo": "inizio"})
        self.assertEqual(r, {"n": 1, "prec": reg.GENESI, "evento": {"tipo": "inizio"},
                             "impronta": reg.impronta(reg.GENESI, 1, {"tipo": "inizio"})})
        self.assertEqual(reg.leggi(self.p), [r])
        self.assertEqual(len(self.righe()), 1)

    def test_catena(self):
        a = reg.aggiungi(self.p, {"tipo": "a"})
        b = reg.aggiungi(self.p, {"tipo": "b", "valori": [1, 2, 3]})
        c = reg.aggiungi(self.p, {"tipo": "c", "testo": "perché"})
        self.assertEqual([x["n"] for x in (a, b, c)], [1, 2, 3])
        self.assertEqual((b["prec"], c["prec"]), (a["impronta"], b["impronta"]))
        self.assertEqual(c["impronta"], reg.impronta(b["impronta"], 3, {"tipo": "c", "testo": "perché"}))
        self.assertEqual(reg.leggi(self.p), [a, b, c])
        self.assertEqual(reg.verifica(self.p), (True, None))

    def test_una_riga_json_per_evento(self):
        for i in range(4):
            reg.aggiungi(self.p, {"i": i})
        righe = self.righe()
        self.assertEqual(len(righe), 4)
        self.assertEqual([json.loads(r)["evento"]["i"] for r in righe], [0, 1, 2, 3])

    def test_non_riscrive_le_righe_gia_presenti(self):
        reg.aggiungi(self.p, {"i": 0})
        reg.aggiungi(self.p, {"i": 1})
        prima = self.righe()
        reg.aggiungi(self.p, {"i": 2})
        self.assertEqual(self.righe()[:2], prima)

    def test_evento_non_dizionario(self):
        for x in ("testo", 3, None, ["a"]):
            with self.assertRaises(TypeError):
                reg.aggiungi(self.p, x)
        self.assertEqual(reg.leggi(self.p), [])

    def test_evento_modificato(self):
        for i in range(3):
            reg.aggiungi(self.p, {"i": i})
        righe = self.righe()
        r = json.loads(righe[1])
        r["evento"]["i"] = 99
        righe[1] = json.dumps(r)
        self.riscrivi(righe)
        self.assertEqual(reg.verifica(self.p), (False, 2))

    def test_riga_tolta(self):
        for i in range(3):
            reg.aggiungi(self.p, {"i": i})
        righe = self.righe()
        self.riscrivi([righe[0], righe[2]])
        self.assertEqual(reg.verifica(self.p), (False, 2))

    def test_riga_non_json(self):
        reg.aggiungi(self.p, {"i": 0})
        with open(self.p, "a", encoding="utf-8") as f:
            f.write("questa non e' una riga valida\n")
        self.assertEqual(reg.verifica(self.p), (False, 2))

    def test_catena_ricalcolata_da_capo_non_inganna_la_riga_dopo(self):
        for i in range(3):
            reg.aggiungi(self.p, {"i": i})
        righe = self.righe()
        r = json.loads(righe[0])
        r["evento"]["i"] = 7
        r["impronta"] = reg.impronta(r["prec"], 1, r["evento"])      # la prima riga torna coerente con se stessa
        righe[0] = json.dumps(r)
        self.riscrivi(righe)
        self.assertEqual(reg.verifica(self.p), (False, 2))           # ma la seconda non la riconosce

    def test_non_aggiunge_a_un_registro_rovinato(self):
        reg.aggiungi(self.p, {"i": 0})
        reg.aggiungi(self.p, {"i": 1})
        righe = self.righe()
        r = json.loads(righe[0])
        r["evento"]["i"] = 5
        righe[0] = json.dumps(r)
        self.riscrivi(righe)
        prima = self.righe()
        with self.assertRaises(ValueError):
            reg.aggiungi(self.p, {"i": 2})
        self.assertEqual(self.righe(), prima)


if __name__ == "__main__":
    unittest.main()
