import unittest

from orari import formatta, in_minuti, somma


class TestInMinuti(unittest.TestCase):
    def test_ore_e_minuti(self):
        for t in ("1h 30m", "1h30m", " 1h  30m "):
            self.assertEqual(in_minuti(t), 90, t)

    def test_solo_minuti(self):
        self.assertEqual(in_minuti("90m"), 90)
        self.assertEqual(in_minuti("0m"), 0)

    def test_solo_ore(self):
        self.assertEqual(in_minuti("2h"), 120)

    def test_due_punti(self):
        self.assertEqual(in_minuti("1:30"), 90)
        self.assertEqual(in_minuti("0:05"), 5)
        self.assertEqual(in_minuti("12:00"), 720)

    def test_vuoto_non_valido(self):
        for t in ("", "   "):
            with self.assertRaises(ValueError, msg=repr(t)):
                in_minuti(t)

    def test_testo_non_valido(self):
        for t in ("abc", "1h 30", "30m 1h", "-5m", "1.5h", "1:5", "1:60"):
            with self.assertRaises(ValueError, msg=repr(t)):
                in_minuti(t)

    def test_minuti_oltre_59_con_le_ore(self):
        with self.assertRaises(ValueError):
            in_minuti("1h 75m")


class TestFormatta(unittest.TestCase):
    def test_misto(self):
        self.assertEqual(formatta(90), "1h 30m")

    def test_ore_tonde(self):
        self.assertEqual(formatta(120), "2h")

    def test_minuti(self):
        self.assertEqual(formatta(45), "45m")
        self.assertEqual(formatta(0), "0m")

    def test_negativo(self):
        with self.assertRaises(ValueError):
            formatta(-5)


class TestSomma(unittest.TestCase):
    def test_somma(self):
        self.assertEqual(somma(["45m", "1h 15m", "0:30"]), "2h 30m")

    def test_somma_tonda(self):
        self.assertEqual(somma(["30m", "1:30"]), "2h")

    def test_somma_vuota(self):
        self.assertEqual(somma([]), "0m")


if __name__ == "__main__":
    unittest.main()
