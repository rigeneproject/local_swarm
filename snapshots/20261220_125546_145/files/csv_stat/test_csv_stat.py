import unittest
import os
import sys

# Aggiungi il percorso del modulo csv_stat al path Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from csv_stat import statistiche

class TestCsvStat(unittest.TestCase):
    
    def setUp(self):
        """Impostazioni iniziali per i test."""
        # Creiamo un file temporaneo per i test
        self.test_file = "test_dati.csv"
        
    def tearDown(self):
        """Pulizia dopo i test."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_csv_con_colonne_miste(self):
        """Test con CSV con colonne miste (testo e numeri)."""
        with open(self.test_file, 'w') as f:
            f.write("nome,eta,salario\n")
            f.write("Mario,25,2000.50\n")
            f.write("Luca,30,2500.75\n")
            f.write("Paola,35,3000.00\n")
            
        risultato = statistiche(self.test_file)
        # La colonna 'nome' non è numerica e quindi non deve essere inclusa
        self.assertNotIn('nome', risultato)  # La colonna nome non è numerica
        self.assertIn('eta', risultato)   # La colonna eta è numerica
        self.assertIn('salario', risultato)  # La colonna salario è numerica
        
        # Verifichiamo che solo le colonne numeriche siano presenti
        self.assertEqual(len(risultato), 2)
        
    def test_csv_vuoto_o_sola_intestazione(self):
        """Test con CSV vuoto o solo intestazione."""
        with open(self.test_file, 'w') as f:
            f.write("nome,eta,salario\n")
            
        risultato = statistiche(self.test_file)
        self.assertEqual(risultato, {})
        
    def test_calcolo_statistiche_corretto(self):
        """Test per calcolo corretto di min, max, media, n."""
        with open(self.test_file, 'w') as f:
            f.write("nome,eta,salario\n")
            f.write("Mario,25,2000.50\n")
            f.write("Luca,30,2500.75\n")
            f.write("Paola,35,3000.00\n")
            
        risultato = statistiche(self.test_file)
        
        # Verifichiamo le statistiche per la colonna 'eta'
        self.assertEqual(risultato['eta']['min'], 25)
        self.assertEqual(risultato['eta']['max'], 35)
        self.assertEqual(risultato['eta']['n'], 3)
        
        # Verifichiamo le statistiche per la colonna 'salario'
        self.assertEqual(risultato['salario']['min'], 2000.50)
        self.assertEqual(risultato['salario']['max'], 3000.00)
        self.assertEqual(risultato['salario']['n'], 3)
        
    def test_gestione_valori_vuoti(self):
        """Test per gestione valori vuoti."""
        with open(self.test_file, 'w') as f:
            f.write("nome,eta,salario\n")
            f.write("Mario,25,2000.50\n")
            f.write("Luca,,2500.75\n")
            f.write("Paola,35,\n")
            
        risultato = statistiche(self.test_file)
        
        # La colonna 'eta' deve avere n=2 (il valore vuoto non conta)
        self.assertEqual(risultato['eta']['n'], 2)
        
        # La colonna 'salario' deve avere n=2 (il valore vuoto non conta)
        self.assertEqual(risultato['salario']['n'], 2)
        
    def test_file_non_esistente(self):
        """Test per file non esistente."""
        risultato = statistiche("file_inesistente.csv")
        self.assertEqual(risultato, {})

if __name__ == '__main__':
    unittest.main()