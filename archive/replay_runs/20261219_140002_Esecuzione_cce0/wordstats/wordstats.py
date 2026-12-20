import re
from collections import Counter

def read_and_count_words(filename):
    """Legge un file di testo e restituisce il conteggio delle parole."""
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()
    
    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', text.lower())
    
    return words

def print_word_stats(filename):
    """Legge il file, conta le parole e stampa le statistiche."""
    words = read_and_count_words(filename)
    
    # Conta le 10 parole più frequenti
    word_counts = Counter(words)
    top_words = word_counts.most_common(10)
    
    # Stampa le 10 parole più frequenti
    print("10 parole più frequenti:")
    for word, count in top_words:
        print(f"  {word}: {count}")
    
    # Stampa il numero totale di parole
    total_words = len(words)
    print(f"\nNumero totale di parole: {total_words}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        filename = sys.argv[1]
    else:
        filename = "sample.txt"
    print_word_stats(filename)
