import sys
import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read()
    
    # Convertire tutto in minuscolo e rimuovere la punteggiatura
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Contare le parole
    word_count = Counter(words)
    
    # Stampare le 10 parole più frequenti
    print("Le 10 parole più frequenti:")
    for word, count in word_count.most_common(10):
        print(f"{word}: {count}")
    
    # Stampare il numero totale di parole
    total_words = len(words)
    print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python wordstats.py <nome_file>")
        sys.exit(1)
    
    filename = sys.argv[1]
    count_words(filename)