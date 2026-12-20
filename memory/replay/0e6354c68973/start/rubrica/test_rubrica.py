import unittest
import tempfile
import os
from rubrica import Rubrica

class TestRubrica(unittest.TestCase):
    
    def setUp(self):
        # Crea un file temporaneo per ogni test
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        self.rubrica = Rubrica(self.temp_file.name)
    
    def tearDown(self):
        # Rimuove il file temporaneo dopo ogni test
        os.unlink(self.temp_file.name)
    
    def test_aggiungi_contatto(self):
        """Test che verifica l'aggiunta di un contatto."""
        self.rubrica.aggiungi("Mario Rossi", "123456789")
        contatti = self.rubrica.tutti()
        self.assertEqual(len(contatti), 1)
        self.assertEqual(contatti[0]['nome'], "Mario Rossi")
        self.assertEqual(contatti[0]['telefono'], "123456789")
    
    def test_aggiungi_contatto_duplicato(self):
        """Test che verifica l'eccezione quando si aggiunge un contatto duplicato."""
        self.rubrica.aggiungi("Mario Rossi", "123456789")
        with self.assertRaises(ValueError):
            self.rubrica.aggiungi("Mario Rossi", "987654321")
    
    def test_cerca_contatti(self):
        """Test che verifica la ricerca di contatti."""
        self.rubrica.aggiungi("Mario Rossi", "123456789")
        self.rubrica.aggiungi("Giulia Verdi", "987654321")
        self.rubrica.aggiungi("Marco Bianchi", "456789123")
        
        # Cerca con minuscole
        risultati = self.rubrica.cerca("mar")
        self.assertEqual(len(risultati), 2)
        self.assertEqual(risultati[0]['nome'], "Marco Bianchi")
        self.assertEqual(risultati[1]['nome'], "Mario Rossi")
        
        # Cerca con maiuscole
        risultati = self.rubrica.cerca("MAR")
        self.assertEqual(len(risultati), 2)
        self.assertEqual(risultati[0]['nome'], "Marco Bianchi")
        self.assertEqual(risultati[1]['nome'], "Mario Rossi")
    
    def test_rimuovi_contatto_esistente(self):
        """Test che verifica la rimozione di un contatto esistente."""
        self.rubrica.aggiungi("Mario Rossi", "123456789")
        self.rubrica.aggiungi("Giulia Verdi", "987654321")
        
        # Rimuovi un contatto
        risultato = self.rubrica.rimuovi("Mario Rossi")
        self.assertTrue(risultato)
        
        # Verifica che sia stato rimosso
        contatti = self.rubrica.tutti()
        self.assertEqual(len(contatti), 1)
        self.assertEqual(contatti[0]['nome'], "Giulia Verdi")
    
    def test_rimuovi_contatto_non_esistente(self):
        """Test che verifica la rimozione di un contatto non esistente."""
        self.rubrica.aggiungi("Mario Rossi", "123456789")
        
        # Rimuovi un contatto che non esiste
        risultato = self.rubrica.rimuovi("Giulia Verdi")
        self.assertFalse(risultato)
        
        # Verifica che il contatto non sia stato rimosso
        contatti = self.rubrica.tutti()
        self.assertEqual(len(contatti), 1)
        self.assertEqual(contatti[0]['nome'], "Mario Rossi")
    
    def test_tutti_contatti_ordinati(self):
        """Test che verifica che tutti i contatti siano ordinati alfabeticamente."""
        self.rubrica.aggiungi("Marco Bianchi", "456789123")
        self.rubrica.aggiungi("Mario Rossi", "123456789")
        self.rubrica.aggiungi("Giulia Verdi", "987654321")
        
        contatti = self.rubrica.tutti()
        self.assertEqual(len(contatti), 3)
        self.assertEqual(contatti[0]['nome'], "Giulia Verdi")
        self.assertEqual(contatti[1]['nome'], "Marco Bianchi")
        self.assertEqual(contatti[2]['nome'], "Mario Rossi")

if __name__ == '__main__':
    unittest.main()