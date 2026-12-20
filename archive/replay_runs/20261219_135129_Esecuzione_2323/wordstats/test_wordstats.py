import unittest
import os
import tempfile
import shutil
from wordstats import read_and_count_words, print_top_words, print_total_words

class TestWordStats(unittest.TestCase):
    """Test per il modulo wordstats."""
    
    def setUp(self):
        """Crea un file temporaneo per i test."""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, 'test.txt')
        
        # Test content with various words
        self.test_content = """
        Hello world! This is a test. Hello again. World of Python. 
        Python is great. Test test test. Python programming is fun!
        """
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write(self.test_content)
    
    def tearDown(self):
        """Rimuove il file temporaneo dopo i test."""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_read_and_count_words(self):
        """Verifica la correttezza del conteggio delle parole."""
        word_counts = read_and_count_words(self.test_file)
        
        # Verifica che le parole siano state contate correttamente
        self.assertIn('hello', word_counts)
        self.assertEqual(word_counts['hello'], 2)
        
        self.assertIn('world', word_counts)
        self.assertEqual(word_counts['world'], 2)
        
        self.assertIn('python', word_counts)
        self.assertEqual(word_counts['python'], 3)
        
        self.assertIn('test', word_counts)
        self.assertEqual(word_counts['test'], 3)
        
        self.assertIn('this', word_counts)
        self.assertEqual(word_counts['this'], 1)
    
    def test_read_and_count_words_case_insensitive(self):
        """Verifica che il conteggio sia case-insensitive."""
        word_counts = read_and_count_words(self.test_file)
        
        # Verifica che 'Python' e 'python' siano stati contati insieme
        self.assertEqual(word_counts['python'], 3)
        self.assertNotIn('Python', word_counts)  # Maiuscolo non presente
    
    def test_read_and_count_words_punctuation(self):
        """Verifica che la punteggiatura venga ignorata."""
        word_counts = read_and_count_words(self.test_file)
        
        # Verifica che la punteggiatura non sia presente
        self.assertNotIn('!', word_counts)
        self.assertNotIn('.', word_counts)
        self.assertNotIn(',', word_counts)
    
    def test_read_and_count_words_empty_file(self):
        """Verifica la gestione di un file vuoto."""
        empty_file = os.path.join(self.test_dir, 'empty.txt')
        with open(empty_file, 'w', encoding='utf-8') as f:
            f.write('')
        
        word_counts = read_and_count_words(empty_file)
        
        self.assertEqual(len(word_counts), 0)
    
    def test_print_top_words(self):
        """Verifica la funzionalità di stampa delle top parole."""
        word_counts = read_and_count_words(self.test_file)
        
        # Non possiamo testare direttamente l'output, ma possiamo verificare
        # che la funzione non generi errori
        try:
            print_top_words(word_counts, n=3)
        except Exception as e:
            self.fail(f"print_top_words ha generato un errore: {e}")
    
    def test_print_total_words(self):
        """Verifica la funzionalità di stampa del totale."""
        word_counts = read_and_count_words(self.test_file)
        
        # Non possiamo testare direttamente l'output, ma possiamo verificare
        # che la funzione non generi errori
        try:
            print_total_words(word_counts)
        except Exception as e:
            self.fail(f"print_total_words ha generato un errore: {e}")
    
    def test_read_and_count_words_nonexistent_file(self):
        """Verifica la gestione di un file inesistente."""
        nonexistent_file = os.path.join(self.test_dir, 'nonexistent.txt')
        
        word_counts = read_and_count_words(nonexistent_file)
        
        # Dovrebbe restituire un Counter vuoto
        self.assertEqual(len(word_counts), 0)

if __name__ == '__main__':
    unittest.main()
