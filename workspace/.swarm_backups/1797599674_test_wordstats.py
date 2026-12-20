import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Creiamo un file temporaneo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Test, test, and more tests!\n")
    
    def tearDown(self):
        # Rimuoviamo il file temporaneo dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifichiamo che venga stampato il totale delle parole
        # Questo test controlla solo che la funzione non dia errori
        try:
            count_words(self.test_file)
        except Exception as e:
            self.fail(f"count_words raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()