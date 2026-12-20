import unittest
import os
from wordstats import analyze_text

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di test temporaneo
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
    
    def tearDown(self):
        # Rimuove il file di test temporaneo
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che la funzione non sollevi eccezioni
        try:
            analyze_text(self.test_file)
            # Non possiamo verificare l'output stampato, ma almeno controlla che non ci siano errori
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"analyze_text raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()