import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read().lower()
        # Rimuove la punteggiatura e separa le parole
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        word_count = Counter(words)
        total_words = len(words)
        return word_count, total_words

def print_word_stats(filename):
    word_count, total_words = count_words(filename)
    
    # Stampa le 10 parole più frequenti
    most_common = word_count.most_common(10)
    for word, count in most_common:
        print(f"{word}: {count}")
    
    # Stampa il numero totale di parole
    print(f"Total words: {total_words}")

if __name__ == "__main__":
    print_word_stats("sample.txt")