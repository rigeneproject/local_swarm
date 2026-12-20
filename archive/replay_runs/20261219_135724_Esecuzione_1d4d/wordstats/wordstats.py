import re
from collections import Counter

def read_and_count_words(filename):
    """Legge un file di testo e restituisce il conteggio delle parole."""
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()

    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', text.lower())

    return words

def print_top_words(word_counts, top_n=10):
    """Stampa le top N parole più frequenti."""
    print(f"\n{'Parola':<15} {'Frequenza'}")
    print("-" * 30)
    for word, count in word_counts.most_common(top_n):
        print(f"{word:<15} {count}")

def main():
    filename = 'sample.txt'
    try:
        words = read_and_count_words(filename)
        total_words = len(words)

        print(f"Numero totale di parole: {total_words}")

        word_counts = Counter(words)
        print_top_words(word_counts)

    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non esiste.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == "__main__":
    main()
