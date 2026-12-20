import re
from collections import Counter

def word_stats(filename):
    """Legge un file di testo e stampa le 10 parole più frequenti (ignorando maiuscole e punteggiatura) 
    e il numero totale di parole."""
    
    # Leggi il contenuto del file
    with open(filename, 'r', encoding='utf-8') as file:
        text = file.read()
    
    # Converti in minuscolo e rimuovi la punteggiatura, tenendo solo le parole
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    # Conta le frequenze delle parole
    word_count = Counter(words)
    
    # Stampa le 10 parole più frequenti
    print("Le 10 parole più frequenti:")
    for word, count in word_count.most_common(10):
        print(f"{word}: {count}")
    
    # Stampa il numero totale di parole
    total_words = len(words)
    print(f"\nNumero totale di parole: {total_words}")

if __name__ == "__main__":
    word_stats("sample.txt")