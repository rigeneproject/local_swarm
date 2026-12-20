import unittest
import os
from wordstats import count_words, print_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Simple test for word counting.\n")
    
    def tearDown(self):
        # Rimuove il file di test dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        word_count, total_words = count_words(self.test_file)
        
        # Verifica che il conteggio sia corretto
        self.assertEqual(total_words, 10)
        self.assertIn('this', word_count)
        self.assertIn('test', word_count)
        self.assertIn('simple', word_count)
    
    def test_print_word_stats(self):
        # Testa la funzione di stampa (verifica che non sollevi eccezioni)
        try:
            print_word_stats(self.test_file)
            # Se arriva qui, non ci sono eccezioni
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"print_word_stats raised an exception: {e}")

if __name__ == '__main__':
    unittest.main()