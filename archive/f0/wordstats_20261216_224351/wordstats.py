import re
from collections import Counter

def analyze_text(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read()
    
    # Converti tutto in minuscolo e rimuovi la punteggiatura
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Conta le parole
    word_count = Counter(words)
    
    # Stampa le 10 parole più frequenti
    print("Le 10 parole più frequenti:")
    for word, count in word_count.most_common(10):
        print(f"{word}: {count}")
    
    # Stampa il numero totale di parole
    total_words = len(words)
    print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    analyze_text('sample.txt')