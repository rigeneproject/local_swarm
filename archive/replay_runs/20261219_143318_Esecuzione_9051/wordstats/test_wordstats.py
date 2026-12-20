import unittest
import os
from wordstats import count_words, print_word_stats

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo per i test
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test is simple.")
    
    def tearDown(self):
        # Rimuove il file di test dopo ogni test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_count_words(self):
        # Verifica che il conteggio delle parole sia corretto
        word_count, total_words = count_words(self.test_file)
        
        # Controlla che il numero totale di parole sia corretto
        self.assertEqual(total_words, 7)
        
        # Controlla che le parole siano state conteggiate correttamente
        self.assertIn('this', word_count)
        self.assertIn('is', word_count)
        self.assertIn('test', word_count)
        self.assertIn('simple', word_count)
        
        # Verifica il conteggio delle parole
        self.assertEqual(word_count['this'], 2)
        self.assertEqual(word_count['is'], 2)
        self.assertEqual(word_count['test'], 2)
        self.assertEqual(word_count['simple'], 1)

    def test_word_frequency(self):
        # Test per verificare che le parole siano conteggiate correttamente
        # Questo test verifica la funzione di stampa
        import io
        import sys
        
        # Cattura l'output della funzione
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        print_word_stats(self.test_file)
        
        # Ripristina stdout
        sys.stdout = sys.__stdout__
        
        output = captured_output.getvalue()
        
        # Verifica che l'output contenga le parole attese
        self.assertIn("Le 10 parole più frequenti:", output)
        self.assertIn("this: 2", output)
        self.assertIn("is: 2", output)
        self.assertIn("test: 2", output)
        self.assertIn("Numero totale di parole: 7", output)

if __name__ == '__main__':
    unittest.main()