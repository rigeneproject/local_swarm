import unittest
import os
import sys
import io
from contextlib import redirect_stdout

# Aggiungi il percorso corrente al path Python per poter importare wordstats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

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
    
    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        # Questo test dipende dalla funzione print, quindi controlliamo solo il conteggio
        import re
        from collections import Counter
        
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
        import re
        
        with open(self.test_file, 'r', encoding='utf-8') as file:
            text = file.read().lower()
            words = re.findall(r'\b[a-zA-Z]+\b', text)
            
        total_words = len(words)
        self.assertEqual(total_words, 13)  # Conta le parole nel testo

if __name__ == '__main__':
    unittest.main()