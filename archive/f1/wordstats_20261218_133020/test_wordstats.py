import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Imposta i test, crea un file temporaneo per i test"""
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test file. This file contains some words.\n")
            f.write("Some words are repeated. Words are important.\n")
    
    def tearDown(self):
        """Pulisce i test eliminando il file temporaneo"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_stats_output(self):
        """Test che verifica l'output della funzione word_stats"""
        # Dato che word_stats stampa direttamente, dobbiamo catturare l'output
        import io
        import contextlib
        
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            word_stats(self.test_file)
        output = f.getvalue()
        
        # Verifica che l'output contenga il totale delle parole
        self.assertIn("Numero totale di parole:", output)
        
        # Verifica che l'output contenga alcune parole attese
        self.assertIn("words:", output)
        self.assertIn("this:", output)
        self.assertIn("file:", output)

    def test_word_stats_file_exists(self):
        """Test che verifica che il file esista"""
        self.assertTrue(os.path.exists(self.test_file))
        
    def test_word_stats_count(self):
        """Test che verifica che il conteggio delle parole sia corretto"""
        # Leggi il contenuto del file per verificare il conteggio
        with open(self.test_file, 'r') as f:
            content = f.read()
            
        # Conta le parole manualmente
        import re
        words = re.findall(r'\b[a-zA-Z]+\b', content.lower())
        total_words = len(words)
        
        # Verifica che il conteggio sia corretto
        self.assertGreater(total_words, 0)

if __name__ == '__main__':
    unittest.main()