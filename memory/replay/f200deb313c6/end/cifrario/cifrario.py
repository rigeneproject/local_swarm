def cesare(testo, chiave):
    """
    Cifra o decifra un testo usando il cifrario di Cesare.
    
    Args:
        testo (str): Il testo da cifrare/decifrare
        chiave (int): La chiave di cifratura (può essere negativa o maggiore di 26)
        
    Returns:
        str: Il testo cifrato/decifrato
    """
    risultato = ""
    
    for carattere in testo:
        if carattere.isalpha():
            # Determina se è maiuscola o minuscola
            if carattere.isupper():
                # Per le maiuscole (A-Z)
                risultato += chr((ord(carattere) - ord('A') + chiave) % 26 + ord('A'))
            else:
                # Per le minuscole (a-z)
                risultato += chr((ord(carattere) - ord('a') + chiave) % 26 + ord('a'))
        else:
            # Caratteri non alfabetici restano uguali
            risultato += carattere
            
    return risultato


def vigenere(testo, parola, decifra=False):
    """
    Cifra o decifra un testo usando il cifrario di Vigenère.
    
    Args:
        testo (str): Il testo da cifrare/decifrare
        parola (str): La parola chiave
        decifra (bool): Se True, decifra; se False, cifra
        
    Returns:
        str: Il testo cifrato/decifrato
        
    Raises:
        ValueError: Se la parola chiave è vuota o contiene caratteri non alfabetici
    """
    # Controllo della parola chiave
    if not parola:
        raise ValueError("La parola chiave non può essere vuota")
    
    if not parola.isalpha():
        raise ValueError("La parola chiave deve contenere solo caratteri alfabetici")
    
    risultato = ""
    indice_chiave = 0
    
    for carattere in testo:
        if carattere.isalpha():
            # Determina se è maiuscola o minuscola
            if carattere.isupper():
                # Per le maiuscole (A-Z)
                chiave_carattere = ord(parola[indice_chiave % len(parola)].upper()) - ord('A')
                if decifra:
                    risultato += chr((ord(carattere) - ord('A') - chiave_carattere) % 26 + ord('A'))
                else:
                    risultato += chr((ord(carattere) - ord('A') + chiave_carattere) % 26 + ord('A'))
            else:
                # Per le minuscole (a-z)
                chiave_carattere = ord(parola[indice_chiave % len(parola)].lower()) - ord('a')
                if decifra:
                    risultato += chr((ord(carattere) - ord('a') - chiave_carattere) % 26 + ord('a'))
                else:
                    risultato += chr((ord(carattere) - ord('a') + chiave_carattere) % 26 + ord('a'))
            
            # Solo se il carattere è alfabetico, incrementa l'indice della chiave
            indice_chiave += 1
        else:
            # Caratteri non alfabetici restano uguali
            risultato += carattere
            
    return risultato