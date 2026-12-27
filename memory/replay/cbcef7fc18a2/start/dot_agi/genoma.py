import json
import hashlib
import copy

def valida(g):
    """Restituisce una lista degli errori del genoma, vuota se valido."""
    errors = []
    
    # Verifica che g sia un dizionario
    if not isinstance(g, dict):
        return ["versione", "identita", "obiettivi", "limiti", "permessi"]
    
    # Verifica versione
    if 'versione' not in g:
        errors.append("versione")
    elif not isinstance(g['versione'], int) or g['versione'] < 1 or type(g['versione']) is bool:
        errors.append("versione")
    
    # Verifica identita
    if 'identita' not in g:
        errors.append("identita")
    elif not isinstance(g['identita'], str) or not g['identita'].strip():
        errors.append("identita")
    
    # Verifica obiettivi
    if 'obiettivi' not in g:
        errors.append("obiettivi")
    elif not isinstance(g['obiettivi'], dict):
        errors.append("obiettivi")
    else:
        obiettivi = g['obiettivi']
        # Controlla che siano presenti entrambe le chiavi G0 e G1
        if 'G0' not in obiettivi:
            errors.append("G0")
        elif not isinstance(obiettivi['G0'], list) or len(obiettivi['G0']) == 0:
            errors.append("G0")
        else:
            # Controlla che tutti gli elementi di G0 siano stringhe non vuote
            for item in obiettivi['G0']:
                if not isinstance(item, str) or not item.strip():
                    errors.append("G0")
            
        if 'G1' not in obiettivi:
            errors.append("G1")
        elif not isinstance(obiettivi['G1'], list) or len(obiettivi['G1']) == 0:
            errors.append("G1")
        else:
            # Controlla che tutti gli elementi di G1 siano stringhe non vuote
            for item in obiettivi['G1']:
                if not isinstance(item, str) or not item.strip():
                    errors.append("G1")
    
    # Verifica limiti
    if 'limiti' not in g:
        errors.append("limiti")
    elif not isinstance(g['limiti'], dict):
        errors.append("limiti")
    else:
        limiti = g['limiti']
        # I limiti devono essere tutti presenti e validi
        required_limits = ['max_profondita', 'max_tentativi', 'max_passi']
        for limit in required_limits:
            if limit not in limiti:
                errors.append(limit)
            elif not isinstance(limiti[limit], int) or type(limiti[limit]) is bool:
                errors.append(limit)
            elif limit == 'max_profondita' and (limiti[limit] < 1 or limiti[limit] > 10):
                errors.append("max_profondita")
            elif limit == 'max_tentativi' and (limiti[limit] < 1 or limiti[limit] > 10):
                errors.append("max_tentativi")
            elif limit == 'max_passi' and (limiti[limit] < 1 or limiti[limit] > 1000):
                errors.append("max_passi")
    
    # Verifica permessi
    if 'permessi' not in g:
        errors.append("permessi")
    elif not isinstance(g['permessi'], list):
        errors.append("permessi")
    else:
        for item in g['permessi']:
            if not isinstance(item, str):
                errors.append("permessi")
    
    return errors

def impronta(g):
    """Restituisce l'impronta SHA-256 del genoma."""
    json_str = json.dumps(g, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(json_str.encode('utf-8')).hexdigest()

def modifica(g, campo, valore, approvata):
    """Restituisce un nuovo genoma con il campo modificato e versione incrementata."""
    if approvata is not True:
        raise PermissionError("Modifica non approvata")
    
    if campo == 'versione':
        raise ValueError("Impossibile modificare 'versione'")
    
    allowed_fields = ['identita', 'obiettivi', 'limiti', 'permessi']
    if campo not in allowed_fields:
        raise ValueError(f"Campo '{campo}' non valido")
    
    nuovo_genoma = copy.deepcopy(g)
    nuovo_genoma[campo] = valore
    
    # Incrementa versione
    nuovo_genoma['versione'] = g['versione'] + 1
    
    # Verifica che il nuovo genoma sia valido
    errors = valida(nuovo_genoma)
    if errors:
        raise ValueError(f"Genoma risultante non valido: {', '.join(errors)}")
    
    return nuovo_genoma

def carica(percorso):
    """Legge un file JSON e restituisce il genoma."""
    try:
        with open(percorso, 'r', encoding='utf-8') as f:
            g = json.load(f)
    except FileNotFoundError:
        # Lascia passare FileNotFoundError come richiesto
        raise
    except Exception as e:
        raise ValueError("File JSON non valido")
    
    # Verifica che il contenuto sia un dizionario (non una lista, stringa, ecc.)
    if not isinstance(g, dict):
        raise ValueError("File JSON non valido: il contenuto non è un dizionario")
    
    errors = valida(g)
    if errors:
        raise ValueError(f"Genoma non valido: {', '.join(errors)}")
    
    return g