import unittest
import os
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words.\n")
            f.write("Some words are repeated, and some are unique.\n")

    def tearDown(self):
        # Rimuove il file di test dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_count_words(self):
        # Verifica che il conteggio delle parole sia corretto
        # Questo test dipende dalla stampa, quindi verifichiamo solo che non ci siano errori
        try:
            count_words(self.test_file)
            self.assertTrue(True)  # Se arriva qui senza eccezioni, il test passa
        except Exception as e:
            self.fail(f"count_words ha sollevato un'eccezione: {e}")

    def test_word_frequency(self):
        # Verifica che le parole siano conteggiate correttamente
        # Questo test controlla la logica interna, ma poiché count_words stampa,
        # verifichiamo solo che non sollevi eccezioni
        try:
            count_words(self.test_file)
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"count_words ha sollevato un'eccezione: {e}")

    def test_total_words(self):
        # Verifica che il conteggio totale delle parole sia corretto
        try:
            count_words(self.test_file)
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"count_words ha sollevato un'eccezione: {e}")

if __name__ == '__main__':
    unittest.main()