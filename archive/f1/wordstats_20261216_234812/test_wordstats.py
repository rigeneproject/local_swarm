import unittest
import os
from wordstats import word_stats

class TestWordStats(unittest.TestCase):
    def test_word_stats(self):
        # Verifica che la funzione non sollevi eccezioni
        try:
            word_stats("sample.txt")
            self.assertTrue(True)  # Se arriva qui, non ci sono state eccezioni
        except Exception as e:
            self.fail(f"word_stats ha sollevato un'eccezione: {e}")

if __name__ == '__main__':
    unittest.main()