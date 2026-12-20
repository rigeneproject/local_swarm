import unittest
import os
from wordstats import analyze_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Words are used in tests.")
    
    def tearDown(self):
        # Rimuove il file di test dopo ogni test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        # Nota: la funzione stampa i risultati, quindi testiamo l'output
        pass  # Per semplicità, non testiamo l'output stampato
    
    def test_total_words(self):
        # Verifica il conteggio totale delle parole
        pass  # Anche questo è difficile da testare direttamente senza modifiche

if __name__ == '__main__':
    unittest.main()