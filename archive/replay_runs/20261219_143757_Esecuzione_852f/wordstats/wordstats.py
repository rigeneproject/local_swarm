import re
from collections import Counter

def count_words(text):
    """Conta le parole in un testo, ignorando maiuscole e punteggiatura."""
    words = re.findall(r'\b\w+\b', text.lower())
    return words

def get_top_words(words, n=10):
    """Restituisce le n parole più frequenti con le loro frequenze."""
    counter = Counter(words)
    return counter.most_common(n)

def print_word_stats(text, n=10):
    """Legge un file di testo, conta le parole e stampa le statistiche."""
    words = count_words(text)
    total = len(words)
    top_words = get_top_words(words, n)

    print(f"Numero totale di parole: {total}")
    print("\n10 parole più frequenti:")
    for word, freq in top_words:
        print(f"{word}: {freq}")

def main():
    import sys
    if len(sys.argv) < 2:
        print("Uso: python wordstats.py <file_di_testo>")
        return

    filename = sys.argv[1]
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            text = f.read()
        print_word_stats(text)
    except FileNotFoundError:
        print(f"Errore: file '{filename}' non trovato.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == "__main__":
    main()
