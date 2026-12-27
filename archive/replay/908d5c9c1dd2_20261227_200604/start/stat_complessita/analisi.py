def media_turni(progetti):
    """
    Calcola la media dei turni per i progetti.
    
    :param progetti: Lista di dizionari con i dati dei progetti
    :return: Media dei turni (float)
    """
    if not progetti:
        return 0
    
    total_turni = sum(progetto['turni'] for progetto in progetti)
    return total_turni / len(progetti)


def durata_media(progetti):
    """
    Calcola la durata media in secondi per i progetti.
    
    :param progetti: Lista di dizionari con i dati dei progetti
    :return: Durata media in secondi (float)
    """
    if not progetti:
        return 0
    
    total_durata = sum(progetto['durata'] for progetto in progetti)
    return total_durata / len(progetti)


def complessita(progetti):
    """
    Calcola un punteggio di complessità come somma dei turni moltiplicati per la durata.
    
    :param progetti: Lista di dizionari con i dati dei progetti
    :return: Punteggio complessità (float)
    """
    if not progetti:
        return 0
    
    total_complessita = sum(progetto['turni'] * progetto['durata'] for progetto in progetti)
    return total_complessita