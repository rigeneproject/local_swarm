import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import compiti, verificatore as V  # noqa: E402


class Compiti(unittest.TestCase):
    def test_insiemi_separati_e_stabili(self):
        tutti = [c for n in compiti.INSIEMI for c in compiti.insieme(n)]
        self.assertEqual(len(tutti), 16 * 9)
        self.assertEqual(len({c.testo for c in tutti}), len(tutti), "due varianti hanno lo stesso testo")
        self.assertEqual(len({c.impronta for c in tutti}), len(tutti))
        self.assertEqual(compiti.crea("corse", 3), compiti.crea("corse", 3))
        for c in tutti:
            self.assertEqual(len(c.visibili), 4)
            self.assertGreaterEqual(len(c.nascosti), 8, c.id)
            self.assertGreater(len({repr(a) for _, a in c.nascosti}), 2, c.id)

    def test_riferimenti_a_mano(self):
        def f(n, v):
            return compiti.FAMIGLIE[n](v)[1]
        self.assertEqual(f("corse", 0)("aabccc"), "2ab3c")
        self.assertEqual([f("multiplo", 1)(x) for x in (5, 15, -5, 14)], [0, 20, 0, 10])
        self.assertEqual([f("multiplo", 2)(x) for x in (2, -2, 3)], [0, 0, 4])
        self.assertEqual(f("intervalli", 1)([[3, 1], [4, 6]]), 5)
        self.assertEqual(f("orario", 1)("23:55", 1), "12:02am (+1g)")
        self.assertEqual(f("orario", 0)("00:10", -1), "23:55 (-1g)")
        self.assertEqual([f("parentesi", 0)(x) for x in ("([])", "(]", "a(", "")], [2, -2, -2, 0])
        self.assertEqual(f("matrice", 2)([[1, 2], [3, 4]]), [1, 2, 4, 3])
        self.assertEqual(f("matrice", 0)([[1, 2], [3, 4]]), [1, 3, 4, 2])
        self.assertEqual(f("base", 0)(-5), "~1_01")
        self.assertEqual(f("versioni", 0)(["1.0-rc", "1", "1.0"]), "1")
        self.assertEqual([f("espressione", i)("2 + 3 * 4 - 1") for i in (0, 1, 2)], [19, 15, 11])
        self.assertEqual(f("espressione", 3)("9 - 4 - 1"), 6)
        self.assertEqual(f("automa", 0)("1 2 EXT SUB"), 1)
        self.assertEqual(f("calendario", 0)(360), "1/1/2 1")
        self.assertEqual(f("campi", 0)("a;'b;''c';"), ["a", "b;'c", ""])


class Giudice(unittest.TestCase):
    casi = [((1,), 2), ((5,), 6)]

    def test_giusto_e_sbagliato(self):
        self.assertTrue(V.esegui("def f(x):\n    return x + 1", self.casi)["ok"])
        r = V.esegui("def f(x):\n    return 2", self.casi)
        self.assertEqual((r["ok"], r["passati"]), (False, 1))
        self.assertIn("f(5) ha dato 2, doveva dare 6", V.riscontro(self.casi, r))
        self.assertFalse(V.esegui("def f(x):\n    return float(x + 1)", self.casi)["ok"], "il tipo conta")

    def test_moduli_ammessi_e_classi(self):
        self.assertTrue(V.esegui("import re, math\nfrom collections import Counter\nclass A:\n    pass\ndef f(x):\n    return math.floor(x) + 1", self.casi)["ok"])

    def test_datetime_ammesso(self):
        self.assertIsNone(V.controlla("import datetime\nfrom datetime import datetime as d\ndef f(x): return datetime.datetime(1, 1, 1)"))

    def test_rifiuti(self):
        for c in ("import os\ndef f(x): return x", "def f(x): return open('a')", "def f(x): return ().__class__", "import re\ndef f(x): return re.enum.sys",
                  "from re import enum\ndef f(x): return 1", "def f(x): return eval('1')", "def f(x): return '{0.__class__}'.format(x)",
                  "def f(x): return getattr(x, 'a')", "x = 1", "def f(x:", "import re as r\nq = r\ndef f(x): return q.functools"):
            self.assertIsNotNone(V.controlla(c), c)

    def test_tempo_e_memoria(self):
        self.assertIn("tempo", V.esegui("def f(x):\n    while True: pass", self.casi, secondi=1)["errore"])
        r = V.esegui("def f(x):\n    return len([0] * (10**9))", self.casi, memoria_mb=128)
        self.assertFalse(r["ok"])

    def test_estrai(self):
        self.assertEqual(V.estrai("ecco\n```python\ndef f(x):\n    return 1\n```\nprova\n```python\nf(1)\n```"), "def f(x):\n    return 1")


if __name__ == "__main__":
    unittest.main()
