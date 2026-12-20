import re
from collections import Counter

def read_and_count_words(filepath):
    """
    Legge un file di testo e restituisce:
    - il conteggio totale delle parole
    - le 10 parole più frequenti
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', content.lower())

    # Conta le parole
    word_counts = Counter(words)

    # Ottieni le 10 parole più frequenti
    top_words = word_counts.most_common(10)

    # Stampa i risultati
    print("\n--- 10 parole più frequenti ---")
    for word, count in top_words:
        print(f"{word}: {count}")

    print(f"\n--- Numero totale di parole: {len(words)} ---")

    return word_counts, len(words)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = "sample.txt"

    read_and_count_words(filepath)
