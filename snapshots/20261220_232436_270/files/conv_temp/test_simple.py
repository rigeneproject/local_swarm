import unittest
import sys
import os

# Aggiungi il percorso del file conv_temp.py al path di Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa le funzioni direttamente dal file conv_temp.py
import conv_temp

class TestConvTempSimple(unittest.TestCase):
    
    def test_basic_conversion(self):
        """Test della conversione base"""
        self.assertAlmostEqual(conv_temp.c_to_f(0), 32.0)
        self.assertAlmostEqual(conv_temp.c_to_f(100), 212.0)
        self.assertAlmostEqual(conv_temp.f_to_c(32), 0.0)
        self.assertAlmostEqual(conv_temp.f_to_c(212), 100.0)
        
    def test_converti_function(self):
        """Test della funzione principale di conversione"""
        # Test da Celsius a Fahrenheit
        self.assertAlmostEqual(conv_temp.converti(0, 'C', 'F'), 32.0)
        self.assertAlmostEqual(conv_temp.converti(100, 'C', 'F'), 212.0)
        
        # Test da Fahrenheit a Celsius
        self.assertAlmostEqual(conv_temp.converti(32, 'F', 'C'), 0.0)
        self.assertAlmostEqual(conv_temp.converti(212, 'F', 'C'), 100.0)

if __name__ == '__main__':
    unittest.main()