import unittest
import sys
import os
from collections import Counter

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(__file__))

from wordstats import read_file, process_text, count_words, get_top_words


class TestWordStats(unittest.TestCase):
    """Test per il modulo wordstats."""

    def test_read_file(self):
        """Test che read_file legga correttamente un file."""
        filename = "sample.txt"
        content = read_file(filename)
        self.assertIsInstance(content, str)
        self.assertIn("Hello", content)

    def test_process_text(self):
        """Test che process_text rimuova maiuscole e punteggiatura."""
        text = "Hello, World! This is a TEST."
        processed = process_text(text)
        self.assertEqual(processed, "hello world this is a test")

    def test_process_text_multiple_punctuation(self):
        """Test che process_text gestisca più punteggiature."""
        text = "Test... Test, test? TEST!"
        processed = process_text(text)
        self.assertEqual(processed, "test test test test")

    def test_count_words(self):
        """Test che count_words conti le parole correttamente."""
        text = "hello world hello"
        count = count_words(text)
        self.assertEqual(count, 3)

    def test_count_words_empty(self):
        """Test che count_words gestisca testo vuoto."""
        text = ""
        count = count_words(text)
        self.assertEqual(count, 0)

    def test_get_top_words(self):
        """Test che get_top_words restituisca le parole più frequenti."""
        text = "hello world hello python python python"
        top_words = get_top_words(text, n=3)
        self.assertEqual(len(top_words), 3)
        self.assertEqual(top_words[0], ('python', 3))
        self.assertEqual(top_words[1], ('hello', 2))
        self.assertEqual(top_words[2], ('world', 1))

    def test_get_top_words_all_same(self):
        """Test che get_top_words gestisca parole tutte uguali."""
        text = "test test test test"
        top_words = get_top_words(text, n=5)
        self.assertEqual(len(top_words), 4)
        for word, count in top_words:
            self.assertEqual(word, 'test')
            self.assertEqual(count, 4)

    def test_get_top_words_empty(self):
        """Test che get_top_words gestisca testo vuoto."""
        text = ""
        top_words = get_top_words(text, n=10)
        self.assertEqual(len(top_words), 0)

    def test_integration_sample_file(self):
        """Test di integrazione con il file sample.txt."""
        filename = "sample.txt"
        text = read_file(filename)
        processed_text = process_text(text)
        total_words = count_words(processed_text)
        top_words = get_top_words(processed_text, n=10)

        self.assertGreater(total_words, 0)
        self.assertIsInstance(top_words, list)
        self.assertLessEqual(len(top_words), 10)

        # Verifica che le parole siano in minuscolo
        for word, _ in top_words:
            self.assertEqual(word, word.lower())

    def test_main_functionality(self):
        """Test che la funzionalità principale funzioni correttamente."""
        filename = "sample.txt"

        # Simula l'esecuzione principale
        text = read_file(filename)
        processed_text = process_text(text)
        total_words = count_words(processed_text)
        top_words = get_top_words(processed_text)

        # Verifica che i risultati siano coerenti
        self.assertGreater(total_words, 0)
        self.assertIsInstance(top_words, list)

        # Verifica che le frequenze siano coerenti
        word_counts = Counter(processed_text.split())
        for word, count in top_words:
            self.assertEqual(count, word_counts[word])


if __name__ == "__main__":
    unittest.main()