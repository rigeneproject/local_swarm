import unittest
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wordstats import word_stats

class TestWordStats(unittest.TestCase):
    def setUp(self):
        # Crea un file di test temporaneo
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("hello world hello test world hello")
    
    def tearDown(self):
        # Rimuove il file di test dopo l'esecuzione
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_stats(self):
        # Verifica che le parole siano conteggiate correttamente
        # Dovrebbe stampare:
        # hello: 3
        # world: 2
        # test: 1
        # (ma non possiamo controllare l'output standard direttamente)
        # Quindi verifichiamo che il file abbia le parole giuste
        import io
        import contextlib
        
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            word_stats(self.test_file)
        output = f.getvalue()
        
        # Verifica che le parole siano presenti nell'output
        self.assertIn("hello: 3", output)
        self.assertIn("world: 2", output)
        self.assertIn("test: 1", output)

if __name__ == '__main__':
    unittest.main()