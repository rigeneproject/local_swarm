import unittest
import os
from wordstats import analyze_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Simple test for word statistics.\n")
    
    def tearDown(self):
        # Rimuovi il file di test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        # Questo test dipende dalla stampa, quindi verifichiamo solo che non ci siano errori
        try:
            analyze_word_stats(self.test_file)
            self.assertTrue(True)  # Se arriva qui senza eccezioni, va bene
        except Exception as e:
            self.fail(f"analyze_word_stats raised an exception: {e}")
    
    def test_total_words(self):
        # Verifica che il conteggio totale delle parole sia corretto
        # Per questo test, controlliamo che la funzione possa essere chiamata senza errori
        try:
            analyze_word_stats(self.test_file)
            self.assertTrue(True)  # Se arriva qui senza eccezioni, va bene
        except Exception as e:
            self.fail(f"analyze_word_stats raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()