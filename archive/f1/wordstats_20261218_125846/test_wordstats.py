import unittest
import os
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    def setUp(self):
        # Creare un file di test temporaneo
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
    
    def tearDown(self):
        # Rimuovere il file di test dopo l'esecuzione
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        # Verificare che la funzione non sollevi eccezioni
        try:
            count_words(self.test_file)
            self.assertTrue(True)  # Se arriva qui, non ci sono errori
        except Exception as e:
            self.fail(f"count_words raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()