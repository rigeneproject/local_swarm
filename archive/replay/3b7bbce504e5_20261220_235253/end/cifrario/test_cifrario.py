import unittest
from cifrario import cesare, vigenere

class TestCifrario(unittest.TestCase):
    
    def test_cesare_cifra(self):
        """Test per la cifratura con Cesare"""
        self.assertEqual(cesare("ABC", 3), "DEF")
        
    def test_cesare_decifra(self):
        """Test per la decifrazione con Cesare"""
        self.assertEqual(cesare("DEF", -3), "ABC")
        
    def test_vigenere_esempio_notto(self):
        """Test per l'esempio noto di Vigenère"""
        self.assertEqual(vigenere("ATTACKATDAWN", "LEMON"), "LXFOPVEFRNHR")
        
    def test_vigenere_decifra(self):
        """Test per la decifrazione con Vigenère"""
        self.assertEqual(vigenere("LXFOPVEFRNHR", "LEMON", decifra=True), "ATTACKATDAWN")
        
    def test_vigenere_punteggiatura(self):
        """Test per la gestione della punteggiatura in Vigenère"""
        self.assertEqual(vigenere("Hello, World!", "KEY"), "Rijvs, Uyvjn!")
        
    def test_cesare_chiave_grande(self):
        """Test per una chiave di Cesare maggiore di 26"""
        self.assertEqual(cesare("ABC", 29), "DEF")
        
    def test_vigenere_chiave_vuota(self):
        """Test per la gestione della chiave vuota in Vigenère"""
        with self.assertRaises(ValueError):
            vigenere("TEST", "")
            
    def test_vigenere_chiave_non_alfabetica(self):
        """Test per la gestione di una chiave non alfabetica in Vigenère"""
        with self.assertRaises(ValueError):
            vigenere("TEST", "KEY123")

if __name__ == '__main__':
    unittest.main()