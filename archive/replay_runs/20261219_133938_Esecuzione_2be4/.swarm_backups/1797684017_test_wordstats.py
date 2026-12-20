import unittest
import os
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Some words are repeated.")
    
    def tearDown(self):
        # Rimuove il file di test dopo il test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        # Verifica che la funzione non sollevi eccezioni
        try:
            count_words(self.test_file)
            self.assertTrue(True)  # Se arriva qui, non ci sono eccezioni
        except Exception as e:
            self.fail(f"count_words ha sollevato un'eccezione: {e}")

if __name__ == '__main__':
    unittest.main()