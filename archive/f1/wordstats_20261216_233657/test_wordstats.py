import unittest
from unittest.mock import mock_open, patch
from wordstats.wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    @patch('builtins.open', new_callable=mock_open, read_data="This is a test file. Test words for testing.")
    def test_count_words(self, mock_file):
        result = count_words('sample.txt')
        self.assertEqual(len(result), 9)
        self.assertIn('this', result)
        self.assertIn('test', result)

if __name__ == '__main__':
    unittest.main()