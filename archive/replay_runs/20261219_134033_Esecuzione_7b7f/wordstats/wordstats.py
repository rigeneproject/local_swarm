import re
from collections import Counter
import sys

def count_words(text):
    """Conta le parole nel testo, ignorando maiuscole e punteggiatura."""
    words = re.findall(r'\b\w+\b', text.lower())
    return words

def get_top_words(words, n=10):
    """Restituisce le n parole più frequenti con le loro frequenze."""
    word_counts = Counter(words)
    return word_counts.most_common(n)

def print_top_words(top_words):
    """Stampa le parole più frequenti in formato leggibile."""
    print("\n--- 10 parole più frequenti ---")
    for word, count in top_words:
        print(f"{word}: {count}")

def print_total_words(total):
    """Stampa il numero totale di parole."""
    print(f"\nNumero totale di parole: {total}")

def wordstats(filename):
    """Legge un file di testo e stampa le 10 parole più frequenti e il numero totale di parole."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Errore: file '{filename}' non trovato.")
        return
    except Exception as e:
        print(f"Errore nella lettura del file: {e}")
        return

    words = count_words(text)
    total = len(words)
    top_words = get_top_words(words)

    print_top_words(top_words)
    print_total_words(total)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        wordstats(sys.argv[1])
    else:
        print("Uso: python wordstats.py <file>")
