import unittest
import os
import io
from contextlib import redirect_stdout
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
        f = io.StringIO()
        with redirect_stdout(f):
            analyze_word_stats(self.test_file)
        output = f.getvalue()
        
        # Controlla che ci siano le parole attese
        self.assertIn("test", output)
        self.assertIn("this", output)
        self.assertIn("simple", output)
    
    def test_total_words(self):
        # Verifica che il conteggio totale delle parole sia corretto
        f = io.StringIO()
        with redirect_stdout(f):
            analyze_word_stats(self.test_file)
        output = f.getvalue()
        
        # Controlla che il numero totale di parole sia presente
        self.assertIn("Numero totale di parole:", output)

if __name__ == '__main__':
    unittest.main()