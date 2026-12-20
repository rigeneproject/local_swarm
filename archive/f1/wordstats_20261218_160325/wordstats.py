import re
from collections import Counter

def count_words(filename):
    # Legge il file e conta le parole
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()
    
    # Converti tutto in minuscolo e rimuovi la punteggiatura
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Conta le parole
    word_count = Counter(words)
    
    # Trova le 10 più frequenti
    top_10 = word_count.most_common(10)
    
    # Stampa il totale delle parole
    total_words = len(words)
    print(f"Total words: {total_words}")
    
    # Stampa le 10 più frequenti
    print("Top 10 most frequent words:")
    for word, count in top_10:
        print(f"{word}: {count}")

import os

if __name__ == "__main__":
    # Try to find sample.txt in the current directory or in the wordstats subdirectory
    if os.path.exists('sample.txt'):
        count_words('sample.txt')
    elif os.path.exists(os.path.join('wordstats', 'sample.txt')):
        count_words(os.path.join('wordstats', 'sample.txt'))
    else:
        print("Error: sample.txt not found")