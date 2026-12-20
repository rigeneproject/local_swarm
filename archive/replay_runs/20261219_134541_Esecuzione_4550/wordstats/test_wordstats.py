import unittest
import os
import sys
import re
from collections import Counter
from unittest.mock import patch
from io import StringIO

# Aggiungi il percorso del file wordstats.py al path Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import analyze_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo temporaneo
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
    
    def tearDown(self):
        # Rimuovi il file di testo temporaneo
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    @patch('sys.stdout', new_callable=StringIO)
    def test_analyze_word_stats(self, mock_stdout):
        # Esegui la funzione
        analyze_word_stats(self.test_file)
        
        # Ottieni l'output
        output = mock_stdout.getvalue()
        
        # Verifica che il numero totale di parole sia corretto
        self.assertIn("Numero totale di parole: 8", output)
        
        # Verifica che le parole più frequenti siano presenti
        self.assertIn("this: 2", output)
        self.assertIn("test: 2", output)
    
    def test_word_count(self):
        # Testa il conteggio delle parole
        with open(self.test_file, 'r') as f:
            content = f.read()
        
        # Conta le parole manualmente per verifica
        words = [word.lower() for word in re.findall(r'\b[a-zA-Z]+\b', content)]
        word_count = Counter(words)
        
        # Verifica che il conteggio sia corretto
        self.assertEqual(word_count['this'], 2)
        self.assertEqual(word_count['test'], 2)

if __name__ == '__main__':
    unittest.main()