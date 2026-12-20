import unittest
import os
from wordstats import count_words, get_top_words, print_word_stats

class TestWordStats(unittest.TestCase):
    def setUp(self):
        self.sample_file = "sample.txt"
        self.test_content = "Hello world! Hello Python. Python is great. World is amazing. Python, hello again."
        
        with open(self.sample_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)
    
    def tearDown(self):
        if os.path.exists(self.sample_file):
            os.remove(self.sample_file)
    
    def test_count_words(self):
        """Test del conteggio delle parole."""
        words = count_words(self.sample_file)
        
        self.assertIsInstance(words, list)
        self.assertEqual(len(words), 9)
        
        # Verifica che le parole siano in minuscolo
        self.assertTrue(all(word.islower() for word in words))
        
        # Verifica che non ci siano punteggiature
        self.assertTrue(all(word.isalpha() or word.isdigit() for word in words))
    
    def test_get_top_words(self):
        """Test delle parole più frequenti."""
        top_words = get_top_words(self.sample_file, n=3)
        
        self.assertIsInstance(top_words, list)
        self.assertEqual(len(top_words), 3)
        
        # Verifica che le parole siano in ordine di frequenza decrescente
        for i in range(len(top_words) - 1):
            self.assertGreaterEqual(top_words[i][1], top_words[i+1][1])
        
        # Verifica che Python sia la parola più frequente
        self.assertEqual(top_words[0][0], "python")
        self.assertEqual(top_words[0][1], 3)
    
    def test_print_word_stats(self):
        """Test della funzione di stampa."""
        import io
        import sys
        
        # Cattura l'output standard
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        print_word_stats(self.sample_file)
        
        # Ripristina l'output standard
        sys.stdout = sys.__stdout__
        
        output = captured_output.getvalue()
        
        # Verifica che l'output contenga le informazioni richieste
        self.assertIn("Numero totale di parole", output)
        self.assertIn("10 parole più frequenti", output)
        self.assertIn("python", output)
        self.assertIn("3", output)
    
    def test_total_word_count(self):
        """Test del numero totale di parole."""
        words = count_words(self.sample_file)
        total_words = len(words)
        
        self.assertEqual(total_words, 9)
    
    def test_case_insensitive(self):
        """Test che il conteggio sia case-insensitive."""
        # Aggiungi parole con maiuscole diverse
        with open(self.sample_file, 'a', encoding='utf-8') as f:
            f.write("HELLO PYTHON PYTHON")
        
        words = count_words(self.sample_file)
        
        # Verifica che 'hello' e 'python' siano contati correttamente
        self.assertEqual(words.count("hello"), 3)
        self.assertEqual(words.count("python"), 5)

if __name__ == "__main__":
    unittest.main(verbosity=2)
