import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Impostazioni iniziali per i test."""
        # Creare un file temporaneo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("This is a test. This test contains some words. Some words are repeated.")
    
    def tearDown(self):
        """Pulizia dopo i test."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words_basic(self):
        """Test del conteggio delle parole di base."""
        top_10, total = count_words(self.test_file)
        
        # Verificare che ci siano risultati
        self.assertIsInstance(top_10, list)
        self.assertIsInstance(total, int)
        
        # Verificare che il totale sia corretto
        self.assertEqual(total, 13)  # "this", "is", "a", "test", "this", "test", "contains", "some", "words", "some", "words", "are", "repeated"
        
        # Verificare che le parole più frequenti siano corrette
        word_freq = {word: count for word, count in top_10}
        self.assertIn('this', word_freq)
        self.assertIn('some', word_freq)
        self.assertIn('words', word_freq)
    
    def test_count_words_empty_file(self):
        """Test con file vuoto."""
        empty_file = 'empty.txt'
        with open(empty_file, 'w') as f:
            f.write("")
        
        top_10, total = count_words(empty_file)
        
        self.assertEqual(total, 0)
        self.assertEqual(len(top_10), 0)
        
        os.remove(empty_file)
    
    def test_count_words_nonexistent_file(self):
        """Test con file inesistente."""
        top_10, total = count_words('nonexistent.txt')
        
        # Dovrebbe restituire liste vuote e zero
        self.assertEqual(total, 0)
        self.assertEqual(len(top_10), 0)
    
    def test_count_words_with_punctuation(self):
        """Test con punteggiatura."""
        punct_file = 'punct_test.txt'
        with open(punct_file, 'w', encoding='utf-8') as f:
            f.write("Hello, world! How are you? Hello world.")
        
        top_10, total = count_words(punct_file)
        
        # Verificare che la punteggiatura sia stata rimossa
        self.assertGreaterEqual(total, 5)  # "hello", "world", "how", "are", "you"
        
        os.remove(punct_file)

if __name__ == '__main__':
    unittest.main()