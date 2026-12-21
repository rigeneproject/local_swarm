import unittest
from romani import in_romano, da_romano

class TestRomani(unittest.TestCase):
    
    def test_casi_noti(self):
        """Test per i casi noti richiesti"""
        self.assertEqual(in_romano(4), "IV")
        self.assertEqual(in_romano(9), "IX")
        self.assertEqual(in_romano(14), "XIV")
        self.assertEqual(in_romano(40), "XL")
        self.assertEqual(in_romano(90), "XC")
        self.assertEqual(in_romano(400), "CD")
        self.assertEqual(in_romano(1994), "MCMXCIV")
        self.assertEqual(in_romano(3999), "MMMCMXCIX")
        
        # Test per la conversione inversa
        self.assertEqual(da_romano("IV"), 4)
        self.assertEqual(da_romano("IX"), 9)
        self.assertEqual(da_romano("XIV"), 14)
        self.assertEqual(da_romano("XL"), 40)
        self.assertEqual(da_romano("XC"), 90)
        self.assertEqual(da_romano("CD"), 400)
        self.assertEqual(da_romano("MCMXCIV"), 1994)
        self.assertEqual(da_romano("MMMCMXCIX"), 3999)
    
    def test_giro_completo(self):
        """Test per il giro completo da 1 a 3999"""
        for i in range(1, 4000):
            romano = in_romano(i)
            intero = da_romano(romano)
            self.assertEqual(intero, i)
    
    def test_errori(self):
        """Test per i casi di errore"""
        # Test per in_romano con input non valido
        with self.assertRaises(ValueError):
            in_romano(0)
        with self.assertRaises(ValueError):
            in_romano(4000)
        with self.assertRaises(ValueError):
            in_romano(-1)
        with self.assertRaises(ValueError):
            in_romano(3.14)
        with self.assertRaises(ValueError):
            in_romano("test")
        
        # Test per da_romano con input non valido
        with self.assertRaises(ValueError):
            da_romano("IIII")  # Forma non canonica
        with self.assertRaises(ValueError):
            da_romano("VX")    # Forma non canonica
        with self.assertRaises(ValueError):
            da_romano("IC")    # Forma non canonica
        with self.assertRaises(ValueError):
            da_romano("test")  # Caratteri non validi
        with self.assertRaises(ValueError):
            da_romano(123)     # Input non stringa
        with self.assertRaises(ValueError):
            da_romano("")      # Stringa vuota (potrebbe essere accettata o meno, ma testiamo comunque)
        
        # Test per conversione inversa di numeri non validi
        with self.assertRaises(ValueError):
            da_romano("VV")    # Forma non canonica

if __name__ == '__main__':
    unittest.main()