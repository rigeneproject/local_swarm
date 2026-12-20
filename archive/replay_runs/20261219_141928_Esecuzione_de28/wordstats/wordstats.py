import re
from collections import Counter

def read_and_count_words(filename):
    """
    Legge un file di testo, conta le parole ignorando maiuscole e punteggiatura,
    e restituisce il conteggio totale e le 10 parole più frequenti.
    """
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()
    
    # Rimuovi punteggiatura e converti in minuscolo
    words = re.findall(r'\b\w+\b', text.lower())
    
    # Conta le parole
    word_counts = Counter(words)
    
    # Ottieni le 10 parole più frequenti
    top_words = word_counts.most_common(10)
    
    # Stampa i risultati
    print("Top 10 parole più frequenti:")
    for word, count in top_words:
        print(f"  {word}: {count}")
    
    print(f"\nNumero totale di parole: {len(words)}")
    
    return word_counts, len(words)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        filename = sys.argv[1]
    else:
        filename = "sample.txt"
    read_and_count_words(filename)
