import unittest
import sys
import os
from collections import Counter

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa la funzione
from wordstats import read_and_count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Crea un file di test temporaneo"""
        self.test_file = "test_sample.txt"
        self.test_content = """Hello world! This is a test. Hello again. World of Python. Test test test. This is a simple example."""
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)
    
    def tearDown(self):
        """Rimuove il file di test temporaneo"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        """Verifica il conteggio corretto delle parole"""
        word_counts, total_words = read_and_count_words(self.test_file)
        
        # Verifica che il conteggio totale sia corretto
        self.assertEqual(total_words, 16)
        
        # Verifica che 'hello' appaia 2 volte
        self.assertEqual(word_counts.get('hello'), 2)
        
        # Verifica che 'world' appaia 2 volte
        self.assertEqual(word_counts.get('world'), 2)
        
        # Verifica che 'test' appaia 4 volte
        self.assertEqual(word_counts.get('test'), 4)
    
    def test_case_insensitive(self):
        """Verifica che il conteggio sia case-insensitive"""
        word_counts, total_words = read_and_count_words(self.test_file)
        
        # Verifica che 'this' e 'this' (differente maiuscolo) siano contati insieme
        self.assertEqual(word_counts.get('this'), 2)
        
        # Verifica che 'python' sia presente
        self.assertEqual(word_counts.get('python'), 1)
    
    def test_punctuation_removal(self):
        """Verifica che la punteggiatura venga rimossa"""
        word_counts, total_words = read_and_count_words(self.test_file)
        
        # Verifica che le parole non contengano punteggiatura
        for word in word_counts.keys():
            self.assertFalse(any(c in word for c in '.,!'))
    
    def test_top_words(self):
        """Verifica che le 10 parole più frequenti siano corrette"""
        word_counts, total_words = read_and_count_words(self.test_file)
        
        # Verifica che ci siano 10 parole nel top
        top_words = word_counts.most_common(10)
        self.assertEqual(len(top_words), 10)
        
        # Verifica che 'test' sia la più frequente
        self.assertEqual(top_words[0][0], 'test')
        self.assertEqual(top_words[0][1], 4)
    
    def test_file_not_found(self):
        """Verifica la gestione di file inesistente"""
        with self.assertRaises(FileNotFoundError):
            read_and_count_words("nonexistent_file.txt")
    
    def test_empty_file(self):
        """Verifica la gestione di file vuoto"""
        empty_file = "empty.txt"
        with open(empty_file, 'w', encoding='utf-8') as f:
            f.write("")
        
        word_counts, total_words = read_and_count_words(empty_file)
        
        self.assertEqual(total_words, 0)
        self.assertEqual(len(word_counts), 0)

if __name__ == '__main__':
    unittest.main()
