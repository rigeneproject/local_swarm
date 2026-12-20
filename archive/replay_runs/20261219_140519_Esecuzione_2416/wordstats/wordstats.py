import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read().lower()
        # Rimuove la punteggiatura e divide in parole
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        word_count = Counter(words)
        
        # Stampa le 10 parole più frequenti
        print("Le 10 parole più frequenti:")
        for word, count in word_count.most_common(10):
            print(f"{word}: {count}")
        
        # Stampa il numero totale di parole
        total_words = len(words)
        print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    count_words('sample.txt')