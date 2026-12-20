def unisci(intervalli):
    """
    Unisce gli intervalli che si sovrappongono o si toccano.
    
    Args:
        intervalli: lista di tuple (inizio, fine) o liste [inizio, fine]
        
    Returns:
        lista di tuple (inizio, fine) degli intervalli uniti, ordinati
        
    Raises:
        ValueError: se un intervallo ha inizio > fine
    """
    if not intervalli:
        return []
    
    # Convertire tutti gli intervalli in tuple e verificare che siano validi
    converted = []
    for intervallo in intervalli:
        # Gestire sia liste che tuple
        if isinstance(intervallo, (list, tuple)):
            if len(intervallo) != 2:
                raise ValueError("Ogni intervallo deve avere esattamente 2 elementi")
            inizio, fine = intervallo
            if inizio > fine:
                raise ValueError("L'inizio di un intervallo non può essere maggiore della fine")
            converted.append((inizio, fine))
        else:
            raise ValueError("Ogni intervallo deve essere una lista o una tupla")
    
    # Ordinare gli intervalli per inizio
    converted.sort(key=lambda x: x[0])
    
    # Unire gli intervalli sovrapposti o adiacenti
    risultato = []
    for inizio, fine in converted:
        if not risultato or risultato[-1][1] < inizio:
            # Nessuna sovrapposizione, aggiungere nuovo intervallo
            risultato.append((inizio, fine))
        else:
            # C'è sovrapposizione o adiacenza, unire gli intervalli
            # Aggiornare la fine dell'ultimo intervallo unito
            risultato[-1] = (risultato[-1][0], max(risultato[-1][1], fine))
    
    return risultato


def totale(intervalli):
    """
    Calcola la somma delle lunghezze degli intervalli dopo l'unione.
    
    Args:
        intervalli: lista di tuple (inizio, fine) o liste [inizio, fine]
        
    Returns:
        int: somma delle lunghezze degli intervalli uniti
    """
    uniti = unisci(intervalli)
    return sum(fine - inizio for inizio, fine in uniti)


def buchi(intervalli):
    """
    Calcola gli spazi vuoti tra un intervallo unito e il successivo.
    
    Args:
        intervalli: lista di tuple (inizio, fine) o liste [inizio, fine]
        
    Returns:
        lista di tuple (inizio, fine) che rappresentano i buchi
    """
    uniti = unisci(intervalli)
    
    # Se non ci sono intervalli o un solo intervallo, non ci sono buchi
    if len(uniti) < 2:
        return []
    
    # Calcolare i buchi tra intervalli consecutivi
    buchi_result = []
    for i in range(len(uniti) - 1):
        _, fine_attuale = uniti[i]
        inizio_successivo, _ = uniti[i + 1]
        
        # Se c'è uno spazio tra gli intervalli
        if inizio_successivo > fine_attuale:
            buchi_result.append((fine_attuale, inizio_successivo))
    
    return buchi_result