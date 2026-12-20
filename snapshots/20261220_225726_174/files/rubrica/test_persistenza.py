import unittest
import tempfile
import os
from rubrica import Rubrica

class TestPersistenza(unittest.TestCase):
    
    def test_persistenza_dati(self):
        """Test che verifica che i dati siano persistenti tra istanze diverse."""
        # Crea un file temporaneo
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        temp_file.close()
        
        try:
            # Prima istanza
            rubrica1 = Rubrica(temp_file.name)
            rubrica1.aggiungi("Mario Rossi", "123456789")
            rubrica1.aggiungi("Giulia Verdi", "987654321")
            
            # Seconda istanza sullo stesso file
            rubrica2 = Rubrica(temp_file.name)
            contatti = rubrica2.tutti()
            
            self.assertEqual(len(contatti), 2)
            self.assertEqual(contatti[0]['nome'], "Giulia Verdi")  # ordinati alfabeticamente
            self.assertEqual(contatti[1]['nome'], "Mario Rossi")
            
        finally:
            os.unlink(temp_file.name)

if __name__ == '__main__':
    unittest.main()