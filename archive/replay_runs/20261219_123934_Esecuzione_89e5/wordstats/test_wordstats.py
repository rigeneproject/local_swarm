import unittest
import os
import sys
from collections import Counter

# Aggiungi la cartella wordstats al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_count_words

class TestWordStats(unittest.TestCase):
    def setUp(self):
        """Crea un file di test temporaneo"""
        self.test_file = 'test_sample.txt'
        self.test_content = """
        Hello world! This is a test. Hello again, world. Testing, testing, one two three.
        This is just a simple test. The quick brown fox jumps over the lazy dog.
        Hello world, hello everyone. Testing, testing, testing.
        """
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)

    def tearDown(self):
        """Elimina il file di test dopo ogni test"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_read_and_count_words(self):
        """Verifica la correttezza del conteggio delle parole"""
        top_words, total_words = read_and_count_words(self.test_file)

        # Verifica che il numero totale di parole sia corretto
        expected_total = 29  # Calcolato manualmente
        self.assertEqual(total_words, expected_total,
                        f"Numero totale di parole errato: {total_words} invece di {expected_total}")

        # Verifica che le parole più frequenti siano corrette
        expected_top = [
            ('testing', 5),
            ('hello', 4),
            ('world', 3),
            ('this', 2),
            ('is', 2),
            ('a', 2),
            ('simple', 1),
            ('test', 1),
            ('just', 1),
            ('one', 1)
        ]

        for i, (word, count) in enumerate(expected_top):
            if i < len(top_words):
                self.assertEqual(top_words[i][0], word,
                               f"Parola {i+1} non corretta: '{top_words[i][0]}' invece di '{word}'")
                self.assertEqual(top_words[i][1], count,
                               f"Frequenza della parola '{word}' non corretta: {top_words[i][1]} invece di {count}")

    def test_case_insensitivity(self):
        """Verifica che il conteggio sia case-insensitive"""
        test_file = 'case_test.txt'
        content = "Hello hello HELLO world WORLD"
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(content)

        top_words, total_words = read_and_count_words(test_file)

        self.assertEqual(total_words, 4)
        self.assertEqual(top_words[0][0], 'hello')
        self.assertEqual(top_words[0][1], 3)
        self.assertEqual(top_words[1][0], 'world')
        self.assertEqual(top_words[1][1], 2)

        if os.path.exists(test_file):
            os.remove(test_file)

    def test_punctuation_removal(self):
        """Verifica che la punteggiatura venga rimossa"""
        test_file = 'punct_test.txt'
        content = "Hello, world! This is a test. Test, test, test."
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(content)

        top_words, total_words = read_and_count_words(test_file)

        self.assertEqual(total_words, 8)
        self.assertEqual(top_words[0][0], 'test')
        self.assertEqual(top_words[0][1], 4)

        if os.path.exists(test_file):
            os.remove(test_file)

    def test_empty_file(self):
        """Verifica la gestione di un file vuoto"""
        test_file = 'empty_test.txt'
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write("")

        top_words, total_words = read_and_count_words(test_file)

        self.assertEqual(total_words, 0)
        self.assertEqual(len(top_words), 0)

        if os.path.exists(test_file):
            os.remove(test_file)

    def test_file_not_found(self):
        """Verifica la gestione di file inesistente"""
        top_words, total_words = read_and_count_words('nonexistent.txt')

        self.assertEqual(total_words, 0)
        self.assertEqual(len(top_words), 0)

    def test_print_functionality(self):
        """Verifica che la funzione restituisca i dati corretti per la stampa"""
        test_file = 'print_test.txt'
        content = "One two three one two"
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(content)

        top_words, total_words = read_and_count_words(test_file)

        # Verifica che i dati restituiti siano corretti
        self.assertEqual(total_words, 6)
        self.assertEqual(top_words[0], ('one', 2))
        self.assertEqual(top_words[1], ('two', 2))
        self.assertEqual(top_words[2], ('three', 1))

        if os.path.exists(test_file):
            os.remove(test_file)

if __name__ == '__main__':
    unittest.main()
