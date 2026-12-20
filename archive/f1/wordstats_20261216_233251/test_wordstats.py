import unittest
import os
from wordstats import word_stats

class TestWordStats(unittest.TestCase):
    def test_word_stats(self):
        # Verifica che il file sample.txt esista
        self.assertTrue(os.path.exists('sample.txt'))
        
        # Esegui la funzione e controlla che non sollevi eccezioni
        try:
            word_stats('sample.txt')
            # Poiché la funzione stampa, non possiamo testare direttamente l'output
            # Ma possiamo verificare che non ci siano errori
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"word_stats ha sollevato un'eccezione: {e}")

if __name__ == '__main__':
    unittest.main()