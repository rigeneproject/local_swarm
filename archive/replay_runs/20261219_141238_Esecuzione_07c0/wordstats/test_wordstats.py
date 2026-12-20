import unittest
import os
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Words are used in tests.")
    
    def tearDown(self):
        # Rimuove il file di test dopo ogni test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        word_counts, total_words = count_words(self.test_file)
        
        # Controlla che le parole siano state conteggiate correttamente
        self.assertEqual(word_counts['this'], 2)
        self.assertEqual(word_counts['test'], 3)
        self.assertEqual(word_counts['words'], 2)
        self.assertEqual(total_words, 12)
    
    def test_total_words(self):
        # Verifica il conteggio totale delle parole
        word_counts, total_words = count_words(self.test_file)
        self.assertEqual(total_words, 12)

if __name__ == '__main__':
    unittest.main()