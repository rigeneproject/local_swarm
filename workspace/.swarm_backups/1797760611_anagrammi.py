import sys
from collections import defaultdict

def gruppi(parole):
    """
    Riceve una lista di parole e restituisce la lista dei gruppi di anagrammi 
    che hanno almeno 2 parole.
    
    Args:
        parole: lista di stringhe
        
    Returns:
        lista di liste di stringhe, dove ogni sottolista è un gruppo di anagrammi
    """
    # Rimuovi duplicati e converti in minuscolo
    parole = list(set(parola.lower() for parola in parole))
    
    # Raggruppa le parole per anagramma (usando la versione ordinata dei caratteri)
    anagrammi = defaultdict(list)
    for parola in parole:
        chiave = ''.join(sorted(parola))
        anagrammi[chiave].append(parola)
    
    # Filtra gruppi con almeno 2 parole e ordina all'interno dei gruppi
    risultato = []
    for gruppo in anagrammi.values():
        if len(gruppo) >= 2:
            gruppo.sort()  # Ordina le parole nel gruppo
            risultato.append(gruppo)
    
    # Ordina i gruppi: per numero decrescente di parole, poi per prima parola
    risultato.sort(key=lambda g: (-len(g), g[0]))
    
    return risultato

def main():
    if len(sys.argv) != 2:
        print("Uso: python anagrammi.py parole.txt")
        return
    
    try:
        with open(sys.argv[1], 'r') as f:
            parole = [line.strip() for line in f if line.strip()]
        
        risultato = gruppi(parole)
        for gruppo in risultato:
            print(' '.join(gruppo))
            
    except FileNotFoundError:
        print(f"Errore: file {sys.argv[1]} non trovato")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == "__main__":
    main()