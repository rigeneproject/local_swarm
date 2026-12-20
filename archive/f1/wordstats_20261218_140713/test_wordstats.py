import unittest
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Create a test file for each test
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Words are important.\n")
            f.write("The quick brown fox jumps over the lazy dog. The dog was sleeping.\n")
    
    def tearDown(self):
        # Remove the test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words_basic(self):
        """Test basic word counting functionality"""
        most_common, total_words = count_words(self.test_file)
        
        self.assertIsNotNone(most_common)
        self.assertEqual(total_words, 22)  # Total words in the test file
        
        # Check that 'the' is one of the most common words
        word_freq = {word: freq for word, freq in most_common}
        self.assertIn('the', word_freq)
        self.assertEqual(word_freq['the'], 3)
    
    def test_count_words_empty_file(self):
        """Test with empty file"""
        empty_file = "empty.txt"
        with open(empty_file, 'w') as f:
            f.write("")
        
        most_common, total_words = count_words(empty_file)
        
        self.assertEqual(total_words, 0)
        self.assertEqual(len(most_common), 0)
        
        os.remove(empty_file)
    
    def test_count_words_single_word(self):
        """Test with file containing only one word repeated"""
        single_word_file = "single.txt"
        with open(single_word_file, 'w') as f:
            f.write("hello hello hello hello hello")
        
        most_common, total_words = count_words(single_word_file)
        
        self.assertEqual(total_words, 5)
        self.assertEqual(len(most_common), 1)
        self.assertEqual(most_common[0][0], 'hello')
        self.assertEqual(most_common[0][1], 5)
        
        os.remove(single_word_file)
    
    def test_count_words_case_insensitive(self):
        """Test that counting is case insensitive"""
        case_file = "case_test.txt"
        with open(case_file, 'w') as f:
            f.write("Hello HELLO hello HeLLo")
        
        most_common, total_words = count_words(case_file)
        
        self.assertEqual(total_words, 4)
        self.assertEqual(len(most_common), 1)
        self.assertEqual(most_common[0][0], 'hello')
        self.assertEqual(most_common[0][1], 4)
        
        os.remove(case_file)
    
    def test_count_words_punctuation(self):
        """Test that punctuation is handled correctly"""
        punct_file = "punct_test.txt"
        with open(punct_file, 'w') as f:
            f.write("Hello, world! How are you? Hello world.")
        
        most_common, total_words = count_words(punct_file)
        
        self.assertEqual(total_words, 7)
        word_freq = {word: freq for word, freq in most_common}
        self.assertIn('hello', word_freq)
        self.assertIn('world', word_freq)
        self.assertEqual(word_freq['hello'], 2)
        self.assertEqual(word_freq['world'], 2)
        
        os.remove(punct_file)

if __name__ == '__main__':
    unittest.main()