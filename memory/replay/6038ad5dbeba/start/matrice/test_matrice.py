import unittest

from matrice import identita, potenza, prodotto, trasposta


class TestMatrice(unittest.TestCase):
    def test_trasposta(self):
        self.assertEqual(trasposta([[1, 2, 3], [4, 5, 6]]), [[1, 4], [2, 5], [3, 6]])

    def test_trasposta_non_modifica(self):
        m = [[1, 2], [3, 4]]
        trasposta(m)
        self.assertEqual(m, [[1, 2], [3, 4]])

    def test_identita(self):
        self.assertEqual(identita(3), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        self.assertEqual(identita(1), [[1]])

    def test_identita_non_valida(self):
        for n in (0, -2):
            with self.assertRaises(ValueError):
                identita(n)

    def test_prodotto(self):
        self.assertEqual(prodotto([[1, 2], [3, 4]], [[5, 6], [7, 8]]), [[19, 22], [43, 50]])

    def test_prodotto_rettangolare(self):
        self.assertEqual(prodotto([[1, 2, 3]], [[1], [2], [3]]), [[14]])
        self.assertEqual(prodotto([[1], [2]], [[3, 4]]), [[3, 4], [6, 8]])

    def test_prodotto_dimensioni_sbagliate(self):
        with self.assertRaises(ValueError):
            prodotto([[1, 2]], [[1, 2]])

    def test_matrice_non_rettangolare(self):
        with self.assertRaises(ValueError):
            trasposta([[1, 2], [3]])
        with self.assertRaises(ValueError):
            prodotto([[1, 2], [3]], [[1], [2]])

    def test_matrice_vuota(self):
        for m in ([], [[]]):
            with self.assertRaises(ValueError):
                trasposta(m)

    def test_potenza(self):
        f = [[1, 1], [1, 0]]
        self.assertEqual(potenza(f, 10), [[89, 55], [55, 34]])
        self.assertEqual(potenza(f, 1), f)
        self.assertEqual(potenza(f, 0), [[1, 0], [0, 1]])

    def test_potenza_non_valida(self):
        with self.assertRaises(ValueError):
            potenza([[1, 2, 3], [4, 5, 6]], 2)
        with self.assertRaises(ValueError):
            potenza([[1]], -1)

    def test_potenza_non_modifica(self):
        m = [[2, 0], [0, 2]]
        potenza(m, 3)
        self.assertEqual(m, [[2, 0], [0, 2]])


if __name__ == "__main__":
    unittest.main()
