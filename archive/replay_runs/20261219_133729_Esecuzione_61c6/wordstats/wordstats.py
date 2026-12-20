import re
from collections import Counter

def read_and_count_words(filename):
    """
    Legge un file di testo e restituisce:
    - il conteggio delle 10 parole più frequenti (ignorando maiuscole e punteggiatura)
    - il numero totale di parole
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non esiste.")
        return None, 0

    # Rimuovi punteggiatura e converti a minuscolo
    words = re.findall(r'\b\w+\b', text.lower())

    if not words:
        print("Nessuna parola trovata nel file.")
        return Counter(), 0

    # Conta le 10 parole più frequenti
    word_counts = Counter(words)
    top_10 = word_counts.most_common(10)

    # Stampa le 10 parole più frequenti
    print("\n10 parole più frequenti:")
    for word, count in top_10:
        print(f"  {word}: {count}")

    # Stampa il numero totale di parole
    total_words = len(words)
    print(f"\nNumero totale di parole: {total_words}")

    return word_counts, total_words

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        filename = sys.argv[1]
    else:
        filename = "sample.txt"
    read_and_count_words(filename)
