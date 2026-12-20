import unittest
import os
import sys
import tempfile
import shutil

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_count_words

class TestWordStats(unittest.TestCase):
    """Test per il modulo wordstats"""

    def setUp(self):
        """Crea un file temporaneo per i test"""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, 'test.txt')

    def tearDown(self):
        """Rimuove il file temporaneo e la cartella"""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_read_and_count_words(self):
        """Test della funzione read_and_count_words"""
        # Crea un file di testo di prova
        test_content = "Ciao mondo! Ciao Python. Ciao mondo."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)

        # Chiama la funzione
        word_counts, top_words = read_and_count_words(self.test_file)

        # Verifica che word_counts sia un Counter
        self.assertIsInstance(word_counts, dict)

        # Verifica che 'ciao' appaia 3 volte
        self.assertEqual(word_counts.get('ciao'), 3)

        # Verifica che 'mondo' appaia 2 volte
        self.assertEqual(word_counts.get('mondo'), 2)

        # Verifica che 'python' appaia 1 volta
        self.assertEqual(word_counts.get('python'), 1)

        # Verifica che top_words contenga le 3 parole più frequenti
        self.assertEqual(len(top_words), 3)
        self.assertEqual(top_words[0], ('ciao', 3))
        self.assertEqual(top_words[1], ('mondo', 2))
        self.assertEqual(top_words[2], ('python', 1))

    def test_read_and_count_words_with_punctuation(self):
        """Test che la punteggiatura venga ignorata"""
        test_content = "Hello, world! Hello... world?"
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)

        word_counts, top_words = read_and_count_words(self.test_file)

        # Verifica che la punteggiatura venga rimossa
        self.assertEqual(word_counts.get('hello'), 2)
        self.assertEqual(word_counts.get('world'), 2)

    def test_read_and_count_words_case_insensitive(self):
        """Test che il conteggio sia case-insensitive"""
        test_content = "Hello hello HELLO"
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)

        word_counts, top_words = read_and_count_words(self.test_file)

        # Verifica che il conteggio sia case-insensitive
        self.assertEqual(word_counts.get('hello'), 3)

    def test_read_and_count_words_total_words(self):
        """Test del conteggio totale delle parole"""
        test_content = "Ciao mondo. Ciao Python."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)

        word_counts, top_words = read_and_count_words(self.test_file)

        # Verifica il numero totale di parole
        total_words = sum(word_counts.values())
        self.assertEqual(total_words, 4)

    def test_read_and_count_words_empty_file(self):
        """Test con file vuoto"""
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("")

        word_counts, top_words = read_and_count_words(self.test_file)

        # Verifica che il conteggio sia vuoto
        self.assertEqual(len(word_counts), 0)
        self.assertEqual(len(top_words), 0)

    def test_read_and_count_words_special_chars(self):
        """Test con caratteri speciali"""
        test_content = "Ciao! Ciao? Ciao."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)

        word_counts, top_words = read_and_count_words(self.test_file)

        # Verifica che solo 'ciao' sia presente
        self.assertEqual(word_counts.get('ciao'), 3)
        self.assertEqual(len(word_counts), 1)

if __name__ == '__main__':
    unittest.main()