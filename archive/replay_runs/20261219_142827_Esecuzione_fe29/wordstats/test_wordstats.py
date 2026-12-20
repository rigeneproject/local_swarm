import unittest
import sys
import os
from io import StringIO

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_count_words, print_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Crea un file di test temporaneo"""
        self.test_file = "sample.txt"
        self.test_content = "Hello world! Hello Python. Python is great. World is amazing. Python, hello, world."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)
    
    def tearDown(self):
        """Rimuove il file di test"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_read_and_count_words(self):
        """Test del conteggio delle parole"""
        top_10, total = read_and_count_words(self.test_file)
        
        # Verifica il totale
        self.assertEqual(total, 9, "Il totale delle parole dovrebbe essere 9")
        
        # Verifica le 10 parole più frequenti
        self.assertEqual(len(top_10), 10, "Dovrebbero esserci 10 parole nel risultato")
        
        # Verifica le parole più frequenti
        self.assertEqual(top_10[0], ('python', 3), "Python dovrebbe essere la parola più frequente")
        self.assertEqual(top_10[1], ('hello', 2), "Hello dovrebbe essere la seconda parola più frequente")
        self.assertEqual(top_10[2], ('world', 2), "World dovrebbe essere la terza parola più frequente")
    
    def test_print_word_stats(self):
        """Test della funzione di stampa"""
        # Cattura l'output standard
        captured_output = StringIO()
        sys.stdout = captured_output
        
        print_word_stats(self.test_file)
        
        # Ripristina l'output standard
        sys.stdout = sys.__stdout__
        
        output = captured_output.getvalue()
        
        # Verifica che l'output contenga le informazioni richieste
        self.assertIn("Statistiche", output)
        self.assertIn("Totale parole:", output)
        self.assertIn("Top 10", output)
        self.assertIn("python", output)
        self.assertIn("hello", output)
        self.assertIn("world", output)
    
    def test_case_insensitivity(self):
        """Test che il conteggio sia case-insensitive"""
        # Crea un file con maiuscole e minuscole
        test_file = "test_case.txt"
        content = "Hello hello HELLO World world WORLD"
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        top_10, total = read_and_count_words(test_file)
        
        # Verifica che 'hello' sia contata come 3
        self.assertEqual(total, 6, "Il totale dovrebbe essere 6")
        
        # Verifica che le maiuscole siano convertite in minuscolo
        self.assertEqual(top_10[0], ('hello', 3), "Hello dovrebbe essere contata come 3")
        self.assertEqual(top_10[1], ('world', 2), "World dovrebbe essere contata come 2")
        
        # Rimuovi il file di test
        os.remove(test_file)
    
    def test_punctuation_removal(self):
        """Test che la punteggiatura venga rimossa"""
        test_file = "test_punctuation.txt"
        content = "Hello, world! Hello... Python? Python's great."
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        top_10, total = read_and_count_words(test_file)
        
        # Verifica che la punteggiatura sia stata rimossa
        self.assertEqual(total, 5, "La punteggiatura dovrebbe essere rimossa")
        self.assertEqual(top_10[0], ('hello', 2), "Hello dovrebbe essere 2")
        self.assertEqual(top_10[1], ('python', 2), "Python dovrebbe essere 2")
        
        # Rimuovi il file di test
        os.remove(test_file)

if __name__ == '__main__':
    unittest.main()
