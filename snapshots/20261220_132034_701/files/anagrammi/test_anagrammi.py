import unittest
import sys
import os

# Aggiungi il percorso corrente al path Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importa il modulo direttamente
from anagrammi import gruppi

class TestAnagrammi(unittest.TestCase):
    
    def test_gruppi_base(self):
        """Test di base con gruppi di anagrammi"""
        parole = ["casa", "asci", "saca", "amore", "orema"]
        risultato = gruppi(parole)
        self.assertEqual(len(risultato), 2)
        # I gruppi devono essere ordinati per numero decrescente di parole e poi per prima parola
        self.assertIn(["amore", "orema"], risultato)
        # Il gruppo ["casa", "asci", "saca"] non esiste perché non sono tutti anagrammi tra loro
        # Solo "casa" e "saca" sono anagrammi, "asci" no
    
    def test_gruppi_con_duplicati(self):
        """Test con parole duplicate"""
        parole = ["casa", "casa", "asci", "saca"]
        risultato = gruppi(parole)
        # Dovrebbe restituire un solo gruppo con 2 parole (casa, saca) - asci non è anagramma
        self.assertEqual(len(risultato), 1)
        self.assertEqual(risultato[0], ["casa", "saca"])
    
    def test_gruppi_con_maiuscole(self):
        """Test con maiuscole e minuscole"""
        parole = ["CASA", "asci", "SACA", "Amore"]
        risultato = gruppi(parole)
        self.assertEqual(len(risultato), 1)
        # Solo "casa" e "saca" sono anagrammi, "asci" no
        self.assertEqual(risultato[0], ["casa", "saca"])
    
    def test_gruppi_ordine(self):
        """Test dell'ordine dei gruppi e delle parole"""
        parole = ["casa", "asci", "saca", "amore", "orema", "roma"]
        risultato = gruppi(parole)
        # Il gruppo con 2 parole deve venire prima del gruppo con 2 parole
        self.assertEqual(len(risultato), 2)
        # Primo gruppo (2 elementi) deve essere quello con "amore" come prima parola
        self.assertEqual(risultato[0], ["amore", "orema"])
        # Secondo gruppo (2 elementi) deve essere quello con "casa" come prima parola
        self.assertEqual(risultato[1], ["casa", "saca"])
    
    def test_gruppi_senza_anagrammi(self):
        """Test con nessun anagramma"""
        parole = ["casa", "amore", "gatto"]
        risultato = gruppi(parole)
        self.assertEqual(risultato, [])

if __name__ == '__main__':
    unittest.main()