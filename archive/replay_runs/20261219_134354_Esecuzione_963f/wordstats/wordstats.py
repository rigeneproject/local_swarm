import re
from collections import Counter
import os

def count_words(filename):
    """Legge un file di testo e restituisce le 10 parole più frequenti e il totale delle parole."""
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            text = file.read()
        
        # Convertire tutto in minuscolo e rimuovere la punteggiatura
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        
        # Contare le frequenze delle parole
        word_counts = Counter(words)
        
        # Ottenere le 10 parole più frequenti
        top_10 = word_counts.most_common(10)
        
        # Calcolare il totale delle parole
        total_words = len(words)
        
        return top_10, total_words
        
    except FileNotFoundError:
        print(f"Errore: File '{filename}' non trovato.")
        return [], 0
    except Exception as e:
        print(f"Errore durante la lettura del file: {e}")
        return [], 0

def main():
    """Funzione principale che esegue il conteggio delle parole."""
    # Determina il percorso del file sample.txt rispetto alla posizione dello script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    filename = os.path.join(script_dir, 'sample.txt')
    
    top_10, total_words = count_words(filename)
    
    if top_10:
        print("Le 10 parole più frequenti:")
        for word, count in top_10:
            print(f"{word}: {count}")
        print(f"\nNumero totale di parole: {total_words}")

if __name__ == "__main__":
    main()