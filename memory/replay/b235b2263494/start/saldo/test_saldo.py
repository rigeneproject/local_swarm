import unittest
from decimal import Decimal

from saldo import maggiore_uscita, per_mese, saldo

M = [
    {"data": "2026-01-05", "importo": "1200.00", "tipo": "entrata"},
    {"data": "2026-01-09", "importo": "0.10", "tipo": "uscita"},
    {"data": "2026-01-20", "importo": "0.20", "tipo": "uscita"},
    {"data": "2026-02-01", "importo": "450.35", "tipo": "uscita"},
    {"data": "2026-02-14", "importo": "80.00", "tipo": "entrata"},
    {"data": "2027-01-03", "importo": "19.99", "tipo": "uscita"},
]


class TestSaldo(unittest.TestCase):
    def test_saldo_esatto(self):
        self.assertEqual(saldo(M), Decimal("809.36"))

    def test_saldo_e_un_decimal(self):
        self.assertIsInstance(saldo(M), Decimal)

    def test_centesimi_senza_errori(self):
        piccoli = [
            {"data": "2026-03-01", "importo": "0.10", "tipo": "entrata"},
            {"data": "2026-03-02", "importo": "0.20", "tipo": "entrata"},
            {"data": "2026-03-03", "importo": "0.30", "tipo": "uscita"},
        ]
        self.assertEqual(saldo(piccoli), Decimal("0"))

    def test_saldo_vuoto(self):
        self.assertEqual(saldo([]), Decimal("0"))

    def test_per_mese(self):
        self.assertEqual(per_mese(M), {"2026-01": Decimal("1199.70"), "2026-02": Decimal("-370.35"),
                                       "2027-01": Decimal("-19.99")})

    def test_per_mese_vuoto(self):
        self.assertEqual(per_mese([]), {})

    def test_maggiore_uscita(self):
        self.assertEqual(maggiore_uscita(M)["data"], "2026-02-01")

    def test_maggiore_uscita_senza_uscite(self):
        self.assertIsNone(maggiore_uscita([{"data": "2026-01-05", "importo": "5.00", "tipo": "entrata"}]))
        self.assertIsNone(maggiore_uscita([]))

    def test_tipo_sconosciuto(self):
        with self.assertRaises(ValueError):
            saldo([{"data": "2026-01-05", "importo": "5.00", "tipo": "regalo"}])


if __name__ == "__main__":
    unittest.main()
