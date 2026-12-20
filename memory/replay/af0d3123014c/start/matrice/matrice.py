def trasposta(m):
    """Restituisce la matrice trasposta di m."""
    # Controllo input valido
    if not m or not m[0]:
        raise ValueError("Matrice vuota o non rettangolare")
    
    # Verifica che sia rettangolare
    larghezza = len(m[0])
    for riga in m:
        if len(riga) != larghezza:
            raise ValueError("Matrice non rettangolare")
    
    # Creazione della matrice trasposta
    return [[m[i][j] for i in range(len(m))] for j in range(larghezza)]


def prodotto(a, b):
    """Restituisce il prodotto delle matrici a e b."""
    # Controllo input validi
    if not a or not b or not a[0] or not b[0]:
        raise ValueError("Matrice vuota")
    
    # Verifica che siano rettangolari
    larghezza_a = len(a[0])
    for riga in a:
        if len(riga) != larghezza_a:
            raise ValueError("Matrice non rettangolare")
    
    larghezza_b = len(b[0])
    for riga in b:
        if len(riga) != larghezza_b:
            raise ValueError("Matrice non rettangolare")
    
    # Verifica compatibilità delle dimensioni
    if len(a[0]) != len(b):
        raise ValueError("Dimensioni non compatibili per il prodotto")
    
    # Creazione della matrice risultante
    result = []
    for i in range(len(a)):
        riga_result = []
        for j in range(len(b[0])):
            elemento = sum(a[i][k] * b[k][j] for k in range(len(b)))
            riga_result.append(elemento)
        result.append(riga_result)
    
    return result


def identita(n):
    """Restituisce la matrice identità di ordine n."""
    if n <= 0:
        raise ValueError("Dimensione non valida per la matrice identità")
    
    # Creazione della matrice identità
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def potenza(m, k):
    """Restituisce la matrice m elevata alla potenza k."""
    if k < 0:
        raise ValueError("Esponente negativo non supportato")
    
    # Controllo che la matrice sia quadrata
    if not m or not m[0]:
        raise ValueError("Matrice vuota")
    
    altezza = len(m)
    larghezza = len(m[0])
    
    # Verifica che sia rettangolare
    for riga in m:
        if len(riga) != larghezza:
            raise ValueError("Matrice non rettangolare")
    
    # Verifica che sia quadrata
    if altezza != larghezza:
        raise ValueError("La matrice deve essere quadrata per calcolarne la potenza")
    
    # Caso k = 0: restituisce la matrice identità
    if k == 0:
        return identita(altezza)
    
    # Copia della matrice per non modificarla
    m_copia = [riga[:] for riga in m]
    
    # Calcolo della potenza
    result = identita(altezza)
    for _ in range(k):
        result = prodotto(result, m_copia)
    
    return result