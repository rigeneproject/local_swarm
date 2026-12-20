import unittest
import os
import sys
from io import StringIO
from contextlib import redirect_stdout

# Aggiungi il percorso corrente al sys.path per importare wordstats
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo temporaneo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Some words are repeated.")
    
    def tearDown(self):
        # Rimuove il file di test dopo il test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        # Cattura l'output della funzione
        f = StringIO()
        with redirect_stdout(f):
            count_words(self.test_file)
        output = f.getvalue()
        
        # Verifica che l'output contenga il numero totale di parole
        self.assertIn("Numero totale di parole:", output)
        
        # Verifica che l'output contenga le parole più frequenti
        self.assertIn("this:", output)
        self.assertIn("test:", output)
        self.assertIn("words:", output)

if __name__ == '__main__':
    unittest.main()