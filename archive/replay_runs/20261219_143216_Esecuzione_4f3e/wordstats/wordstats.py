import re
from collections import Counter

def analyze_word_stats(filename):
    # Leggi il file
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read()
    
    # Converti in minuscolo e rimuovi punteggiatura
    text = re.sub(r'[^\w\s]', '', text.lower())
    
    # Suddividi in parole
    words = text.split()
    
    # Conta le parole
    word_count = Counter(words)
    
    # Trova le 10 più frequenti
    top_10 = word_count.most_common(10)
    
    # Stampa le 10 parole più frequenti
    print("Le 10 parole più frequenti:")
    for word, count in top_10:
        print(f"{word}: {count}")
    
    # Stampa il numero totale di parole
    total_words = len(words)
    print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    analyze_word_stats('sample.txt')