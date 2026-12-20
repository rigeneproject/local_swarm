import unittest
import os
import sys
from unittest.mock import patch
from io import StringIO

# Funzione per eseguire il test direttamente senza importazioni complicate
def run_wordstats_test():
    # Creare un file temporaneo per i test
    test_file = 'test_sample.txt'
    with open(test_file, 'w') as f:
        f.write("This is a test. This test is simple.\n")
    
    try:
        # Esegui il programma wordstats.py con il file di test
        import subprocess
        result = subprocess.run([sys.executable, 'wordstats.py', test_file], 
                                capture_output=True, text=True, cwd='wordstats')
        
        # Verificare l'output
        output = result.stdout
        
        # Verificare che il numero totale di parole sia corretto
        assert "Numero totale di parole: 9" in output
        
        # Verificare che le parole più frequenti siano presenti
        assert "this: 2" in output
        assert "test: 2" in output
        
        print("Tutti i test passati!")
        
    finally:
        # Eliminare il file temporaneo dopo il test
        if os.path.exists(test_file):
            os.remove(test_file)

if __name__ == '__main__':
    run_wordstats_test()