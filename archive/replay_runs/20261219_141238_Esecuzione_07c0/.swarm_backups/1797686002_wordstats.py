import re
from collections import Counter

def analyze_words(filename):
    # Legge il file e lo converte in minuscolo
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read().lower()
    
    # Rimuove la punteggiatura e separa le parole
    words = re.findall(r'\b[a-z]+\b', text)
    
    # Conta le frequenze delle parole
    word_counts = Counter(words)
    
    # Stampa le 10 parole più frequenti
    print("Le 10 parole più frequenti:")
    for word, count in word_counts.most_common(10):
        print(f"{word}: {count}")
    
    # Stampa il numero totale di parole
    total_words = len(words)
    print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    analyze_words('sample.txt')