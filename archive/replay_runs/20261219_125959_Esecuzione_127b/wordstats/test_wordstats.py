import unittest
import os
from wordstats import analyze_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary file for testing
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Some words are repeated.")
    
    def tearDown(self):
        # Remove the temporary file after testing
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_frequency(self):
        # Since we're printing, we'll capture stdout to check output
        import io
        import sys
        
        # Capture stdout
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        # Run the function
        analyze_words(self.test_file)
        
        # Restore stdout
        sys.stdout = sys.__stdout__
        
        # Get the output
        output = captured_output.getvalue()
        
        # Check that output contains expected words and counts
        self.assertIn("this: 2", output)
        self.assertIn("words: 2", output)
        self.assertIn("test: 2", output)
        self.assertIn("Total words:", output)

if __name__ == '__main__':
    unittest.main()