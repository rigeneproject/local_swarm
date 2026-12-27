import sys
sys.path.insert(0, '.')

import anagrammi

# Test della funzione gruppi
try:
    risultato = anagrammi.gruppi(['casa', 'asci', 'saca'])
    print("Funziona correttamente:", risultato)
except Exception as e:
    print("Errore:", e)