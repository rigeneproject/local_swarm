import unittest
import sys
import os
from unittest.mock import patch, MagicMock

# Aggiungo il percorso alla cartella wordstats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words, get_top_words, print_top_words, print_total_words, wordstats

class TestWordstats(unittest.TestCase):
    def test_count_words(self):
        """Test del conteggio delle parole."""
        text = "Hello world! This is a test."
        words = count_words(text)
        self.assertEqual(words, ['hello', 'world', 'this', 'is', 'a', 'test'])

    def test_count_words_ignore_case(self):
        """Test che ignora maiuscole."""
        text = "Hello hello HELLO"
        words = count_words(text)
        self.assertEqual(words, ['hello', 'hello', 'hello'])

    def test_count_words_ignore_punctuation(self):
        """Test che ignora punteggiatura."""
        text = "Hello, world! This is a test."
        words = count_words(text)
        self.assertEqual(words, ['hello', 'world', 'this', 'is', 'a', 'test'])

    def test_get_top_words(self):
        """Test del recupero delle parole più frequenti."""
        words = ['hello', 'world', 'hello', 'test', 'test', 'test', 'python']
        top_words = get_top_words(words, n=3)
        self.assertEqual(top_words, [('test', 3), ('hello', 2), ('world', 1)])

    def test_get_top_words_default(self):
        """Test con n=10."""
        words = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']
        top_words = get_top_words(words)
        self.assertEqual(len(top_words), 10)

    def test_print_top_words(self):
        """Test della funzione di stampa delle parole più frequenti."""
        with patch('sys.stdout', new=MagicMock()) as mock_stdout:
            print_top_words([('hello', 5), ('world', 3)])
            output = mock_stdout.getvalue()
            self.assertIn('--- 10 parole più frequenti ---', output)
            self.assertIn('hello: 5', output)
            self.assertIn('world: 3', output)

    def test_print_total_words(self):
        """Test della funzione di stampa del totale."""
        with patch('sys.stdout', new=MagicMock()) as mock_stdout:
            print_total_words(42)
            output = mock_stdout.getvalue()
            self.assertIn('Numero totale di parole: 42', output)

    def test_wordstats_file_not_found(self):
        """Test gestione file non trovato."""
        with patch('sys.stdout', new=MagicMock()) as mock_stdout:
            wordstats('nonexistent.txt')
            output = mock_stdout.getvalue()
            self.assertIn('non trovato', output)

    def test_wordstats_with_sample_file(self):
        """Test con il file sample.txt."""
        with patch('sys.stdout', new=MagicMock()) as mock_stdout:
            wordstats('sample.txt')
            output = mock_stdout.getvalue()
            self.assertIn('--- 10 parole più frequenti ---', output)
            self.assertIn('test', output)
            self.assertIn('python', output)
            self.assertIn('Numero totale di parole:', output)

    def test_wordstats_total_words(self):
        """Test verifica numero totale parole nel file sample."""
        with patch('sys.stdout', new=MagicMock()) as mock_stdout:
            wordstats('sample.txt')
            output = mock_stdout.getvalue()
            self.assertIn('Numero totale di parole: 32', output)

if __name__ == '__main__':
    unittest.main()
