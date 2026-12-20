import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import clean_text, word_count, top_words

class TestWordStats(unittest.TestCase):

    def test_clean_text(self):
        text = "Hello, World! How are you?"
        expected = "hello world how are you"
        result = clean_text(text)
        self.assertEqual(result, expected)

    def test_word_count(self):
        text = "This is a test. This is only a test."
        result = word_count(text)
        self.assertEqual(result, 10)

    def test_top_words(self):
        text = "the quick brown fox jumps over the lazy dog. The dog was sleeping."
        result = top_words(text, 3)
        expected = [('the', 3), ('dog', 2), ('quick', 1)]
        self.assertEqual(result, expected)

if __name__ == '__main__':
    unittest.main()