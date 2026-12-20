import unittest
import os
import sys
import re
from collections import Counter

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo temporaneo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains repeated words.\n")
            f.write("Test words are used for testing purposes.\n")
    
    def tearDown(self):
        # Rimuove il file temporaneo dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count_logic(self):
        # Testa la logica di conteggio delle parole direttamente
        with open(self.test_file, 'r', encoding='utf-8') as file:
            text = file.read().lower()
            words = re.findall(r'\b[a-zA-Z]+\b', text)
            word_count = Counter(words)
            
        # Verifica che il conteggio sia corretto
        self.assertEqual(word_count['test'], 3)
        self.assertEqual(word_count['words'], 2)
        self.assertEqual(word_count['this'], 2)
        
    def test_total_words(self):
        # Verifica che il numero totale di parole sia corretto
        with open(self.test_file, 'r', encoding='utf-8') as file:
            text = file.read().lower()
            words = re.findall(r'\b[a-zA-Z]+\b', text)
            
        total_words = len(words)
        self.assertEqual(total_words, 13)  # Conta le parole nel testo

    def test_sample_file(self):
        # Testa che il file sample.txt esista e abbia contenuto
        try:
            with open('sample.txt', 'r', encoding='utf-8') as file:
                content = file.read()
                self.assertGreater(len(content), 0)
        except FileNotFoundError:
            self.fail("sample.txt non trovato")

if __name__ == '__main__':
    unittest.main()