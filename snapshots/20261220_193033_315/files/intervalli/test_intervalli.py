import unittest

from intervalli import buchi, totale, unisci


class TestUnisci(unittest.TestCase):
    def test_vuoto(self):
        self.assertEqual(unisci([]), [])

    def test_sovrapposti(self):
        self.assertEqual(unisci([(1, 3), (2, 6), (8, 10)]), [(1, 6), (8, 10)])

    def test_non_ordinati(self):
        self.assertEqual(unisci([(8, 10), (1, 3), (2, 6)]), [(1, 6), (8, 10)])

    def test_adiacenti_si_uniscono(self):
        self.assertEqual(unisci([(1, 2), (2, 3), (3, 4)]), [(1, 4)])

    def test_contenuto(self):
        self.assertEqual(unisci([(1, 10), (2, 3), (4, 5)]), [(1, 10)])

    def test_liste_accettate_e_tuple_in_uscita(self):
        out = unisci([[5, 7], [1, 2]])
        self.assertEqual(out, [(1, 2), (5, 7)])
        self.assertTrue(all(isinstance(x, tuple) for x in out))

    def test_ingresso_non_modificato(self):
        dati = [(5, 7), (1, 2)]
        unisci(dati)
        self.assertEqual(dati, [(5, 7), (1, 2)])

    def test_intervallo_rovesciato(self):
        with self.assertRaises(ValueError):
            unisci([(3, 1)])

    def test_punto(self):
        self.assertEqual(unisci([(2, 2), (2, 2)]), [(2, 2)])


class TestTotaleBuchi(unittest.TestCase):
    def test_totale(self):
        self.assertEqual(totale([(1, 3), (2, 6), (8, 10)]), 7)

    def test_totale_vuoto(self):
        self.assertEqual(totale([]), 0)

    def test_buchi(self):
        self.assertEqual(buchi([(8, 10), (1, 3), (2, 6), (12, 15)]), [(6, 8), (10, 12)])

    def test_buchi_senza_spazi(self):
        self.assertEqual(buchi([(1, 2), (2, 3)]), [])
        self.assertEqual(buchi([]), [])


if __name__ == "__main__":
    unittest.main()
