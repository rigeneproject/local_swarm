import re
from collections import Counter

def count_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read()
    
    # Convert to lowercase and extract words (alphanumeric characters only)
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Count occurrences of each word
    word_counts = Counter(words)
    
    # Get the 10 most common words
    top_10 = word_counts.most_common(10)
    
    # Print the top 10 words and their frequencies
    print("Top 10 most frequent words:")
    for word, count in top_10:
        print(f"{word}: {count}")
    
    # Print total number of words
    total_words = len(words)
    print(f"Total number of words: {total_words}")
    
    return top_10, total_words

if __name__ == "__main__":
    count_words('sample.txt')