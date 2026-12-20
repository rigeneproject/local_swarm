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
    # Regola 1: NON_CHIARO - dichiarazione non è un dizionario
    if not isinstance(dichiarazione, dict):
        return {
            "esito": "NON_CHIARO",
            "motivi": ["La dichiarazione non è un dizionario"]
        }
    
    # Controlla che tutti i campi obbligatori siano presenti
    if "stato" not in dichiarazione:
        return {
            "esito": "NON_CHIARO",
            "motivi": ["Campo 'stato' mancante"]
        }
        
    if "confidenza" not in dichiarazione:
        return {
            "esito": "NON_CHIARO",
            "motivi": ["Campo 'confidenza' mancante"]
        }
        
    if "evidenze" not in dichiarazione:
        return {
            "esito": "NON_CHIARO",
            "motivi": ["Campo 'evidenze' mancante"]
        }
    
    # Regola 1: NON_CHIARO - stato non è uno dei due valori
    stato = dichiarazione["stato"]
    if stato not in ["SUPERATO", "FALLITO"]:
        return {
            "esito": "NON_CHIARO",
            "motivi": ["Lo stato deve essere 'SUPERATO' o 'FALLITO'"]
        }
    
    # Regola 1: NON_CHIARO - confidenza non è un numero o è fuori da 0..1
    confidenza = dichiarazione["confidenza"]
    if not isinstance(confidenza, (int, float)):
        return {
            "esito": "NON_CHIARO",
            "motivi": ["La confidenza deve essere un numero"]
        }
    
    # Verifica che non sia un booleano (True/False) che è considerato un numero in Python
    if isinstance(confidenza, bool):
        return {
            "esito": "NON_CHIARO",
            "motivi": ["La confidenza deve essere un numero reale compreso tra 0 e 1"]
        }
    
    if not (0 <= confidenza <= 1):
        return {
            "esito": "NON_CHIARO",
            "motivi": ["La confidenza deve essere compresa tra 0 e 1"]
        }
    
    # Regola 1: NON_CHIARO - evidenze non è una lista di dizionari con fonte e citazione stringhe
    evidenze = dichiarazione["evidenze"]
    if not isinstance(evidenze, list):
        return {
            "esito": "NON_CHIARO",
            "motivi": ["Il campo 'evidenze' deve essere una lista"]
        }
    
    for i, evidenza in enumerate(evidenze):
        if not isinstance(evidenza, dict):
            return {
                "esito": "NON_CHIARO",
                "motivi": [f"L'evidenza {i} non è un dizionario"]
            }
        
        if "fonte" not in evidenza or "citazione" not in evidenza:
            return {
                "esito": "NON_CHIARO",
                "motivi": [f"L'evidenza {i} deve contenere 'fonte' e 'citazione'"]
            }
        
        if not isinstance(evidenza["fonte"], str) or not isinstance(evidenza["citazione"], str):
            return {
                "esito": "NON_CHIARO",
                "motivi": [f"L'evidenza {i} deve avere 'fonte' e 'citazione' come stringhe"]
            }
    
    # Regola 1: NON_CHIARO - lacune non è una lista di stringhe
    lacune = dichiarazione.get("lacune", None)
    if lacune is not None and not isinstance(lacune, list):
        return {
            "esito": "NON_CHIARO",
            "motivi": ["Il campo 'lacune' deve essere una lista"]
        }
    
    if lacune is not None:
        for i, lacuna in enumerate(lacune):
            if not isinstance(lacuna, str):
                return {
                    "esito": "NON_CHIARO",
                    "motivi": [f"La lacuna {i} non è una stringa"]
                }
    
    # Regola 2: FALLITO_VERIFICATO - stato è FALLITO e c'è almeno un'evidenza con citazione non vuota
    if stato == "FALLITO":
        for evidenza in evidenze:
            citazione = evidenza["citazione"].strip()
            if citazione:  # Se la citazione non è vuota
                return {
                    "esito": "FALLITO_VERIFICATO",
                    "motivi": ["Il fallimento è stato verificato"]
                }
    
    # Regola 4: LACUNA - lacune contiene almeno una stringa non vuota
    if lacune is not None:
        for lacuna in lacune:
            if lacuna.strip():  # Se la lacuna non è vuota (dopo strip)
                return {
                    "esito": "LACUNA",
                    "motivi": ["Ci sono lacune non verificate"]
                }
    
    # Regola 4: LACUNA - almeno una delle fonti richieste non è coperta
    # Solo se ci sono evidenze e lo stato non è FALLITO, controlla le fonti
    if evidenze and stato != "FALLITO":
        fonti_coperte = set()
        for evidenza in evidenze:
            fonte = evidenza["fonte"].strip()
            citazione = evidenza["citazione"].strip()
            if citazione:  # Se la citazione non è vuota, considera la fonte coperta
                fonti_coperte.add(fonte)
        
        fonti_richieste_set = set(fonti_richieste)
        fonti_non_coperte = fonti_richieste_set - fonti_coperte
        
        if fonti_non_coperte:
            motivi = []
            for fonte in fonti_non_coperte:
                motivi.append(f"La fonte '{fonte}' non è coperta")
            return {
                "esito": "LACUNA",
                "motivi": motivi
            }
    elif not evidenze and stato != "FALLITO":
        # Se non ci sono evidenze e lo stato non è FALLITO, allora è una lacuna
        if fonti_richieste:
            return {
                "esito": "LACUNA",
                "motivi": [f"La fonte '{fonti_richieste[0]}' non è coperta"] if len(fonti_richieste) == 1 else 
                         [f"Le fonti {', '.join(fonti_richieste)} non sono coperte"]
            }
    
    # Regola 5: NON_VERIFICATO - nessuna evidenza con citazione non vuota o confidenza minore della soglia
    if not any(evidenza["citazione"].strip() for evidenza in evidenze):
        return {
            "esito": "NON_VERIFICATO",
            "motivi": ["Non ci sono prove sufficienti"]
        }
    
    if confidenza < soglia:
        return {
            "esito": "NON_VERIFICATO",
            "motivi": ["La confidenza è inferiore alla soglia richiesta"]
        }
    
    # Regola 6: VERIFICATO - in tutti gli altri casi
    return {
        "esito": "VERIFICATO",
        "motivi": []
    }