def in_romano(n):
    """Converte un intero tra 1 e 3999 in numero romano."""
    if not isinstance(n, int) or n < 1 or n > 3999:
        raise ValueError("Input deve essere un intero tra 1 e 3999")
    
    # Definizione dei valori e simboli romani in ordine decrescente
    valori = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
    simboli = ['M', 'CM', 'D', 'CD', 'C', 'XC', 'L', 'XL', 'X', 'IX', 'V', 'IV', 'I']
    
    risultato = ""
    for i in range(len(valori)):
        # Aggiungi il simbolo per ogni volta che il valore si può sottrarre
        while n >= valori[i]:
            risultato += simboli[i]
            n -= valori[i]
    
    return risultato


def da_romano(s):
    """Converte una stringa romana in intero."""
    if not isinstance(s, str):
        raise ValueError("Input deve essere una stringa")
    
    # Converti in maiuscolo per gestire minuscole
    s = s.upper()
    
    # Verifica se la stringa è vuota
    if s == "":
        return 0
    
    # Definizione dei valori romani
    valori_romani = {
        'I': 1, 'V': 5, 'X': 10, 'L': 50,
        'C': 100, 'D': 500, 'M': 1000
    }
    
    # Verifica che tutti i caratteri siano validi
    for char in s:
        if char not in valori_romani:
            raise ValueError("Carattere romano non valido")
    
    # Verifica la forma canonica (non permette combinazioni come IIII, VX, IC)
    combinazioni_invalidi = ['IIII', 'VV', 'XXXX', 'LL', 'CCCC', 'DD', 'MMMM', 'VX', 'XD', 'IC']
    for combo in combinazioni_invalidi:
        if combo in s:
            raise ValueError("Forma romana non canonica")
    
    # Verifica che non ci siano combinazioni come VX, IC ecc. che non sono valide
    # Questo controllo è più complesso e verifichiamo le regole di scrittura romana
    if 'VV' in s or 'XX' in s or 'LL' in s or 'CC' in s or 'DD' in s or 'MM' in s:
        raise ValueError("Forma romana non canonica")
    
    # Calcola il valore
    totale = 0
    precedente = 0
    
    for char in reversed(s):
        valore = valori_romani[char]
        if valore < precedente:
            totale -= valore
        else:
            totale += valore
        precedente = valore
    
    # Verifica che il risultato sia un numero valido tra 1 e 3999
    if totale < 1 or totale > 3999:
        raise ValueError("Numero romano non valido")
    
    return totale