import unittest
import os
import sys
from unittest.mock import patch
from io import StringIO

# Aggiungiamo il percorso del file wordstats.py al path di Python
sys.path.insert(0, os.path.dirname(__file__))

# Importare direttamente il modulo
import wordstats.wordstats as wordstats_module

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
        # Redirigere l'output standard per catturarlo
        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            wordstats_module.count_words(self.test_file)
        
        output = captured_output.getvalue()
        
        # Verificare che il numero totale di parole sia corretto
        self.assertIn("Numero totale di parole: 9", output)
        
        # Verificare che le parole più frequenti siano presenti
        self.assertIn("this: 2", output)
        self.assertIn("test: 2", output)

if __name__ == '__main__':
    unittest.main()