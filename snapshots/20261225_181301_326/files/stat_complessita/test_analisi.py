import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import unittest
from analisi import media_turni, durata_media, complessita

class TestAnalisi(unittest.TestCase):
    
    def test_media_turni(self):
        # Dati di esempio
        progetti = [
            {'nome': 'progetto1', 'turni': 5, 'durata': 100},
            {'nome': 'progetto2', 'turni': 3, 'durata': 150},
            {'nome': 'progetto3', 'turni': 7, 'durata': 200}
        ]
        
        # Calcolo della media dei turni
        risultato = media_turni(progetti)
        atteso = (5 + 3 + 7) / 3
        
        self.assertEqual(risultato, atteso)
    
    def test_durata_media(self):
        # Dati di esempio
        progetti = [
            {'nome': 'progetto1', 'turni': 5, 'durata': 100},
            {'nome': 'progetto2', 'turni': 3, 'durata': 150},
            {'nome': 'progetto3', 'turni': 7, 'durata': 200}
        ]
        
        # Calcolo della durata media
        risultato = durata_media(progetti)
        atteso = (100 + 150 + 200) / 3
        
        self.assertEqual(risultato, atteso)
    
    def test_complessita(self):
        # Dati di esempio
        progetti = [
            {'nome': 'progetto1', 'turni': 5, 'durata': 100},
            {'nome': 'progetto2', 'turni': 3, 'durata': 150},
            {'nome': 'progetto3', 'turni': 7, 'durata': 200}
        ]
        
        # Calcolo della complessità
        risultato = complessita(progetti)
        atteso = (5 * 100) + (3 * 150) + (7 * 200)
        
        self.assertEqual(risultato, atteso)
    
    def test_media_turni_vuoto(self):
        # Test con lista vuota
        progetti = []
        risultato = media_turni(progetti)
        atteso = 0
        
        self.assertEqual(risultato, atteso)
    
    def test_durata_media_vuoto(self):
        # Test con lista vuota
        progetti = []
        risultato = durata_media(progetti)
        atteso = 0
        
        self.assertEqual(risultato, atteso)
    
    def test_complessita_vuoto(self):
        # Test con lista vuota
        progetti = []
        risultato = complessita(progetti)
        atteso = 0
        
        self.assertEqual(risultato, atteso)

if __name__ == '__main__':
    unittest.main()