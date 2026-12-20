import unittest
import os
import sys
from collections import Counter

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_count_words, print_word_stats


class TestWordStats(unittest.TestCase):
    def setUp(self):
        """Crea un file di test temporaneo."""
        self.test_file = "test_sample.txt"
        self.test_text = "Hello world! This is a test. Hello again. World of Python. Test, test, test. Python is great. Great, great, great world."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_text)
    
    def tearDown(self):
        """Rimuove il file di test temporaneo."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_read_and_count_words(self):
        """Testa la lettura e il conteggio delle parole."""
        words = read_and_count_words(self.test_file)
        
        # Verifica che il numero di parole sia corretto
        expected_words = ['hello', 'world', 'this', 'is', 'a', 'test', 'hello', 'again', 'world', 'of', 'python', 'test', 'test', 'test', 'python', 'is', 'great', 'great', 'great', 'world']
        self.assertEqual(words, expected_words)
    
    def test_word_counts(self):
        """Testa il conteggio delle parole."""
        words = read_and_count_words(self.test_file)
        word_counts = Counter(words)
        
        # Verifica i conteggi
        self.assertEqual(word_counts['hello'], 2)
        self.assertEqual(word_counts['world'], 3)
        self.assertEqual(word_counts['test'], 4)
        self.assertEqual(word_counts['python'], 2)
        self.assertEqual(word_counts['great'], 3)
    
    def test_total_word_count(self):
        """Testa il numero totale di parole."""
        words = read_and_count_words(self.test_file)
        self.assertEqual(len(words), 20)
    
    def test_print_word_stats(self):
        """Testa la funzione di stampa."""
        import io
        import contextlib
        
        # Cattura l'output stampato
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            print_word_stats(self.test_file)
        
        output = f.getvalue()
        
        # Verifica che l'output contenga le informazioni richieste
        self.assertIn("10 parole più frequenti", output)
        self.assertIn("Numero totale di parole", output)
        self.assertIn("hello", output.lower())
        self.assertIn("world", output.lower())


if __name__ == "__main__":
    unittest.main()
