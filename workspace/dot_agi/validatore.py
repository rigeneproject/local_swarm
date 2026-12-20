def giudica(dichiarazione, fonti_richieste, soglia=0.6):
    """
    Valuta se una dichiarazione merita l'esito VERIFICATO.
    
    Args:
        dichiarazione (dict): La dichiarazione da valutare
        fonti_richieste (list): Lista delle fonti richieste
        soglia (float): Soglia minima di confidenza (default 0.6)
        
    Returns:
        dict: Dizionario con chiavi "esito" (stringa) e "motivi" (lista di stringhe)
    """
    # Controllo base per la dichiarazione
    if not isinstance(dichiarazione, dict):
        return {"esito": "NON_CHIARO", "motivi": ["La dichiarazione non è un dizionario"]}
    
    # Verifica che i campi obbligatori siano presenti
    if "stato" not in dichiarazione:
        return {"esito": "NON_CHIARO", "motivi": ["Campo 'stato' mancante"]}
        
    if "confidenza" not in dichiarazione:
        return {"esito": "NON_CHIARO", "motivi": ["Campo 'confidenza' mancante"]}
        
    if "evidenze" not in dichiarazione:
        return {"esito": "NON_CHIARO", "motivi": ["Campo 'evidenze' mancante"]}
    
    # Verifica stato
    stato = dichiarazione["stato"]
    if stato not in ["SUPERATO", "FALLITO"]:
        return {"esito": "NON_CHIARO", "motivi": ["Lo stato deve essere 'SUPERATO' o 'FALLITO'"]}
    
    # Verifica confidenza
    confidenza = dichiarazione["confidenza"]
    if not isinstance(confidenza, (int, float)):
        return {"esito": "NON_CHIARO", "motivi": ["La confidenza deve essere un numero"]}
    
    if isinstance(confidenza, bool):
        return {"esito": "NON_CHIARO", "motivi": ["La confidenza deve essere un numero reale compreso tra 0 e 1"]}
        
    if not (0 <= confidenza <= 1):
        return {"esito": "NON_CHIARO", "motivi": ["La confidenza deve essere compresa tra 0 e 1"]}
    
    # Verifica evidenze
    evidenze = dichiarazione["evidenze"]
    if not isinstance(evidenze, list):
        return {"esito": "NON_CHIARO", "motivi": ["Il campo 'evidenze' deve essere una lista"]}
    
    for evidenza in evidenze:
        if not isinstance(evidenza, dict):
            return {"esito": "NON_CHIARO", "motivi": ["Ogni elemento di 'evidenze' deve essere un dizionario"]}
        if "fonte" not in evidenza or "citazione" not in evidenza:
            return {"esito": "NON_CHIARO", "motivi": ["Ogni elemento di 'evidenze' deve contenere 'fonte' e 'citazione'"]}
        if not isinstance(evidenza["fonte"], str) or not isinstance(evidenza["citazione"], str):
            return {"esito": "NON_CHIARO", "motivi": ["Le chiavi 'fonte' e 'citazione' devono essere stringhe"]}
    
    # Verifica lacune
    if "lacune" not in dichiarazione:
        return {"esito": "NON_CHIARO", "motivi": ["Campo 'lacune' mancante"]}
        
    lacune = dichiarazione["lacune"]
    if lacune is None:
        return {"esito": "NON_CHIARO", "motivi": ["Il campo 'lacune' deve essere una lista"]}
    
    if not isinstance(lacune, list):
        return {"esito": "NON_CHIARO", "motivi": ["Il campo 'lacune' deve essere una lista"]}
    
    for lacuna in lacune:
        if not isinstance(lacuna, str):
            return {"esito": "NON_CHIARO", "motivi": ["Ogni elemento di 'lacune' deve essere una stringa"]}
    
    # Verifica fonti_richieste
    if not isinstance(fonti_richieste, list):
        return {"esito": "NON_CHIARO", "motivi": ["Il campo 'fonti_richieste' deve essere una lista"]}
    
    for fonte in fonti_richieste:
        if not isinstance(fonte, str):
            return {"esito": "NON_CHIARO", "motivi": ["Ogni elemento di 'fonti_richieste' deve essere una stringa"]}
    
    # Regola 2: FALLITO_VERIFICATO - stato è FALLITO e c'è almeno un'evidenza con citazione non vuota
    if stato == "FALLITO":
        for evidenza in evidenze:
            citazione = evidenza["citazione"].strip()
            if citazione:  # Se la citazione non è vuota
                return {"esito": "FALLITO_VERIFICATO", "motivi": ["Il fallimento è stato verificato"]}
    
    # Regola 3: NON_VERIFICATO - stato è FALLITO senza evidenze con citazione non vuota
    if stato == "FALLITO":
        ha_evidenza_con_citazione = any(evidenza["citazione"].strip() for evidenza in evidenze)
        if not ha_evidenza_con_citazione:
            return {"esito": "NON_VERIFICATO", "motivi": ["Il fallimento non è stato verificato"]}
    
    # Controlla se ci sono evidenze con citazioni non vuote
    ha_evidenza_con_citazione = any(evidenza["citazione"].strip() for evidenza in evidenze)
    
    # Regola 5: NON_VERIFICATO - nessuna evidenza con citazione non vuota
    if not ha_evidenza_con_citazione:
        return {"esito": "NON_VERIFICATO", "motivi": ["Non ci sono prove sufficienti"]}
    
    # Regola 5: NON_VERIFICATO - confidenza minore della soglia
    if confidenza < soglia:
        return {"esito": "NON_VERIFICATO", "motivi": ["La confidenza è inferiore alla soglia richiesta"]}
    
    # Controlla le fonti richieste
    fonti_coperte = set()
    for evidenza in evidenze:
        fonte = evidenza["fonte"].strip()
        citazione = evidenza["citazione"].strip()
        if citazione:  # Se la citazione non è vuota, considera la fonte coperta
            fonti_coperte.add(fonte)
    
    # Controlla se tutte le fonti richieste sono coperte
    fonti_richieste_normalizzate = set(fonte.strip() for fonte in fonti_richieste)
    fonti_non_coperte = fonti_richieste_normalizzate - fonti_coperte
    
    # Regola 4: LACUNA - almeno una delle fonti richieste non è coperta
    if fonti_non_coperte:
        motivi = []
        for fonte in fonti_non_coperte:
            motivi.append(f"La fonte '{fonte}' non è coperta")
        return {"esito": "LACUNA", "motivi": motivi}
    
    # Regola 4: LACUNA - lacune contiene almeno una stringa non vuota
    for lacuna in lacune:
        if lacuna.strip():  # Se la lacuna non è vuota (dopo strip)
            motivi = ["Ci sono lacune non verificate"]
            # Aggiungi anche le fonti non coperte ai motivi
            for fonte in fonti_non_coperte:
                motivi.append(f"La fonte '{fonte}' non è coperta")
            return {"esito": "LACUNA", "motivi": motivi}
    
    # Regola 6: VERIFICATO - in tutti gli altri casi
    return {"esito": "VERIFICATO", "motivi": []}