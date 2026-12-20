import re
from collections import Counter

def read_and_count_words(filename):
    """
    Legge un file di testo, conta le parole ignorando maiuscole e punteggiatura,
    restituisce il conteggio totale e le 10 parole più frequenti.
    """
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Rimuovi punteggiatura e converte in minuscolo
    words = re.findall(r'\b\w+\b', content.lower())
    
    # Conta le parole
    word_counts = Counter(words)
    
    # Prendi le 10 più frequenti
    top_10 = word_counts.most_common(10)
    
    # Calcola il totale
    total = sum(word_counts.values())
    
    return top_10, total

def print_word_stats(filename):
    """
    Legge un file, conta le parole e stampa le statistiche.
    """
    top_10, total = read_and_count_words(filename)
    
    print(f"\nStatistiche per '{filename}':")
    print(f"Totale parole: {total}")
    print("\nTop 10 parole più frequenti:")
    for i, (word, count) in enumerate(top_10, 1):
        print(f"{i}. '{word}': {count}")
    print()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print_word_stats(sys.argv[1])
    else:
        print("Uso: python wordstats.py <file>")
