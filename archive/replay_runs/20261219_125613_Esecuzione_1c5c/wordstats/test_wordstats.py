import unittest
import os
import sys
import re
from collections import Counter

# Aggiungi la cartella wordstats al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_analyze

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Crea un file di test temporaneo"""
        self.test_file = "test_sample.txt"
        self.test_content = "Hello world! This is a test. This test is simple. The world is big. Hello again, world."
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)
    
    def tearDown(self):
        """Rimuove il file di test dopo ogni test"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_read_and_analyze(self):
        """Testa la funzione read_and_analyze"""
        # Usa StringIO per simulare un file
        from io import StringIO
        import sys
        
        original_stdout = sys.stdout
        sys.stdout = captured_output = StringIO()
        
        read_and_analyze(self.test_file)
        
        sys.stdout = original_stdout
        
        output = captured_output.getvalue()
        
        # Verifica che il numero totale di parole sia corretto
        self.assertIn("Numero totale di parole:", output)
        
        # Verifica che le parole più frequenti siano presenti
        self.assertIn("hello", output.lower())
        self.assertIn("world", output.lower())
        self.assertIn("this", output.lower())
    
    def test_word_counting(self):
        """Testa il conteggio delle parole"""
        # Testa la logica di pulizia delle parole
        text = "Hello world! This is a test. This test is simple."
        text_clean = re.sub(r'[^\w\s]', '', text.lower())
        words = text_clean.split()
        
        # Verifica che le parole siano state contate correttamente
        self.assertEqual(len(words), 10)
        
        # Verifica che 'this' appaia 2 volte
        word_counts = Counter(words)
        self.assertEqual(word_counts['this'], 2)
        
        # Verifica che 'hello' appaia 2 volte
        self.assertEqual(word_counts['hello'], 2)
    
    def test_punctuation_removal(self):
        """Testa la rimozione della punteggiatura"""
        text = "Hello, world! This is a test."
        text_clean = re.sub(r'[^\w\s]', '', text.lower())
        words = text_clean.split()
        
        # Verifica che la punteggiatura sia stata rimossa
        self.assertNotIn(',', words)
        self.assertNotIn('!', words)
    
    def test_case_insensitivity(self):
        """Testa l'ignoranza delle maiuscole"""
        text = "Hello hello HELLO"
        text_clean = re.sub(r'[^\w\s]', '', text.lower())
        words = text_clean.split()
        
        # Verifica che tutte le parole siano state unite
        word_counts = Counter(words)
        self.assertEqual(word_counts['hello'], 3)
    
    def test_file_not_found(self):
        """Testa la gestione del file non trovato"""
        from io import StringIO
        import sys
        
        original_stdout = sys.stdout
        sys.stdout = captured_output = StringIO()
        
        read_and_analyze("nonexistent_file.txt")
        
        sys.stdout = original_stdout
        
        output = captured_output.getvalue()
        
        # Verifica che venga stampato un messaggio di errore
        self.assertIn("Errore", output)

if __name__ == '__main__':
    unittest.main()
