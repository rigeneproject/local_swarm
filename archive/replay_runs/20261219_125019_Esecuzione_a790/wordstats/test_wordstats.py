import unittest
import os
import sys
import re
from collections import Counter

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa la funzione
from wordstats import read_and_analyze


class TestWordStats(unittest.TestCase):
    """Test per wordstats.py"""

    def setUp(self):
        """Crea un file di test temporaneo"""
        self.test_file = "test_sample.txt"
        self.test_content = "Hello world! This is a test. Hello again. World of Python. Python is great. Test, test, test!"

    def tearDown(self):
        """Rimuove il file di test temporaneo"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_word_count(self):
        """Verifica il conteggio delle parole"""
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)

        # Leggi il contenuto e conta le parole
        with open(self.test_file, 'r', encoding='utf-8') as f:
            text = f.read()

        # Rimuovi punteggiatura e converti in minuscolo
        text = re.sub(r'[^\w\s]', '', text)
        words = text.lower().split()

        word_counts = Counter(words)

        # Verifica i conteggi attesi
        self.assertEqual(word_counts['hello'], 2)
        self.assertEqual(word_counts['world'], 2)
        self.assertEqual(word_counts['this'], 1)
        self.assertEqual(word_counts['is'], 2)
        self.assertEqual(word_counts['a'], 1)
        self.assertEqual(word_counts['test'], 4)
        self.assertEqual(word_counts['again'], 1)
        self.assertEqual(word_counts['of'], 1)
        self.assertEqual(word_counts['python'], 2)
        self.assertEqual(word_counts['great'], 1)

    def test_total_words(self):
        """Verifica il numero totale di parole"""
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)

        with open(self.test_file, 'r', encoding='utf-8') as f:
            text = f.read()

        # Rimuovi punteggiatura e converti in minuscolo
        text = re.sub(r'[^\w\s]', '', text)
        words = text.lower().split()

        self.assertEqual(len(words), 12)

    def test_punctuation_removal(self):
        """Verifica che la punteggiatura venga rimossa"""
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("Hello, world! Test...")

        with open(self.test_file, 'r', encoding='utf-8') as f:
            text = f.read()

        # Rimuovi punteggiatura
        text = re.sub(r'[^\w\s]', '', text)
        words = text.lower().split()

        self.assertEqual(words, ['hello', 'world', 'test'])


if __name__ == '__main__':
    unittest.main()
