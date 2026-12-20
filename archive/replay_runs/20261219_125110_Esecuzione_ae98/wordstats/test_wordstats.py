import unittest
import os
import sys

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import the function directly from the module
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary test file
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains repeated words.\n")
            f.write("Words are used in this test.\n")
    
    def tearDown(self):
        # Remove the temporary file
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        # Run the function on our test file
        top_10, total = count_words(self.test_file)
        
        # Check that we get a list of tuples and total count
        self.assertIsInstance(top_10, list)
        self.assertIsInstance(total, int)
        
        # Check that there are no more than 10 items in the list
        self.assertLessEqual(len(top_10), 10)
        
        # Check that all items in the list are tuples of (word, count)
        for item in top_10:
            self.assertIsInstance(item, tuple)
            self.assertEqual(len(item), 2)
            self.assertIsInstance(item[0], str)
            self.assertIsInstance(item[1], int)
            
        # Check that total number of words is correct
        expected_total = 14  # Manually counted from the test file
        self.assertEqual(total, expected_total)
        
    def test_empty_file(self):
        # Test with an empty file
        with open('empty.txt', 'w') as f:
            pass
            
        top_10, total = count_words('empty.txt')
        self.assertEqual(total, 0)
        self.assertEqual(len(top_10), 0)
        
        os.remove('empty.txt')

    def test_single_word(self):
        # Test with a file containing only one word
        with open('single.txt', 'w') as f:
            f.write("hello")
            
        top_10, total = count_words('single.txt')
        self.assertEqual(total, 1)
        self.assertEqual(len(top_10), 1)
        self.assertEqual(top_10[0][0], "hello")
        self.assertEqual(top_10[0][1], 1)
        
        os.remove('single.txt')

if __name__ == '__main__':
    unittest.main()