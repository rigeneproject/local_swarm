import unittest
import os
import sys
from io import StringIO
from contextlib import redirect_stdout

# Aggiungi il percorso corrente al path Python per importare wordstats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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
            # Cattura l'output della funzione
            f = StringIO()
            with redirect_stdout(f):
                count_words(self.test_file)
            output = f.getvalue()
            
            # Verifica che l'output contenga il numero totale di parole
            self.assertIn("Numero totale di parole:", output)
            
            # Verifica che l'output contenga almeno una parola
            self.assertGreater(len(output.strip()), 0)
            
        except Exception as e:
            self.fail(f"count_words ha sollevato un'eccezione: {e}")

if __name__ == '__main__':
    unittest.main()