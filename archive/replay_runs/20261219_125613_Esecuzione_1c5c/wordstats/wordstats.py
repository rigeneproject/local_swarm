import re
from collections import Counter

def read_and_analyze(filename):
    """
    Legge un file di testo, conta le parole e stampa le 10 più frequenti
    ignorando maiuscole e punteggiatura.
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Errore: Il file '{filename}' non esiste.")
        return

    # Rimuovi punteggiatura e converti in minuscolo
    text_clean = re.sub(r'[^\w\s]', '', text.lower())
    
    # Dividi in parole
    words = text_clean.split()
    
    # Conta le parole
    word_counts = Counter(words)
    
    # Stampa il numero totale di parole
    print(f"Numero totale di parole: {len(words)}")
    
    # Stampa le 10 parole più frequenti
    print("\nLe 10 parole più frequenti:")
    for word, count in word_counts.most_common(10):
        print(f"{word}: {count}")

if __name__ == "__main__":
    read_and_analyze("sample.txt")
