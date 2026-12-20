import unittest
import os
import sys
import io
from contextlib import redirect_stdout

# Add the current directory to the path so we can import wordstats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import the function directly from the module
from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Creiamo un file temporaneo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Test, test, and more tests!\n")
    
    def tearDown(self):
        # Rimuoviamo il file temporaneo dopo i test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Test that the function processes the file correctly
        # We'll capture stdout to verify the output
        f = io.StringIO()
        with redirect_stdout(f):
            count_words(self.test_file)
        output = f.getvalue()
        
        # Check that output contains expected elements
        self.assertIn("Total words:", output)
        self.assertIn("Top 10 most frequent words:", output)
        
        # Verify specific word counts for our test file
        self.assertIn("test: 4", output)  # "test" should appear 4 times
        self.assertIn("is: 2", output)    # "is" should appear 2 times

if __name__ == '__main__':
    unittest.main()