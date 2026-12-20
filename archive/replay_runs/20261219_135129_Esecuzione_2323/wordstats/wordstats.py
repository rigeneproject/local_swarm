import re
from collections import Counter

def read_and_count_words(filename):
    """Legge un file di testo, conta le parole ignorando maiuscole e punteggiatura."""
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', content.lower())
    
    # Conta le frequenze
    word_counts = Counter(words)
    
    return word_counts

def print_top_words(word_counts, n=10):
    """Stampa le n parole più frequenti con le loro frequenze."""
    print(f"\nTop {n} parole più frequenti:")
    print("-" * 40)
    for word, count in word_counts.most_common(n):
        print(f"{word}: {count}")

def print_total_words(word_counts):
    """Stampa il numero totale di parole uniche."""
    total_unique = len(word_counts)
    print(f"\nNumero totale di parole uniche: {total_unique}")

def main():
    """Funzione principale."""
    filename = 'sample.txt'
    
    try:
        word_counts = read_and_count_words(filename)
        
        if not word_counts:
            print("Nessuna parola trovata nel file.")
            return
        
        print_top_words(word_counts)
        print_total_words(word_counts)
        
    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non esiste.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == '__main__':
    main()
