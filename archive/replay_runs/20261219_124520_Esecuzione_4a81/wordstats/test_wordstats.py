import unittest
import os
import sys
import tempfile
import shutil

# Aggiungi la cartella wordstats al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words, print_top_words, print_total_words, wordstats


class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Crea un file temporaneo di test."""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, "test.txt")
        
        # Test content: duplicate words, punctuation, different cases
        self.test_content = """Hello world! This is a test. This test is simple. Hello again, world. Testing, testing, one two three.
        """
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)
    
    def tearDown(self):
        """Rimuove il file temporaneo."""
        shutil.rmtree(self.test_dir)
    
    def test_count_words(self):
        """Testa la correttezza del conteggio delle parole."""
        word_counts = count_words(self.test_file)
        
        # Verifica che le parole siano state contate correttamente
        self.assertIn('hello', word_counts)
        self.assertIn('world', word_counts)
        self.assertIn('this', word_counts)
        self.assertIn('test', word_counts)
        
        # Verifica le frequenze
        self.assertEqual(word_counts['hello'], 2)
        self.assertEqual(word_counts['world'], 2)
        self.assertEqual(word_counts['this'], 2)
        self.assertEqual(word_counts['test'], 2)
        self.assertEqual(word_counts['is'], 2)
        self.assertEqual(word_counts['simple'], 1)
        self.assertEqual(word_counts['again'], 1)
        self.assertEqual(word_counts['testing'], 2)
        self.assertEqual(word_counts['one'], 1)
        self.assertEqual(word_counts['two'], 1)
        self.assertEqual(word_counts['three'], 1)
    
    def test_case_insensitive(self):
        """Testa che il conteggio sia case-insensitive."""
        # Scrivi con lettere maiuscole
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("HELLO WORLD. hello world.")
        
        word_counts = count_words(self.test_file)
        
        # Verifica che le parole siano state unite (case-insensitive)
        self.assertEqual(word_counts['hello'], 2)
        self.assertEqual(word_counts['world'], 2)
    
    def test_punctuation_removal(self):
        """Testa che la punteggiatura venga rimossa."""
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("word1, word2! word3? word4; word5.")
        
        word_counts = count_words(self.test_file)
        
        # Verifica che la punteggiatura sia stata rimossa
        self.assertIn('word1', word_counts)
        self.assertIn('word2', word_counts)
        self.assertIn('word3', word_counts)
        self.assertIn('word4', word_counts)
        self.assertIn('word5', word_counts)
        
        # Verifica che non ci siano parole con punteggiatura
        self.assertNotIn('word1,', word_counts)
        self.assertNotIn('word2!', word_counts)
    
    def test_print_top_words(self):
        """Testa la funzione di stampa delle parole più frequenti."""
        import io
        import contextlib
        
        word_counts = count_words(self.test_file)
        
        # Cattura l'output
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_top_words(word_counts, n=3)
        
        result = output.getvalue()
        
        # Verifica che l'output contenga le informazioni richieste
        self.assertIn('Top', result)
        self.assertIn('3', result)
        self.assertIn('hello', result)
        self.assertIn('world', result)
        self.assertIn('this', result)
    
    def test_print_total_words(self):
        """Testa la funzione di stampa del numero totale di parole."""
        import io
        import contextlib
        
        word_counts = count_words(self.test_file)
        
        # Cattura l'output
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_total_words(word_counts)
        
        result = output.getvalue()
        
        # Verifica che l'output contenga il numero totale
        self.assertIn('Numero totale', result)
        self.assertIn('words', result.lower())
    
    def test_wordstats_function(self):
        """Testa la funzione principale wordstats."""
        import io
        import contextlib
        
        # Cattura l'output
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            wordstats(self.test_file)
        
        result = output.getvalue()
        
        # Verifica che l'output contenga le informazioni richieste
        self.assertIn('Top', result)
        self.assertIn('Numero totale', result)
    
    def test_file_not_found(self):
        """Testa la gestione del file non trovato."""
        import io
        import contextlib
        
        nonexistent_file = os.path.join(self.test_dir, "nonexistent.txt")
        
        # Cattura l'output
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            wordstats(nonexistent_file)
        
        result = output.getvalue()
        
        # Verifica che venga mostrato un errore
        self.assertIn('Errore', result)
        self.assertIn('nonexistent', result)
    
    def test_empty_file(self):
        """Testa la gestione di un file vuoto."""
        empty_file = os.path.join(self.test_dir, "empty.txt")
        with open(empty_file, 'w', encoding='utf-8') as f:
            f.write("")
        
        word_counts = count_words(empty_file)
        
        # Verifica che non ci siano parole
        self.assertEqual(len(word_counts), 0)
    
    def test_special_characters(self):
        """Testa la gestione di caratteri speciali."""
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("ciao! ciao? ciao; ciao.")
        
        word_counts = count_words(self.test_file)
        
        # Verifica che tutte le occorrenze siano state contate
        self.assertEqual(word_counts['ciao'], 4)


if __name__ == '__main__':
    unittest.main()
