import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

class TestWordStats(unittest.TestCase):
    
    def test_word_frequencies(self):
        # Esegui la funzione e cattura l'output
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            count_words('sample.txt')
        output = f.getvalue()
        
        # Verifica che le parole più frequenti siano corrette
        self.assertIn("the: 4", output)
        self.assertIn("file: 3", output)
        self.assertIn("testing: 3", output)
        self.assertIn("words: 3", output)
        self.assertIn("and: 3", output)
        
    def test_total_word_count(self):
        # Esegui la funzione e cattura l'output
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            count_words('sample.txt')
        output = f.getvalue()
        
        # Verifica che il conteggio totale delle parole sia corretto
        self.assertIn("Numero totale di parole: 56", output)

if __name__ == '__main__':
    unittest.main()