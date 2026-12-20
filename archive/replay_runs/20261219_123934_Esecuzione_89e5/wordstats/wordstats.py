import re
from collections import Counter

def read_and_count_words(filename):
    """
    Legge un file di testo e restituisce:
    - le 10 parole più frequenti (ignorando maiuscole e punteggiatura)
    - il numero totale di parole
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non è stato trovato.")
        return [], 0

    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', content.lower())

    # Conta le parole
    word_counts = Counter(words)

    # Ottieni le 10 parole più frequenti
    top_words = word_counts.most_common(10)

    # Numero totale di parole
    total_words = len(words)

    return top_words, total_words

def main():
    filename = 'sample.txt'
    top_words, total_words = read_and_count_words(filename)

    print(f"Top 10 parole più frequenti in '{filename}':")
    for word, count in top_words:
        print(f"  {word}: {count}")

    print(f"\nNumero totale di parole: {total_words}")

if __name__ == '__main__':
    main()
