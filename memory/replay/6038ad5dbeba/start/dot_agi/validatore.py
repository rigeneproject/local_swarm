def giudica(dichiarazione, fonti_richieste, soglia=0.6):
    """
    Valuta se una dichiarazione merita l'esito VERIFICATO.
    
    Args:
        dichiarazione (dict): La dichiarazione da valutare
        fonti_richieste (list): Lista delle fonti che la prova deve coprire
        soglia (float): Soglia minima di confidenza per il verdetto VERIFICATO
    
    Returns:
        dict: Dizionario con chiavi "esito" (stringa) e "motivi" (lista di stringhe)
    """
    risultato = {"esito": "VERIFICATO", "motivi": []}
    
    # Regola 1: NON_CHIARO - dichiarazione non è un dizionario
    if not isinstance(dichiarazione, dict):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["La dichiarazione non è un dizionario"]
        return risultato
    
    # Verifica che le chiavi obbligatorie siano presenti
    if "stato" not in dichiarazione:
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["Manca la chiave 'stato'"]
        return risultato
        
    if "confidenza" not in dichiarazione:
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["Manca la chiave 'confidenza'"]
        return risultato
        
    if "evidenze" not in dichiarazione:
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["Manca la chiave 'evidenze'"]
        return risultato
    
    # Regola 1: NON_CHIARO - stato non è uno dei due valori
    if dichiarazione["stato"] not in ("SUPERATO", "FALLITO"):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["Lo stato deve essere 'SUPERATO' o 'FALLITO'"]
        return risultato
    
    # Regola 1: NON_CHIARO - confidenza non è un numero o è fuori da 0..1
    # La confidenza deve essere un numero (non una stringa) e compreso tra 0 e 1
    if not isinstance(dichiarazione["confidenza"], (int, float)):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["La confidenza deve essere un numero"]
        return risultato
    
    # Controlla che non sia un valore speciale come NaN o che non sia un booleano
    try:
        confidenza = float(dichiarazione["confidenza"])
        if not (0 <= confidenza <= 1) or confidenza != confidenza or isinstance(dichiarazione["confidenza"], bool):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["La confidenza deve essere un numero tra 0 e 1"]
            return risultato
    except (ValueError, TypeError):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["La confidenza deve essere un numero"]
    
    # Regola 1: NON_CHIARO - evidenze non è una lista di dizionari con fonte e citazione stringhe
    if not isinstance(dichiarazione["evidenze"], list):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["Le evidenze devono essere una lista"]
        return risultato
    
    for evidenza in dichiarazione["evidenze"]:
        if not isinstance(evidenza, dict):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["Ogni evidenza deve essere un dizionario"]
            return risultato
        if "fonte" not in evidenza or "citazione" not in evidenza:
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["Ogni evidenza deve avere le chiavi 'fonte' e 'citazione'"]
            return risultato
        if not isinstance(evidenza["fonte"], str) or not isinstance(evidenza["citazione"], str):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["Fonte e citazione devono essere stringhe"]
            return risultato
    
    # Regola 1: NON_CHIARO - lacune è presente ma non è una lista di stringhe
    if "lacune" in dichiarazione:
        if dichiarazione["lacune"] is None:
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["Le lacune devono essere una lista"]
            return risultato
        if not isinstance(dichiarazione["lacune"], list):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["Le lacune devono essere una lista"]
            return risultato
        for lacuna in dichiarazione["lacune"]:
            if not isinstance(lacuna, str):
                risultato["esito"] = "NON_CHIARO"
                risultato["motivi"] = ["Ogni lacuna deve essere una stringa"]
                return risultato
    
    # Regola 1: NON_CHIARO - fonti_richieste non è una lista di stringhe
    if not isinstance(fonti_richieste, list):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"] = ["Le fonti richieste devono essere una lista"]
        return risultato
    for fonte in fonti_richieste:
        if not isinstance(fonte, str):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"] = ["Ogni fonte richiesta deve essere una stringa"]
            return risultato
    
    # Regola 2: FALLITO_VERIFICATO - stato è FALLITO e c'è almeno un'evidenza con citazione non vuota
    if dichiarazione["stato"] == "FALLITO":
        for evidenza in dichiarazione["evidenze"]:
            if evidenza["citazione"].strip():
                risultato["esito"] = "FALLITO_VERIFICATO"
                risultato["motivi"] = ["Fallimento provato"]
                return risultato
    
    # Regola 3: NON_VERIFICATO - stato è FALLITO senza evidenze con citazione non vuota
    ha_evidenza_con_citazione = any(evidenza["citazione"].strip() for evidenza in dichiarazione["evidenze"])
    if dichiarazione["stato"] == "FALLITO" and not ha_evidenza_con_citazione:
        risultato["esito"] = "NON_VERIFICATO"
        risultato["motivi"] = ["Fallimento senza prova"]
        return risultato
    
    # Regola 4: LACUNA - lacune contiene almeno una stringa non vuota o fonti richieste non coperte
    if "lacune" in dichiarazione and dichiarazione["lacune"] is not None:
        # Controlla se ci sono lacune non vuote
        for lacuna in dichiarazione["lacune"]:
            if isinstance(lacuna, str) and lacuna.strip():
                # Se c'è un fallimento provato, la lacuna non conta
                if dichiarazione["stato"] == "FALLITO":
                    # Controlla se esiste una prova (citazione non vuota)
                    for evidenza in dichiarazione["evidenze"]:
                        if evidenza["citazione"].strip():
                            # Fallimento provato ha priorità su lacuna
                            return risultato
                # Se c'è una lacuna non vuota, ma non è un fallimento provato,
                # controlliamo se la fonte richiesta è coperta
                risultato["esito"] = "LACUNA"
                # Inseriamo una lista di motivi che include le fonti mancanti
                motivi = []
                if fonti_richieste:
                    fonti_coperte = set()
                    for evidenza in dichiarazione["evidenze"]:
                        if evidenza["citazione"].strip():
                            fonti_coperte.add(evidenza["fonte"].strip())
                    
                    fonti_richieste_normalizzate = [f.strip() for f in fonti_richieste]
                    fonti_non_coperte = []
                    for fonte in fonti_richieste_normalizzate:
                        if fonte not in fonti_coperte:
                            fonti_non_coperte.append(fonte)
                    
                    if fonti_non_coperte:
                        motivi.extend([f"Fonte non coperta: {fonte}" for fonte in fonti_non_coperte])
                
                # Aggiungiamo anche la lacuna come motivo
                motivi.append("Ci sono lacune non vuote")
                risultato["motivi"] = motivi
                return risultato
    
    # Controlla se tutte le fonti richieste sono coperte
    fonti_coperte = set()
    for evidenza in dichiarazione["evidenze"]:
        # Una citazione è considerata non vuota se dopo strip() ha lunghezza > 0
        if evidenza["citazione"].strip():
            fonti_coperte.add(evidenza["fonte"].strip())
    
    # Se ci sono fonti richieste, controlla che siano coperte
    if fonti_richieste:
        fonti_richieste_normalizzate = [f.strip() for f in fonti_richieste]
        
        fonti_non_coperte = []
        for fonte in fonti_richieste_normalizzate:
            if fonte not in fonti_coperte:
                fonti_non_coperte.append(fonte)
        
        if fonti_non_coperte:
            risultato["esito"] = "LACUNA"
            risultato["motivi"] = [f"Fonte non coperta: {fonte}" for fonte in fonti_non_coperte]
            return risultato
    
    # Regola 5: NON_VERIFICATO - nessuna evidenza con citazione non vuota o confidenza minore della soglia
    ha_evidenza_con_citazione = any(evidenza["citazione"].strip() for evidenza in dichiarazione["evidenze"])
    
    if not ha_evidenza_con_citazione or confidenza < soglia:
        risultato["esito"] = "NON_VERIFICATO"
        # Aggiungiamo un motivo non vuoto
        if not ha_evidenza_con_citazione:
            risultato["motivi"] = ["Nessuna evidenza con citazione non vuota"]
        else:
            risultato["motivi"] = ["Confidenza minore della soglia"]
        return risultato
    
    # Regola 6: VERIFICATO - in tutti gli altri casi
    return risultato