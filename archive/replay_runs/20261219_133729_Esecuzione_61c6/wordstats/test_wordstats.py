import unittest
import sys
import os
from collections import Counter

# Aggiungi la cartella wordstats al path per importare wordstats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_count_words


class TestWordStats(unittest.TestCase):
    def setUp(self):
        self.sample_text = "Hello world! This is a test. Hello again. Testing, testing, one two three. World of Python programming."
        self.sample_file = "sample.txt"

        # Scrivi il file di prova
        with open(self.sample_file, 'w', encoding='utf-8') as f:
            f.write(self.sample_text)

    def tearDown(self):
        # Rimuovi il file di prova dopo i test
        if os.path.exists(self.sample_file):
            os.remove(self.sample_file)

    def test_read_and_count_words(self):
        """Testa la lettura e il conteggio delle parole"""
        word_counts, total_words = read_and_count_words(self.sample_file)

        self.assertIsNotNone(word_counts)
        self.assertIsInstance(word_counts, Counter)
        self.assertIsInstance(total_words, int)

        # Verifica che il conteggio totale sia corretto
        expected_total = 13  # hello(2), world(2), this(1), is(1), a(1), test(1), again(1), testing(2), one(1), two(1), three(1), of(1), python(1), programming(1)
        self.assertEqual(total_words, expected_total)

        # Verifica che le parole più frequenti siano corrette
        expected_top = [
            ('hello', 2),
            ('world', 2),
            ('testing', 2),
            ('this', 1),
            ('is', 1),
            ('a', 1),
            ('test', 1),
            ('again', 1),
            ('one', 1),
            ('two', 1)
        ]

        top_10 = word_counts.most_common(10)
        self.assertEqual(top_10, expected_top)

    def test_case_insensitivity(self):
        """Testa che il conteggio sia case-insensitive"""
        # Scrivi un testo con maiuscole diverse
        mixed_case_text = "Hello HELLO hello. World WORLD world."
        with open(self.sample_file, 'w', encoding='utf-8') as f:
            f.write(mixed_case_text)

        word_counts, total_words = read_and_count_words(self.sample_file)

        # Tutte le occorrenze di 'hello' dovrebbero essere contate insieme
        self.assertEqual(word_counts['hello'], 3)
        self.assertEqual(word_counts['world'], 3)
        self.assertEqual(total_words, 6)

    def test_punctuation_removal(self):
        """Testa che la punteggiatura venga rimossa"""
        text_with_punctuation = "Hello, world! This-is a test. Testing, testing, one two three."
        with open(self.sample_file, 'w', encoding='utf-8') as f:
            f.write(text_with_punctuation)

        word_counts, total_words = read_and_count_words(self.sample_file)

        # Verifica che le parole siano separate correttamente
        self.assertIn('hello', word_counts)
        self.assertIn('world', word_counts)
        self.assertIn('this', word_counts)
        self.assertIn('is', word_counts)
        self.assertIn('a', word_counts)
        self.assertIn('test', word_counts)
        self.assertIn('testing', word_counts)
        self.assertIn('one', word_counts)
        self.assertIn('two', word_counts)
        self.assertIn('three', word_counts)

        # Verifica che le parole con trattino siano separate
        self.assertIn('this', word_counts)
        self.assertIn('is', word_counts)

        self.assertEqual(total_words, 10)

    def test_nonexistent_file(self):
        """Testa la gestione di file non esistenti"""
        word_counts, total_words = read_and_count_words("nonexistent.txt")

        self.assertIsNone(word_counts)
        self.assertEqual(total_words, 0)


if __name__ == '__main__':
    unittest.main()
