import unittest
import os
import sys
from io import StringIO
from contextlib import redirect_stdout

# Aggiungi il percorso corrente al path Python per importare wordstats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words, print_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Simple test for word counting.\n")
    
    def tearDown(self):
        # Rimuove il file di test dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        word_count, total_words = count_words(self.test_file)
        
        # Verifica che il conteggio sia corretto
        self.assertEqual(total_words, 10)
        self.assertIn('this', word_count)
        self.assertIn('test', word_count)
        self.assertIn('simple', word_count)
    
    def test_print_word_stats(self):
        # Testa la funzione di stampa (verifica che non sollevi eccezioni)
        try:
            f = StringIO()
            with redirect_stdout(f):
                print_word_stats(self.test_file)
            output = f.getvalue()
            # Verifica che l'output contenga almeno una parola e il totale
            self.assertIn("Total words:", output)
            self.assertTrue(len(output.strip()) > 0)
        except Exception as e:
            self.fail(f"print_word_stats raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()