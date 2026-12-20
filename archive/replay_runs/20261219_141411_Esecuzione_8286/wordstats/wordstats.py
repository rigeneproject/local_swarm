import re
from collections import Counter
import sys

def read_file(filepath):
    """Legge un file di testo."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()

def process_text(text):
    """Elabora il testo, rimuovendo punteggiatura e convertendo in minuscolo."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    words = text.split()
    return words

def get_top_words(words, n=10):
    """Restituisce le n parole più frequenti con le loro frequenze."""
    word_counts = Counter(words)
    return word_counts.most_common(n)

def main():
    if len(sys.argv) < 2:
        print("Uso: python wordstats.py <file>")
        return

    filepath = sys.argv[1]
    try:
        text = read_file(filepath)
        words = process_text(text)
        total_words = len(words)

        print(f"Numero totale di parole: {total_words}")
        print("\nLe 10 parole più frequenti:")
        top_words = get_top_words(words)
        for word, count in top_words:
            print(f"{word}: {count}")

    except FileNotFoundError:
        print(f"Errore: Il file '{filepath}' non esiste.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == "__main__":
    main()
