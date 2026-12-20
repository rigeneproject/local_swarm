import sys
import re
from collections import Counter

def count_words(filename):
    """Count words in a file and return the 10 most frequent ones and total word count."""
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Convert to lowercase and extract words (alphanumeric characters only)
        words = re.findall(r'\b[a-zA-Z]+\b', content.lower())
        
        # Count frequency of each word
        word_count = Counter(words)
        
        # Get 10 most common words
        most_common = word_count.most_common(10)
        
        # Total number of words
        total_words = len(words)
        
        return most_common, total_words
        
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        return None, 0
    except Exception as e:
        print(f"Error reading file: {e}")
        return None, 0

def main():
    if len(sys.argv) != 2:
        print("Usage: python wordstats.py <filename>")
        return
    
    filename = sys.argv[1]
    most_common, total_words = count_words(filename)
    
    if most_common is not None:
        print("Top 10 most frequent words:")
        for word, count in most_common:
            print(f"{word}: {count}")
        
        print(f"\nTotal number of words: {total_words}")

if __name__ == "__main__":
    main()