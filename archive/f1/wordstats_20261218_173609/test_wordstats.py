import unittest
import os
import sys
from collections import Counter
import re

# Aggiungiamo il percorso della cartella wordstats al path Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importiamo la funzione da testare
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Creare un file temporaneo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
    
    def tearDown(self):
        # Eliminare il file temporaneo dopo il test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        # Testiamo la funzione count_words direttamente
        # Dobbiamo catturare l'output della funzione
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            count_words(self.test_file)
        output = f.getvalue()
        
        # Verificare che il numero totale di parole sia corretto
        self.assertIn("Numero totale di parole: 8", output)
        
        # Verificare che le parole più frequenti siano presenti
        self.assertIn("this: 2", output)
        self.assertIn("test: 2", output)

if __name__ == '__main__':
    unittest.main()