import unittest
import os
import sys
from collections import Counter

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(__file__))

from wordstats import count_words, get_word_stats, main

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        self.sample_file = 'sample.txt'
    
    def test_count_words(self):
        """Test del conteggio delle parole."""
        text = "Hello world! This is a test."
        words = count_words(text)
        self.assertEqual(words, ['hello', 'world', 'this', 'is', 'a', 'test'])
    
    def test_count_words_ignore_case(self):
        """Test che ignora maiuscole."""
        text = "Hello HELLO hello"
        words = count_words(text)
        self.assertEqual(words, ['hello', 'hello', 'hello'])
    
    def test_count_words_ignore_punctuation(self):
        """Test che ignora punteggiatura."""
        text = "Hello, world! This is a test."
        words = count_words(text)
        self.assertEqual(words, ['hello', 'world', 'this', 'is', 'a', 'test'])
    
    def test_get_word_stats(self):
        """Test della funzione get_word_stats."""
        top_words, total_words = get_word_stats(self.sample_file)
        
        # Verifica che il totale sia corretto
        self.assertEqual(total_words, 10)
        
        # Verifica che ci siano 10 parole nel top
        self.assertEqual(len(top_words), 10)
        
        # Verifica che le parole siano in ordine di frequenza decrescente
        counts = [count for word, count in top_words]
        self.assertEqual(counts, sorted(counts, reverse=True))
    
    def test_get_word_stats_empty_file(self):
        """Test con file vuoto."""
        empty_file = 'empty.txt'
        with open(empty_file, 'w', encoding='utf-8') as f:
            f.write('')
        
        top_words, total_words = get_word_stats(empty_file)
        
        self.assertEqual(total_words, 0)
        self.assertEqual(len(top_words), 0)
        
        # Pulizia
        os.remove(empty_file)
    
    def test_get_word_stats_special_chars(self):
        """Test con caratteri speciali."""
        special_file = 'special.txt'
        with open(special_file, 'w', encoding='utf-8') as f:
            f.write("Ciao! Ciao? Ciao... Ciao!")
        
        top_words, total_words = get_word_stats(special_file)
        
        self.assertEqual(total_words, 4)
        self.assertEqual(len(top_words), 1)
        self.assertEqual(top_words[0], ('ciao', 4))
        
        # Pulizia
        os.remove(special_file)
    
    def test_main_function(self):
        """Test della funzione main."""
        # Non possiamo testare l'output diretto, ma possiamo verificare che non sollevi eccezioni
        # con un file valido
        try:
            main()
        except SystemExit:
            pass  # main() chiama sys.exit, che è normale
    
    def test_file_not_exists(self):
        """Test con file inesistente."""
        with self.assertRaises(FileNotFoundError):
            get_word_stats('nonexistent.txt')

if __name__ == '__main__':
    unittest.main()
