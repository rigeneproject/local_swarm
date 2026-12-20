import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read().lower()
        # Remove punctuation and split into words
        words = re.findall(r'\b[a-zA-Z]+\b', text)
        return words

def main():
    words = count_words('sample.txt')
    word_count = Counter(words)
    
    print("Top 10 most frequent words:")
    for word, count in word_count.most_common(10):
        print(f"{word}: {count}")
    
    print(f"\nTotal number of words: {len(words)}")

if __name__ == "__main__":
    main()