import unittest

class TestSaluto(unittest.TestCase):
    
    def test_saluta_normale(self):
        from saluto import saluta
        self.assertEqual(saluta("Mario"), "Ciao, Mario!")
        
    def test_saluta_vuoto(self):
        from saluto import saluta
        self.assertEqual(saluta(""), "Ciao, !")

if __name__ == '__main__':
    unittest.main()