import unittest
import os
from wordstats import count_words, print_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words.\nSome words are repeated, and some are unique.\nThe word 'this' appears multiple times, as does 'words'.\nWe will count how many times each word appears in this file.")
    
    def tearDown(self):
        # Rimuove il file di test dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        word_count = count_words(self.test_file)
        self.assertEqual(word_count['this'], 3)
        self.assertEqual(word_count['words'], 2)
        self.assertEqual(word_count['test'], 2)
        self.assertIn('file', word_count)
        self.assertIn('count', word_count)
        
    def test_print_word_stats(self):
        # Verifica che la funzione non sollevi eccezioni
        try:
            print_word_stats(self.test_file)
        except Exception as e:
            self.fail(f"print_word_stats raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()