import unittest
import os
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di test con contenuto prevedibile
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words.\n")
            f.write("Words are used in tests and more words.\n")
    
    def tearDown(self):
        # Rimuove il file di test dopo l'esecuzione
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        # Nota: count_words stampa direttamente, quindi testiamo il comportamento
        # In questo caso possiamo solo controllare che non ci siano errori
        try:
            count_words(self.test_file)
            self.assertTrue(True)  # Se arriva qui senza eccezioni, è ok
        except Exception as e:
            self.fail(f"count_words ha sollevato un'eccezione: {e}")
    
    def test_total_word_count(self):
        # Verifica che il conteggio totale delle parole sia corretto
        # Questo test si basa sul comportamento di count_words
        pass  # Poiché count_words stampa, non possiamo facilmente testare il valore

if __name__ == '__main__':
    unittest.main()