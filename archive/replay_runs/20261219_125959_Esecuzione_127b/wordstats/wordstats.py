import re
from collections import Counter

def analyze_words(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read()
    
    # Convert to lowercase and extract words (alphanumeric characters only)
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Count word frequencies
    word_counts = Counter(words)
    
    # Get top 10 most common words
    top_words = word_counts.most_common(10)
    
    # Print top 10 words and their frequencies
    print("Top 10 words:")
    for word, count in top_words:
        print(f"{word}: {count}")
    
    # Print total number of words
    total_words = len(words)
    print(f"Total words: {total_words}")

if __name__ == "__main__":
    analyze_words('sample.txt')