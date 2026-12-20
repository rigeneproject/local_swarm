import re
from collections import Counter

def word_stats(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read().lower()
        # Rimuove la punteggiatura e separa le parole
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        total_words = len(words)
        word_counts = Counter(words)
        top_words = word_counts.most_common(10)
        
        print(f"Numero totale di parole: {total_words}")
        print("Le 10 parole più frequenti:")
        for word, count in top_words:
            print(f"{word}: {count}")

if __name__ == "__main__":
    word_stats('sample.txt')