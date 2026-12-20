import re
from collections import Counter

def count_words(text):
    """Conta le parole in un testo, ignorando maiuscole e punteggiatura."""
    # Rimuovi punteggiatura e converti in minuscolo
    text = re.sub(r'[^\w\s]', '', text)
    words = text.lower().split()
    return words

def get_word_stats(filepath):
    """Legge un file e restituisce le 10 parole più frequenti e il totale."""
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()
    
    words = count_words(text)
    total_words = len(words)
    
    if total_words == 0:
        return [], 0
    
    word_counts = Counter(words)
    top_words = word_counts.most_common(10)
    
    return top_words, total_words

def main():
    import sys
    if len(sys.argv) < 2:
        print("Uso: python wordstats.py <file>")
        return
    
    filepath = sys.argv[1]
    top_words, total_words = get_word_stats(filepath)
    
    print(f"\n--- Statistiche parole per: {filepath} ---")
    print(f"Totale parole: {total_words}\n")
    print("Top 10 parole più frequenti:")
    for i, (word, count) in enumerate(top_words, 1):
        print(f"{i}. {word}: {count}")
    print()

if __name__ == '__main__':
    main()
