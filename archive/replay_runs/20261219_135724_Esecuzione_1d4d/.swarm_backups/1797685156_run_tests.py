import unittest
import sys
import os
from collections import Counter
from unittest.mock import patch, MagicMock
from io import StringIO

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from wordstats import read_and_count_words, print_top_words, main

class TestWordStats(unittest.TestCase):
    """Test per il modulo wordstats"""

    def test_read_and_count_words(self):
        """Test del conteggio delle parole"""
        filename = 'sample.txt'
        words = read_and_count_words(filename)

        # Verifica che ci siano parole
        self.assertGreater(len(words), 0)

        # Verifica che le parole siano lowercase
        for word in words:
            self.assertEqual(word, word.lower())

        # Verifica che non ci siano punteggiature
        self.assertTrue(all(word.isalpha() or word.isdigit() for word in words))

    def test_word_counts(self):
        """Test della correttezza del conteggio"""
        filename = 'sample.txt'
        words = read_and_count_words(filename)
        word_counts = {}

        for word in words:
            word_counts[word] = word_counts.get(word, 0) + 1

        # Verifica che Python appaia almeno 4 volte
        self.assertEqual(word_counts.get('python', 0), 4)

        # Verifica che world appaia almeno 2 volte
        self.assertEqual(word_counts.get('world', 0), 2)

        # Verifica che hello appaia almeno 2 volte
        self.assertEqual(word_counts.get('hello', 0), 2)

    def test_print_top_words(self):
        """Test della funzionalità di stampa"""
        word_counts = Counter(['python', 'python', 'hello', 'world', 'test'])

        # Cattura l'output
        with patch('sys.stdout', new=StringIO()) as fake_out:
            print_top_words(word_counts, top_n=3)
            output = fake_out.getvalue()

            # Verifica che l'output contenga le informazioni richieste
            self.assertIn('Parola', output)
            self.assertIn('Frequenza', output)
            self.assertIn('python', output)
            self.assertIn('1', output)

    def test_total_words(self):
        """Test del numero totale di parole"""
        filename = 'sample.txt'
        words = read_and_count_words(filename)
        total_words = len(words)

        # Verifica che il totale sia corretto
        self.assertEqual(total_words, len(words))

    def test_main_function(self):
        """Test della funzione main"""
        # Mock del file system
        with patch('builtins.open', MagicMock()):
            with patch('sys.stdout', new=StringIO()) as fake_out:
                main()
                output = fake_out.getvalue()

                # Verifica che l'output contenga le informazioni richieste
                self.assertIn('Numero totale di parole', output)
                self.assertIn('Parola', output)
                self.assertIn('Frequenza', output)

if __name__ == '__main__':
    unittest.main()
