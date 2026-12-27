import json
import hashlib
import os

GENESI = '0' * 64

def impronta(prec, n, evento):
    """Calcola l'impronta SHA-256 di una riga."""
    contenuto = json.dumps([prec, n, evento], sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(contenuto.encode('utf-8')).hexdigest()

def aggiungi(percorso, evento):
    """Aggiunge un evento al registro e restituisce la riga aggiunta."""
    if not isinstance(evento, dict):
        raise TypeError("L'evento deve essere un dizionario")
    
    # Verifica l'integrità del file esistente prima di procedere
    verifica_file = verifica(percorso)
    if not verifica_file[0]:
        raise ValueError("Il registro è rovinato")
    
    # Leggi le righe esistenti per calcolare il numero della nuova riga
    righe = []
    if os.path.exists(percorso):
        with open(percorso, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        righe.append(json.loads(line))
                    except json.JSONDecodeError:
                        raise ValueError("Il registro è rovinato")
    
    # Calcola il numero della nuova riga
    n = len(righe) + 1
    
    # Determina il valore di prec
    if n == 1:
        prec = GENESI
    else:
        prec = righe[-1]["impronta"]
    
    # Calcola l'impronta
    impronta_evento = impronta(prec, n, evento)
    
    # Crea la nuova riga
    nuova_riga = {
        "n": n,
        "prec": prec,
        "evento": evento,
        "impronta": impronta_evento
    }
    
    # Scrivi la riga nel file
    with open(percorso, 'a', encoding='utf-8') as f:
        f.write(json.dumps(nuova_riga, ensure_ascii=False) + '\n')
    
    return nuova_riga

def leggi(percorso):
    """Legge tutte le righe del registro e restituisce una lista di dizionari."""
    if not os.path.exists(percorso):
        return []
    
    righe = []
    with open(percorso, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    riga = json.loads(line)
                    # Verifica che la riga sia un dizionario
                    if not isinstance(riga, dict):
                        raise ValueError("Il registro è rovinato")
                    righe.append(riga)
                except json.JSONDecodeError:
                    raise ValueError("Il registro è rovinato")
    
    return righe

def verifica(percorso):
    """Verifica l'integrità della catena di impronte."""
    if not os.path.exists(percorso):
        return (True, None)
    
    righe = []
    with open(percorso, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    riga = json.loads(line)
                    # Verifica che la riga sia un dizionario
                    if not isinstance(riga, dict):
                        return (False, len(righe) + 1)
                    righe.append(riga)
                except json.JSONDecodeError:
                    return (False, len(righe) + 1)
    
    # Verifica ogni riga
    for i, riga in enumerate(righe):
        n = i + 1
        
        # Controlla che il numero sia corretto
        if riga.get("n") != n:
            return (False, n)
        
        # Determina il valore di prec
        if n == 1:
            prec = GENESI
        else:
            prec = righe[i-1]["impronta"]
        
        # Controlla che prec sia corretto
        if riga.get("prec") != prec:
            return (False, n)
        
        # Calcola l'impronta e verifica che sia corretta
        evento = riga.get("evento")
        if not isinstance(evento, dict):
            return (False, n)
            
        calcolata = impronta(prec, n, evento)
        if riga.get("impronta") != calcolata:
            return (False, n)
    
    return (True, None)