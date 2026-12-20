import re
from collections import Counter

def clean_text(text):
    """Converte il testo in minuscolo e rimuove la punteggiatura."""
    # Converti in minuscolo
    text = text.lower()
    # Rimuovi la punteggiatura usando regex
    text = re.sub(r'[^\w\s]', '', text)
    return text

def word_count(text):
    """Restituisce il numero totale di parole nel testo."""
    cleaned_text = clean_text(text)
    words = cleaned_text.split()
    return len(words)

def top_words(text, n=10):
    """Restituisce le n parole più frequenti con le relative occorrenze."""
    cleaned_text = clean_text(text)
    words = cleaned_text.split()
    word_freq = Counter(words)
    return word_freq.most_common(n)

def main():
    """Legge un file di testo e stampa le 10 parole più frequenti e il totale delle parole."""
    try:
        with open('sample.txt', 'r', encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        print("Errore: file sample.txt non trovato.")
        return
    
    total_words = word_count(text)
    top_10 = top_words(text, 10)
    
    print(f"Numero totale di parole: {total_words}")
    print("Le 10 parole più frequenti:")
    for word, count in top_10:
        print(f"{word}: {count}")

if __name__ == "__main__":
    main()