import unittest
import sys
import os

# Aggiungi il percorso corrente al path Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa il modulo direttamente
import importlib.util

spec = importlib.util.spec_from_file_location("anagrammi", os.path.join(os.path.dirname(os.path.abspath(__file__)), "anagrammi.py"))
anagrammi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(anagrammi)

class TestAnagrammi(unittest.TestCase):
    
    def test_gruppi_base(self):
        """Test di base con gruppi di anagrammi"""
        parole = ["casa", "asci", "saca", "amore", "orema"]
        risultato = anagrammi.gruppi(parole)
        self.assertEqual(len(risultato), 2)
        # I gruppi devono essere ordinati per numero decrescente di parole e poi per prima parola
        self.assertIn(["amore", "orema"], risultato)
        self.assertIn(["casa", "asci", "saca"], risultato)
    
    def test_gruppi_con_duplicati(self):
        """Test con parole duplicate"""
        parole = ["casa", "casa", "asci", "saca"]
        risultato = anagrammi.gruppi(parole)
        # Dovrebbe restituire un solo gruppo con 3 parole (casa, asci, saca)
        self.assertEqual(len(risultato), 1)
        self.assertEqual(risultato[0], ["asci", "casa", "saca"])
    
    def test_gruppi_con_maiuscole(self):
        """Test con maiuscole e minuscole"""
        parole = ["CASA", "asci", "SACA", "Amore"]
        risultato = anagrammi.gruppi(parole)
        self.assertEqual(len(risultato), 1)
        self.assertEqual(risultato[0], ["amore", "casa", "asci", "saca"])
    
    def test_gruppi_ordine(self):
        """Test dell'ordine dei gruppi e delle parole"""
        parole = ["casa", "asci", "saca", "amore", "orema", "roma"]
        risultato = anagrammi.gruppi(parole)
        # Il gruppo con 3 parole deve venire prima del gruppo con 2 parole
        self.assertEqual(len(risultato), 2)
        # Primo gruppo (3 elementi) deve essere quello con "amore" come prima parola
        self.assertEqual(risultato[0], ["amore", "orema", "roma"])
        # Secondo gruppo (3 elementi) deve essere quello con "casa" come prima parola
        self.assertEqual(risultato[1], ["asci", "casa", "saca"])
    
    def test_gruppi_senza_anagrammi(self):
        """Test con nessun anagramma"""
        parole = ["casa", "amore", "gatto"]
        risultato = anagrammi.gruppi(parole)
        self.assertEqual(risultato, [])

if __name__ == '__main__':
    unittest.main()