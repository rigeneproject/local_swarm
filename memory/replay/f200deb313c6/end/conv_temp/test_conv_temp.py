import unittest
import sys
import os

# Aggiungi il percorso del file conv_temp.py al path di Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa le funzioni direttamente dal file conv_temp.py
import conv_temp

c_to_f = conv_temp.c_to_f
f_to_c = conv_temp.f_to_c
c_to_k = conv_temp.c_to_k
k_to_c = conv_temp.k_to_c
converti = conv_temp.converti

class TestConvTemp(unittest.TestCase):
    
    def test_c_to_f(self):
        """Test della conversione da Celsius a Fahrenheit"""
        self.assertAlmostEqual(c_to_f(0), 32.0)
        self.assertAlmostEqual(c_to_f(100), 212.0)
        self.assertAlmostEqual(c_to_f(-40), -40.0)
    
    def test_f_to_c(self):
        """Test della conversione da Fahrenheit a Celsius"""
        self.assertAlmostEqual(f_to_c(32), 0.0)
        self.assertAlmostEqual(f_to_c(212), 100.0)
        self.assertAlmostEqual(f_to_c(-40), -40.0)
    
    def test_c_to_k(self):
        """Test della conversione da Celsius a Kelvin"""
        self.assertAlmostEqual(c_to_k(0), 273.15)
        self.assertAlmostEqual(c_to_k(100), 373.15)
        self.assertAlmostEqual(c_to_k(-273.15), 0.0)
    
    def test_k_to_c(self):
        """Test della conversione da Kelvin a Celsius"""
        self.assertAlmostEqual(k_to_c(273.15), 0.0)
        self.assertAlmostEqual(k_to_c(373.15), 100.0)
        self.assertAlmostEqual(k_to_c(0.0), -273.15)
    
    def test_converti(self):
        """Test della funzione principale di conversione"""
        # Test da Celsius a Fahrenheit
        self.assertAlmostEqual(converti(0, 'C', 'F'), 32.0)
        self.assertAlmostEqual(converti(100, 'C', 'F'), 212.0)
        
        # Test da Fahrenheit a Celsius
        self.assertAlmostEqual(converti(32, 'F', 'C'), 0.0)
        self.assertAlmostEqual(converti(212, 'F', 'C'), 100.0)
        
        # Test da Celsius a Kelvin
        self.assertAlmostEqual(converti(0, 'C', 'K'), 273.15)
        self.assertAlmostEqual(converti(100, 'C', 'K'), 373.15)
        
        # Test da Kelvin a Celsius
        self.assertAlmostEqual(converti(273.15, 'K', 'C'), 0.0)
        self.assertAlmostEqual(converti(373.15, 'K', 'C'), 100.0)
        
        # Test conversione tra stesse unità
        self.assertAlmostEqual(converti(0, 'C', 'C'), 0.0)
        self.assertAlmostEqual(converti(32, 'F', 'F'), 32.0)
        self.assertAlmostEqual(converti(273.15, 'K', 'K'), 273.15)
    
    def test_converti_errori(self):
        """Test della gestione degli errori"""
        # Test temperatura sotto zero assoluto
        with self.assertRaises(ValueError):
            converti(-300, 'C', 'F')
        
        with self.assertRaises(ValueError):
            converti(-500, 'K', 'C')
        
        # Test unità sconosciuta
        with self.assertRaises(ValueError):
            converti(0, 'X', 'C')
        
        with self.assertRaises(ValueError):
            converti(0, 'C', 'X')
        
        # Test unità non valide (case insensitive)
        with self.assertRaises(ValueError):
            converti(0, 'c', 'x')

if __name__ == '__main__':
    unittest.main()