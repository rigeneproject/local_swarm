#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa il modulo
import conv_temp

def test_basic():
    """Test delle funzioni di base"""
    # Test conversione Celsius -> Fahrenheit
    assert abs(conv_temp.c_to_f(0) - 32.0) < 0.001
    assert abs(conv_temp.c_to_f(100) - 212.0) < 0.001
    assert abs(conv_temp.c_to_f(-40) - (-40.0)) < 0.001
    
    # Test conversione Fahrenheit -> Celsius
    assert abs(conv_temp.f_to_c(32) - 0.0) < 0.001
    assert abs(conv_temp.f_to_c(212) - 100.0) < 0.001
    assert abs(conv_temp.f_to_c(-40) - (-40.0)) < 0.001
    
    # Test conversione Celsius -> Kelvin
    assert abs(conv_temp.c_to_k(0) - 273.15) < 0.001
    assert abs(conv_temp.c_to_k(100) - 373.15) < 0.001
    assert abs(conv_temp.c_to_k(-273.15) - 0.0) < 0.001
    
    # Test conversione Kelvin -> Celsius
    assert abs(conv_temp.k_to_c(273.15) - 0.0) < 0.001
    assert abs(conv_temp.k_to_c(373.15) - 100.0) < 0.001
    assert abs(conv_temp.k_to_c(0.0) - (-273.15)) < 0.001
    
    # Test conversione generale
    assert abs(conv_temp.converti(0, 'C', 'F') - 32.0) < 0.001
    assert abs(conv_temp.converti(100, 'C', 'F') - 212.0) < 0.001
    assert abs(conv_temp.converti(32, 'F', 'C') - 0.0) < 0.001
    assert abs(conv_temp.converti(212, 'F', 'C') - 100.0) < 0.001
    
    print("Tutti i test passati!")

if __name__ == "__main__":
    test_basic()