import unittest
import os
import sys
import tempfile
import shutil

# Aggiungi la cartella wordstats al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_file, process_text, get_top_words, main

class TestWordStats(unittest.TestCase):
    """Test per il modulo wordstats."""

    def setUp(self):
        """Crea un file temporaneo per i test."""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, "test.txt")
        self.sample_text = "Hello world! This is a test. Hello again, world. Test test test. Python is great. Great, great, great."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.sample_text)

    def tearDown(self):
        """Rimuove il file temporaneo dopo i test."""
        shutil.rmtree(self.test_dir)

    def test_read_file(self):
        """Test della funzione read_file."""
        content = read_file(self.test_file)
        self.assertEqual(content, self.sample_text)

    def test_process_text(self):
        """Test della funzione process_text."""
        words = process_text(self.sample_text)
        self.assertEqual(len(words), 15)
        self.assertIn('hello', words)
        self.assertIn('world', words)
        self.assertIn('test', words)
        self.assertIn('python', words)
        self.assertNotIn('world!', words)
        self.assertNotIn('Hello', words)

    def test_get_top_words(self):
        """Test della funzione get_top_words."""
        words = process_text(self.sample_text)
        top_words = get_top_words(words, n=5)

        # Verifica che restituisca le 5 parole più frequenti
        self.assertEqual(len(top_words), 5)
        self.assertEqual(top_words[0], ('great', 4))
        self.assertEqual(top_words[1], ('test', 3))
        self.assertEqual(top_words[2], ('hello', 2))
        self.assertEqual(top_words[3], ('world', 2))
        self.assertEqual(top_words[4], ('this', 1))

    def test_get_top_words_default(self):
        """Test get_top_words con n=10."""
        words = process_text(self.sample_text)
        top_words = get_top_words(words)

        # Con 15 parole totali, dovrebbero restituire 10 parole
        self.assertEqual(len(top_words), 10)

    def test_process_text_empty(self):
        """Test process_text con testo vuoto."""
        words = process_text("")
        self.assertEqual(len(words), 0)

    def test_process_text_no_punctuation(self):
        """Test process_text con testo senza punteggiatura."""
        text = "Hello world test"
        words = process_text(text)
        self.assertEqual(len(words), 3)
        self.assertIn('hello', words)

    def test_process_text_mixed_case(self):
        """Test process_text con maiuscole e minuscole miste."""
        text = "Hello HELLO hello"
        words = process_text(text)
        self.assertEqual(len(words), 3)
        self.assertEqual(words.count('hello'), 3)

    def test_process_text_multiple_punctuation(self):
        """Test process_text con più punteggiature."""
        text = "Hello, world! Test... test?"
        words = process_text(text)
        self.assertEqual(len(words), 3)
        self.assertIn('hello', words)
        self.assertIn('world', words)
        self.assertIn('test', words)

    def test_get_top_words_all_unique(self):
        """Test get_top_words con tutte parole uniche."""
        text = "one two three four five six seven eight nine ten"
        words = process_text(text)
        top_words = get_top_words(words, n=5)

        # Tutte le parole dovrebbero avere frequenza 1
        for word, count in top_words:
            self.assertEqual(count, 1)

    def test_get_top_words_single_word(self):
        """Test get_top_words con una sola parola."""
        text = "hello"
        words = process_text(text)
        top_words = get_top_words(words)

        self.assertEqual(len(top_words), 1)
        self.assertEqual(top_words[0], ('hello', 1))

    def test_get_top_words_zero_words(self):
        """Test get_top_words con zero parole."""
        words = []
        top_words = get_top_words(words)

        self.assertEqual(len(top_words), 0)

if __name__ == '__main__':
    unittest.main()
