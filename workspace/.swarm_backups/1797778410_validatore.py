def giudica(dichiarazione, fonti_richieste, soglia=0.6):
    """
    Valuta se una dichiarazione merita l'esito VERIFICATO.
    
    Args:
        dichiarazione (dict): La dichiarazione da valutare
        fonti_richieste (list): Lista delle fonti richieste
        soglia (float): Soglia minima di confidenza
        
    Returns:
        dict: Dizionario con chiavi 'esito' (stringa) e 'motivi' (lista di stringhe)
    """
    risultato = {"esito": "VERIFICATO", "motivi": []}
    
    # 1. Controllo forma della dichiarazione
    if not isinstance(dichiarazione, dict):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("La dichiarazione non è un dizionario")
        return risultato
    
    if "stato" not in dichiarazione or dichiarazione["stato"] not in ["SUPERATO", "FALLITO"]:
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("Lo stato non è SUPERATO o FALLITO")
        return risultato
    
    if "confidenza" not in dichiarazione:
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("La confidenza non è presente")
        return risultato
        
    # Controllo che la confidenza sia un numero (non una stringa) e non un booleano
    if not isinstance(dichiarazione["confidenza"], (int, float)):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("La confidenza non è un numero valido")
        return risultato
    
    # I booleani non sono accettati come confidenza
    if isinstance(dichiarazione["confidenza"], bool):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("La confidenza non è un numero valido")
        return risultato
    
    try:
        confidenza = float(dichiarazione["confidenza"])
        if confidenza < 0 or confidenza > 1:
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"].append("La confidenza non è un numero compreso tra 0 e 1")
            return risultato
    except (ValueError, TypeError):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("La confidenza non è un numero valido")
        return risultato
    
    if "evidenze" not in dichiarazione or not isinstance(dichiarazione["evidenze"], list):
        risultato["esito"] = "NON_CHIARO"
        risultato["motivi"].append("Le evidenze non sono una lista")
        return risultato
        
    for evidenza in dichiarazione["evidenze"]:
        if not isinstance(evidenza, dict) or "fonte" not in evidenza or "citazione" not in evidenza:
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"].append("Una delle evidenze non è un dizionario con fonte e citazione")
            return risultato
        if not isinstance(evidenza["fonte"], str) or not isinstance(evidenza["citazione"], str):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"].append("La fonte o la citazione non sono stringhe")
            return risultato
    
    if "lacune" in dichiarazione:
        if not isinstance(dichiarazione["lacune"], list):
            risultato["esito"] = "NON_CHIARO"
            risultato["motivi"].append("Le lacune non sono una lista")
            return risultato
        for l in dichiarazione["lacune"]:
            if not isinstance(l, str):
                risultato["esito"] = "NON_CHIARO"
                risultato["motivi"].append("Una delle lacune non è una stringa")
                return risultato
    
    # 2. Fallimento provato
    if dichiarazione["stato"] == "FALLITO":
        # Controlla se c'è almeno un'evidenza con citazione non vuota
        evidenze_con_citazioni = [e for e in dichiarazione["evidenze"] 
                                  if e["citazione"].strip()]
        if evidenze_con_citazioni:
            risultato["esito"] = "FALLITO_VERIFICATO"
            risultato["motivi"] = ["Il fallimento è stato verificato"]
            return risultato
        else:
            # Se è un FALLITO ma non ci sono prove, deve essere NON_VERIFICATO
            risultato["esito"] = "NON_VERIFICATO"
            risultato["motivi"].append("Fallimento senza prove")
            return risultato
    
    # 3. Controllo lacune
    if "lacune" in dichiarazione and dichiarazione["lacune"] is not None:
        # Verifica se ci sono lacune non vuote (solo stringhe non vuote)
        lacune_non_vuote = [l for l in dichiarazione["lacune"] if isinstance(l, str) and l.strip()]
        if lacune_non_vuote:
            risultato["esito"] = "LACUNA"
            risultato["motivi"].append("Ci sono lacune non vuote")
            return risultato
    
    # 4. Controllo fonti richieste
    evidenze_con_fonti = {}
    for evidenza in dichiarazione["evidenze"]:
        fonte = evidenza["fonte"].strip()
        if fonte not in evidenze_con_fonti:
            evidenze_con_fonti[fonte] = []
        evidenze_con_fonti[fonte].append(evidenza)
    
    fonti_coperte = set()
    for fonte in fonti_richieste:
        fonte_stripped = fonte.strip()
        if fonte_stripped in evidenze_con_fonti:
            # Controlla se almeno una delle evidenze per questa fonte ha citazione non vuota
            for evidenza in evidenze_con_fonti[fonte_stripped]:
                if evidenza["citazione"].strip():
                    fonti_coperte.add(fonte_stripped)
                    break
    
    fonti_non_coperte = set(fonti_richieste) - fonti_coperte
    fonti_non_coperte = {f.strip() for f in fonti_non_coperte}
    
    if fonti_non_coperte:
        risultato["esito"] = "LACUNA"
        motivi_lacuna = []
        for fonte in fonti_non_coperte:
            motivi_lacuna.append(f"La fonte '{fonte}' non è coperta")
        risultato["motivi"] = motivi_lacuna
        return risultato
    
    # 5. Controllo evidenze e confidenza
    evidenze_con_citazioni = [e for e in dichiarazione["evidenze"] if e["citazione"].strip()]
    
    if not evidenze_con_citazioni:
        risultato["esito"] = "NON_VERIFICATO"
        risultato["motivi"].append("Nessuna evidenza con citazione non vuota")
        return risultato
    
    if float(dichiarazione["confidenza"]) < soglia:
        risultato["esito"] = "NON_VERIFICATO"
        risultato["motivi"].append("Confidenza inferiore alla soglia")
        return risultato
    
    # Se siamo arrivati qui, è VERIFICATO
    return risultato