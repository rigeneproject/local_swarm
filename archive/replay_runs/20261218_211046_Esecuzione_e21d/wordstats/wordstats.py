import re
from collections import Counter

def read_file(filename):
    """Legge un file di testo e restituisce il contenuto."""
    with open(filename, 'r', encoding='utf-8') as f:
        return f.read()

def process_text(text):
    """Converte il testo in minuscolo e rimuove la punteggiatura."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    return text

def count_words(text):
    """Conta le parole nel testo."""
    words = text.split()
    return len(words)

def get_top_words(text, n=10):
    """Restituisce le n parole più frequenti."""
    words = text.split()
    return Counter(words).most_common(n)

def main():
    import sys

    if len(sys.argv) < 2:
        print("Uso: python wordstats.py <file>")
        return

    filename = sys.argv[1]

    try:
        text = read_file(filename)
        processed_text = process_text(text)
        total_words = count_words(processed_text)
        top_words = get_top_words(processed_text)

        print(f"Parole più frequenti (top {len(top_words)}):")
        for word, count in top_words:
            print(f"  {word}: {count}")

        print(f"\nNumero totale di parole: {total_words}")

    except FileNotFoundError:
        print(f"Errore: file '{filename}' non trovato.")
    except Exception as e:
        print(f"Errore: {e}")

if __name__ == "__main__":
    main()