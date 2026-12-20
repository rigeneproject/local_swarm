import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read().lower()
        # Rimuove la punteggiatura e split per parole
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        word_count = Counter(words)
        
        # Restituisce le statistiche invece di stamparle
        return word_count, len(words)

def print_word_stats(filename):
    word_count, total_words = count_words(filename)
    
    # Stampa le 10 parole più frequenti
    print("Le 10 parole più frequenti:")
    for word, count in word_count.most_common(10):
        print(f"{word}: {count}")
    
    # Stampa il numero totale di parole
    print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    print_word_stats('sample.txt')