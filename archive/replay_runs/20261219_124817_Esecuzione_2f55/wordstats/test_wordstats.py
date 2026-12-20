import unittest
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import analyze_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Words are important.")
    
    def tearDown(self):
        # Rimuovi il file di test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che le parole siano contate correttamente
        # Nota: la funzione stampa i risultati, non restituisce nulla
        # Quindi testiamo solo che non ci siano errori
        try:
            analyze_words(self.test_file)
            # Se arriviamo qui senza eccezioni, il test è passato
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"analyze_words ha sollevato un'eccezione: {e}")

if __name__ == '__main__':
    unittest.main()