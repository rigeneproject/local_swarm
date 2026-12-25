import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from somma import somma

class TestSomma(unittest.TestCase):
    
    def test_somma_positivi(self):
        """Test per la somma di due numeri positivi"""
        self.assertEqual(somma(2, 3), 5)
    
    def test_somma_negativo_positivo(self):
        """Test per la somma di un numero negativo e uno positivo"""
        self.assertEqual(somma(-1, 1), 0)

if __name__ == '__main__':
    unittest.main()