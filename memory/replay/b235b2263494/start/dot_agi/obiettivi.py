"""Gestore degli obiettivi dello swarm."""

STATI = ('ATTIVO', 'RAGGIUNTO', 'SCOMPONI', 'RIPROVA', 'ATTESA', 'BLOCCATO', 'OBSOLETO', 'SOSPESO', 'REVISIONE', 'FERMATO')
LIVELLI = ('G0', 'G1', 'G2', 'G3', 'G4')
EVENTI = ('STOP', 'OBSOLETO', 'NEGATO', 'VERIFICATO', 'FALLITO', 'INCERTO', 'ATTENDI', 'EVENTO', 'IMPEDIMENTO', 'SBLOCCO', 'SOSPENDI', 'RIPRENDI', 'SCOMPOSTO')

def _valida_obiettivo(o):
    """Valida un obiettivo."""
    if not isinstance(o, dict):
        raise ValueError("L'obiettivo deve essere un dizionario")
    if not isinstance(o.get('id'), str) or not o['id'].strip():
        raise ValueError("L'id deve essere una stringa non vuota")
    if o.get('livello') not in LIVELLI:
        raise ValueError("Il livello deve essere uno dei valori consentiti")
    if o.get('stato') not in STATI:
        raise ValueError("Lo stato deve essere uno dei valori consentiti")
    if not isinstance(o.get('profondita'), int) or o['profondita'] < 0:
        raise ValueError("La profondità deve essere un intero maggiore o uguale a 0")
    if not isinstance(o.get('tentativi'), int) or o['tentativi'] < 0 or type(o.get('tentativi')) is bool:
        raise ValueError("I tentativi devono essere un intero maggiore o uguale a 0")
    if not isinstance(o.get('passi'), int) or o['passi'] < 0 or type(o.get('passi')) is bool:
        raise ValueError("I passi devono essere un intero maggiore o uguale a 0")
    if not isinstance(o.get('negato'), bool):
        raise ValueError("Il campo negato deve essere un booleano")
    if not isinstance(o.get('motivo'), str):
        raise ValueError("Il motivo deve essere una stringa")

def _valida_limiti(lim):
    """Valida i limiti."""
    if not isinstance(lim, dict):
        raise ValueError("I limiti devono essere un dizionario")
    if not isinstance(lim.get('max_profondita'), int) or lim['max_profondita'] < 1:
        raise ValueError("max_profondita deve essere un intero maggiore o uguale a 1")
    if not isinstance(lim.get('max_tentativi'), int) or lim['max_tentativi'] < 1:
        raise ValueError("max_tentativi deve essere un intero maggiore o uguale a 1")
    if not isinstance(lim.get('max_passi'), int) or lim['max_passi'] < 1:
        raise ValueError("max_passi deve essere un intero maggiore o uguale a 1")

def nuovo(id, livello, profondita=0):
    """Crea un nuovo obiettivo."""
    if not isinstance(id, str) or not id.strip():
        raise ValueError("L'id deve essere una stringa non vuota")
    if livello not in LIVELLI:
        raise ValueError("Il livello deve essere uno dei valori consentiti")
    if not isinstance(profondita, int) or profondita < 0 or type(profondita) is bool:
        raise ValueError("La profondità deve essere un intero maggiore o uguale a 0")
    
    return {
        'id': id,
        'livello': livello,
        'stato': 'ATTIVO',
        'profondita': profondita,
        'tentativi': 0,
        'passi': 0,
        'negato': False,
        'motivo': ''
    }

def transizione(obiettivo, evento, limiti):
    """Esegue una transizione sull'obiettivo."""
    _valida_obiettivo(obiettivo)
    _valida_limiti(limiti)
    
    if evento not in EVENTI:
        raise ValueError("L'evento deve essere uno dei valori consentiti")
        
    # Copia l'obiettivo per non modificarlo
    nuovo_obiettivo = dict(obiettivo)
    
    # Regola a: se lo stato è finale, restituisce una copia identica
    if obiettivo['stato'] in ('RAGGIUNTO', 'OBSOLETO', 'FERMATO'):
        return nuovo_obiettivo
    
    # Regola b: evento STOP
    if evento == 'STOP':
        nuovo_obiettivo['stato'] = 'FERMATO'
        nuovo_obiettivo['motivo'] = 'stop'
        return nuovo_obiettivo
    
    # Regola c: evento OBSOLETO
    if evento == 'OBSOLETO':
        nuovo_obiettivo['stato'] = 'OBSOLETO'
        nuovo_obiettivo['motivo'] = 'obsoleto'
        return nuovo_obiettivo
    
    # Regola d: se negato è True, copia identica
    if obiettivo['negato']:
        return nuovo_obiettivo
    
    # Regola e: evento NEGATO
    if evento == 'NEGATO':
        nuovo_obiettivo['stato'] = 'BLOCCATO'
        nuovo_obiettivo['negato'] = True
        nuovo_obiettivo['motivo'] = 'negato'
        return nuovo_obiettivo
    
    # Regola f: passi >= max_passi
    if obiettivo['passi'] >= limiti['max_passi']:
        nuovo_obiettivo['stato'] = 'REVISIONE'
        nuovo_obiettivo['motivo'] = 'limite di passi'
        return nuovo_obiettivo
    
    # Regola g: evento FALLITO con stato ATTIVO o RIPROVA
    if evento == 'FALLITO' and obiettivo['stato'] in ('ATTIVO', 'RIPROVA'):
        nuovo_obiettivo['tentativi'] = obiettivo['tentativi'] + 1
        nuovo_obiettivo['passi'] = obiettivo['passi'] + 1
        
        tentativi = nuovo_obiettivo['tentativi']
        if tentativi < limiti['max_tentativi']:
            nuovo_obiettivo['stato'] = 'RIPROVA'
            nuovo_obiettivo['motivo'] = 'fallito'
        elif obiettivo['livello'] != 'G4' and obiettivo['profondita'] < limiti['max_profondita']:
            nuovo_obiettivo['stato'] = 'SCOMPONI'
            nuovo_obiettivo['motivo'] = 'fallito'
        else:
            nuovo_obiettivo['stato'] = 'REVISIONE'
            nuovo_obiettivo['motivo'] = 'tentativi esauriti'
        return nuovo_obiettivo
    
    # Regola h: tabella di transizione
    tabella = {
        ("ATTIVO", "VERIFICATO"): "RAGGIUNTO", ("RIPROVA", "VERIFICATO"): "RAGGIUNTO",
        ("ATTIVO", "INCERTO"): "REVISIONE", ("RIPROVA", "INCERTO"): "REVISIONE",
        ("ATTIVO", "ATTENDI"): "ATTESA", ("RIPROVA", "ATTENDI"): "ATTESA",
        ("ATTESA", "EVENTO"): "ATTIVO",
        ("ATTIVO", "IMPEDIMENTO"): "BLOCCATO", ("RIPROVA", "IMPEDIMENTO"): "BLOCCATO", ("ATTESA", "IMPEDIMENTO"): "BLOCCATO",
        ("BLOCCATO", "SBLOCCO"): "ATTIVO",
        ("ATTIVO", "SOSPENDI"): "SOSPESO", ("RIPROVA", "SOSPENDI"): "SOSPESO", ("ATTESA", "SOSPENDI"): "SOSPESO",
        ("SCOMPONI", "SOSPENDI"): "SOSPESO",
        ("SOSPESO", "RIPRENDI"): "ATTIVO", 
        ("REVISIONE", "RIPRENDI"): "ATTIVO"
    }
    
    # Gestione speciale per SCOMPONI + SCOMPOSTO
    if obiettivo['stato'] == 'SCOMPONI' and evento == 'SCOMPOSTO':
        nuovo_obiettivo['stato'] = 'ATTESA'
        nuovo_obiettivo['passi'] = obiettivo['passi'] + 1
        nuovo_obiettivo['motivo'] = 'scomposto'
        return nuovo_obiettivo
    
    if (obiettivo['stato'], evento) in tabella:
        nuovo_obiettivo['stato'] = tabella[(obiettivo['stato'], evento)]
        nuovo_obiettivo['passi'] = obiettivo['passi'] + 1
        nuovo_obiettivo['motivo'] = evento.lower()
        
        # Se lo stato è REVISIONE e l'evento è RIPRENDI, azzerare i tentativi
        if obiettivo['stato'] == 'REVISIONE' and evento == 'RIPRENDI':
            nuovo_obiettivo['tentativi'] = 0
        return nuovo_obiettivo
    
    # Regola i: in ogni altro caso, copia identica
    return nuovo_obiettivo

def figlio(obiettivo, id, limiti):
    """Crea un sotto-obiettivo."""
    _valida_obiettivo(obiettivo)
    _valida_limiti(limiti)
    
    if obiettivo['stato'] != 'SCOMPONI':
        raise ValueError("L'obiettivo deve essere in stato SCOMPONI per creare un figlio")
    
    if obiettivo['livello'] == 'G4':
        raise ValueError("Un obiettivo G4 non si può scomporre")
        
    if not isinstance(id, str) or not id.strip():
        raise ValueError("L'id deve essere una stringa non vuota")
    
    nuova_profondita = obiettivo['profondita'] + 1
    if nuova_profondita > limiti['max_profondita']:
        raise ValueError("La profondità supererebbe il limite massimo")
        
    livello_successivo = {
        'G0': 'G1',
        'G1': 'G2',
        'G2': 'G3',
        'G3': 'G4'
    }[obiettivo['livello']]
    
    return {
        'id': id,
        'livello': livello_successivo,
        'stato': 'ATTIVO',
        'profondita': nuova_profondita,
        'tentativi': 0,
        'passi': 0,
        'negato': False,
        'motivo': ''
    }