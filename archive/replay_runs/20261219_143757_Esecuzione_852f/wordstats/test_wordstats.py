import unittest
import sys
import os
from io import StringIO
from collections import Counter

# Aggiungi la cartella wordstats al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words, get_top_words, print_word_stats

class TestWordStats(unittest.TestCase):
    def test_count_words(self):
        text = "Hello world! This is a test."
        words = count_words(text)
        expected = ['hello', 'world', 'this', 'is', 'a', 'test']
        self.assertEqual(words, expected)

    def test_count_words_ignore_case(self):
        text = "Hello HELLO hello"
        words = count_words(text)
        expected = ['hello', 'hello', 'hello']
        self.assertEqual(words, expected)

    def test_count_words_ignore_punctuation(self):
        text = "Hello, world! This is a test."
        words = count_words(text)
        expected = ['hello', 'world', 'this', 'is', 'a', 'test']
        self.assertEqual(words, expected)

    def test_get_top_words(self):
        words = ['hello', 'world', 'this', 'is', 'a', 'test', 'hello', 'world']
        top = get_top_words(words, 3)
        expected = [('hello', 2), ('world', 2), ('this', 1)]
        self.assertEqual(top, expected)

    def test_print_word_stats(self):
        text = "Hello world! This is a test."
        captured_output = StringIO()
        sys.stdout = captured_output
        print_word_stats(text)
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()
        self.assertIn("Numero totale di parole:", output)
        self.assertIn("10 parole più frequenti:", output)
        self.assertIn("hello", output.lower())
        self.assertIn("world", output.lower())

    def test_print_word_stats_with_sample(self):
        sample_text = "Hello world! This is a test. This test is simple. The quick brown fox jumps over the lazy dog. Hello again, world."
        captured_output = StringIO()
        sys.stdout = captured_output
        print_word_stats(sample_text)
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()
        self.assertIn("Numero totale di parole:", output)
        self.assertIn("10 parole più frequenti:", output)
        self.assertIn("hello", output.lower())
        self.assertIn("world", output.lower())

    def test_total_words_count(self):
        text = "Hello world! This is a test."
        words = count_words(text)
        self.assertEqual(len(words), 6)

if __name__ == "__main__":
    unittest.main()
