import unittest
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def test_count_words(self):
        # Creare un file temporaneo per il test
        with open('temp_test.txt', 'w') as f:
            f.write("This is a sample text. This text contains some sample words.")
        
        # Redirect stdout to capture print output
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            count_words('temp_test.txt')
        output = f.getvalue()
        
        # Verificare che il numero totale di parole sia corretto (il conteggio effettivo è 11)
        self.assertIn("Numero totale di parole: 11", output)
        
        # Verificare che le parole più frequenti siano corrette
        self.assertIn("sample: 2", output)
        self.assertIn("text: 2", output)
        
        # Pulire il file temporaneo
        os.remove('temp_test.txt')

if __name__ == '__main__':
    unittest.main()