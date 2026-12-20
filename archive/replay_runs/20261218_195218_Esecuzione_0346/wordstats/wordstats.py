import re
from collections import Counter

def read_and_count_words(filename):
    """
    Legge un file di testo, conta le parole ignorando maiuscole e punteggiatura,
    e restituisce il conteggio totale e le 10 parole più frequenti.
    """
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()

    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', content.lower())

    # Conta le parole
    word_counts = Counter(words)

    # Ottieni le 10 parole più frequenti
    top_words = word_counts.most_common(10)

    return word_counts, top_words

def main():
    filename = 'sample.txt'
    try:
        word_counts, top_words = read_and_count_words(filename)

        # Stampa le 10 parole più frequenti
        print("Le 10 parole più frequenti:")
        for word, count in top_words:
            print(f"  {word}: {count}")

        # Stampa il numero totale di parole
        total_words = sum(word_counts.values())
        print(f"\nNumero totale di parole: {total_words}")

    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non esiste.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == '__main__':
    main()