import unittest
import os
import io
from contextlib import redirect_stdout
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    def setUp(self):
        # Creare un file di testo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Test, test, and more tests!\n")

    def tearDown(self):
        # Rimuovere il file di test dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        f = io.StringIO()
        with redirect_stdout(f):
            count_words(self.test_file)
        output = f.getvalue()
        
        # Controlla che il numero totale di parole sia corretto (13 parole)
        self.assertIn("Numero totale di parole: 13", output)

    def test_total_words(self):
        # Verifica il conteggio totale delle parole
        f = io.StringIO()
        with redirect_stdout(f):
            count_words(self.test_file)
        output = f.getvalue()
        
        # Controlla che ci siano le parole più frequenti
        self.assertIn("test:", output)
        self.assertIn("is:", output)
        self.assertIn("this:", output)

if __name__ == '__main__':
    unittest.main()