import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read().lower()
        # Rimuove la punteggiatura e separa le parole
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        word_count = Counter(words)
        return word_count

def print_word_stats(filename):
    word_count = count_words(filename)
    top_10 = word_count.most_common(10)
    
    print("Le 10 parole più frequenti:")
    for word, count in top_10:
        print(f"{word}: {count}")
    
    total_words = sum(word_count.values())
    print(f"Numero totale di parole: {total_words}")

if __name__ == "__main__":
    print_word_stats("sample.txt")