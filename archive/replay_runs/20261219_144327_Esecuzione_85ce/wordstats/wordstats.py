import re
from collections import Counter

def count_words(filename):
    """Legge un file di testo e conta le parole."""
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', content.lower())
    
    return words

def get_top_words(filename, n=10):
    """Restituisce le n parole più frequenti con le loro frequenze."""
    words = count_words(filename)
    word_counts = Counter(words)
    return word_counts.most_common(n)

def print_word_stats(filename):
    """Legge un file e stampa le 10 parole più frequenti e il totale."""
    words = count_words(filename)
    total_words = len(words)
    
    print(f"Numero totale di parole: {total_words}")
    print("\n10 parole più frequenti:")
    
    top_words = get_top_words(filename)
    for word, count in top_words:
        print(f"{word}: {count}")

if __name__ == "__main__":
    print_word_stats("sample.txt")
