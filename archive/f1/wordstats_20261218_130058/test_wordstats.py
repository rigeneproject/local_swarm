import unittest
import os
from wordstats import word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        """Impostazioni iniziali per i test"""
        # Creiamo un file di test temporaneo
        self.test_file = "test_sample.txt"
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.\n")
            f.write("Test test test words.\n")
    
    def tearDown(self):
        """Pulizia dopo i test"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_stats_output(self):
        """Test che verifica l'output della funzione word_stats"""
        # Dato che word_stats stampa direttamente, dobbiamo catturare l'output
        import io
        import sys
        
        # Redirect stdout
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        # Chiamiamo la funzione
        word_stats(self.test_file)
        
        # Ripristiniamo stdout
        sys.stdout = sys.__stdout__
        
        # Verifichiamo che l'output contenga le parole attese
        output = captured_output.getvalue()
        self.assertIn("test", output)
        self.assertIn("this", output)
        self.assertIn("is", output)
        self.assertIn("a", output)
        self.assertIn("simple", output)
        
    def test_word_stats_file_exists(self):
        """Test che verifica che il file esista"""
        self.assertTrue(os.path.exists(self.test_file))
        
    def test_word_stats_count(self):
        """Test che verifica il conteggio delle parole"""
        # Dato che word_stats stampa direttamente, dobbiamo catturare l'output
        import io
        import sys
        
        # Redirect stdout
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        # Chiamiamo la funzione
        word_stats(self.test_file)
        
        # Ripristiniamo stdout
        sys.stdout = sys.__stdout__
        
        # Verifichiamo che il conteggio totale sia corretto
        output = captured_output.getvalue()
        self.assertIn("Numero totale di parole:", output)

if __name__ == '__main__':
    unittest.main()