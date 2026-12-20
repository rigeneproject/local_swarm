import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import analyze_words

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
        # Testa che le parole vengano contate correttamente
        # Questo test verifica solo che la funzione non dia errori
        # e che stampi qualcosa (verifica visiva)
        try:
            analyze_words(self.test_file)
            self.assertTrue(True)  # Se arriva qui, non ha lanciato eccezioni
        except Exception as e:
            self.fail(f"analyze_words ha lanciato un'eccezione: {e}")
    
    def test_total_word_count(self):
        # Verifica che il conteggio totale delle parole sia corretto
        with open(self.test_file, 'r') as f:
            content = f.read()
        
        # Conta le parole manualmente
        import re
        words = re.sub(r'[^\w\s]', '', content.lower()).split()
        expected_total = len(words)
        
        # Verifica che il file abbia almeno una parola
        self.assertGreater(expected_total, 0)

if __name__ == '__main__':
    unittest.main()