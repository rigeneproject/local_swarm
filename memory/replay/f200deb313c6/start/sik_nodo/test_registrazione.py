"""Controllo della bozza di registrazione SIK. NON MODIFICARE QUESTO FILE.

    python -m unittest test_registrazione -v
"""
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sik_registrazione" / "strumenti"))
import sik_nodo_core as core  # noqa: E402


class TestRegistrazione(unittest.TestCase):
    def test_record_e_scheda_rispettano_le_regole(self):
        errori = core.controlli_statici()
        self.assertEqual(errori, [], "\n" + "\n".join(errori))

    def test_verifica_eseguita_sui_file_di_adesso(self):
        self.assertTrue(core.ESITO_VERIFICA.is_file(), "esegui: python sik_nodo.py verifica")
        esito = json.loads(core.ESITO_VERIFICA.read_text(encoding="utf-8"))
        self.assertTrue(esito.get("ok"))
        self.assertEqual(esito.get("record_sha256"), core.sha(core.BOZZA_RECORD),
                         "il record e' cambiato dopo la verifica: riesegui python sik_nodo.py verifica")
        self.assertEqual(esito.get("scheda_sha256"), core.sha(core.BOZZA_SCHEDA),
                         "la scheda e' cambiata dopo la verifica: riesegui python sik_nodo.py verifica")


if __name__ == "__main__":
    unittest.main()
