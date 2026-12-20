import re
from collections import Counter

def count_words(filename):
    """Legge un file di testo e restituisce un dizionario con le frequenze delle parole."""
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()
    
    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', text.lower())
    
    return Counter(words)

def print_top_words(word_counts, n=10):
    """Stampa le n parole più frequenti con le loro frequenze."""
    print(f"\nTop {n} parole più frequenti:")
    print("-" * 40)
    for word, count in word_counts.most_common(n):
        print(f"{word}: {count}")

def print_total_words(word_counts):
    """Stampa il numero totale di parole."""
    total = sum(word_counts.values())
    print(f"\nNumero totale di parole: {total}")

def wordstats(filename):
    """Funzione principale che legge un file e stampa le statistiche delle parole."""
    try:
        word_counts = count_words(filename)
        
        if not word_counts:
            print("Nessuna parola trovata nel file.")
            return
        
        print_top_words(word_counts)
        print_total_words(word_counts)
        
    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non esiste.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        wordstats(sys.argv[1])
    else:
        print("Uso: python wordstats.py <file>")
