import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Aggiungiamo il percorso del modulo main al path Python
sys.path.insert(0, os.path.dirname(__file__))

from main import verifica_accesso_sik, verifica_lettura_feed, controllo_completo

class TestSikControllo(unittest.TestCase):
    
    @patch('main.urllib.request.urlopen')
    def test_accesso_sik(self, mock_urlopen):
        """Verifica l'accesso al repository SIK"""
        # Configuriamo il mock per restituire un codice di stato 200
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_urlopen.return_value = mock_response
        
        result = verifica_accesso_sik()
        self.assertTrue(result)
        
        # Test con codice di errore
        mock_response.getcode.return_value = 404
        result = verifica_accesso_sik()
        self.assertFalse(result)
    
    @patch('main.urllib.request.urlopen')
    def test_lettura_feed(self, mock_urlopen):
        """Verifica la lettura del feed RSS"""
        # Configuriamo il mock per restituire un codice di stato 200
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_urlopen.return_value = mock_response
        
        result = verifica_lettura_feed()
        self.assertTrue(result)
        
        # Test con codice di errore
        mock_response.getcode.return_value = 404
        result = verifica_lettura_feed()
        self.assertFalse(result)
    
    @patch('main.verifica_accesso_sik')
    @patch('main.verifica_lettura_feed')
    def test_controllo_completo(self, mock_verifica_feed, mock_verifica_sik):
        """Verifica la funzione di controllo completa"""
        # Test con entrambi i controlli che passano
        mock_verifica_sik.return_value = True
        mock_verifica_feed.return_value = True
        
        result = controllo_completo()
        self.assertTrue(result)
        
        # Test con accesso SIK fallito
        mock_verifica_sik.return_value = False
        mock_verifica_feed.return_value = True
        
        result = controllo_completo()
        self.assertFalse(result)
        
        # Test con lettura feed fallita
        mock_verifica_sik.return_value = True
        mock_verifica_feed.return_value = False
        
        result = controllo_completo()
        self.assertFalse(result)

if __name__ == '__main__':
    unittest.main()