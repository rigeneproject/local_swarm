import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import analyze_text

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Creare un file di testo temporaneo
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.")
    
    def tearDown(self):
        # Eliminare il file di test dopo l'esecuzione
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_frequency(self):
        # Verifica che la funzione non sollevi eccezioni
        try:
            analyze_text(self.test_file)
            self.assertTrue(True)  # Se arriva qui, non ci sono eccezioni
        except Exception as e:
            self.fail(f"analyze_text raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()