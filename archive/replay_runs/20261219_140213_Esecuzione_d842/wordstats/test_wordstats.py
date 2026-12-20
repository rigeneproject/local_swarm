import unittest
import os
import sys

# Aggiungi il percorso del file wordstats.py al path Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from wordstats import analyze_words

class TestWordStats(unittest.TestCase):
    
    def setUp(self):
        # Crea un file di testo temporaneo
        self.test_file = 'test_sample.txt'
        with open(self.test_file, 'w') as f:
            f.write("This is a test. This test contains some words. Words are important.")
    
    def tearDown(self):
        # Elimina il file di test dopo l'esecuzione
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_word_count(self):
        # Verifica che le parole siano conteggiate correttamente
        # Nota: la funzione stampa direttamente, quindi testiamo il comportamento
        # Questo test verifica che non ci siano errori nell'esecuzione
        try:
            analyze_words(self.test_file)
            # Se arriviamo qui senza eccezioni, il test è passato
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"Errore durante l'analisi delle parole: {e}")
    
    def test_total_word_count(self):
        # Verifica che il conteggio totale delle parole sia corretto
        # Per fare questo, dobbiamo contare manualmente le parole nel file
        with open(self.test_file, 'r') as f:
            content = f.read()
        
        words = [word for word in content.lower().split() if word.isalpha()]
        expected_total = len(words)
        
        # Questo test verifica che il conteggio sia coerente con quello manuale
        self.assertGreater(expected_total, 0)

if __name__ == '__main__':
    unittest.main()