"""Durate: da testo a minuti e ritorno."""
import re

def in_minuti(testo):
    if not testo or not testo.strip():
        raise ValueError(f"durata non valida: {testo!r}")
    
    # Gestione del formato con due punti (es. "1:30")
    if ':' in testo:
        match = re.match(r'^\s*(\d+):(\d{2})\s*$', testo)
        if not match:
            raise ValueError(f"durata non valida: {testo!r}")
        ore = int(match.group(1))
        minuti = int(match.group(2))
        if minuti < 0 or minuti > 59:
            raise ValueError(f"durata non valida: {testo!r}")
        return ore * 60 + minuti
    
    # Gestione del formato con h e m (es. "1h 30m", "2h", "90m", "1h30m")
    
    # Prima prova il formato senza spazio: "1h30m"
    match = re.match(r'^\s*(\d+)h(\d{2})\s*$', testo)
    if match:
        ore = int(match.group(1))
        minuti = int(match.group(2))
        # Controlla che i minuti siano tra 0 e 59
        if minuti < 0 or minuti > 59:
            raise ValueError(f"durata non valida: {testo!r}")
        return ore * 60 + minuti
    
    # Poi prova il formato con spazi o solo minuti: "90m", "1h 30m", "2h"
    # Gestione dei casi: "90m", "1h 30m", "2h", "1h30m"
    match = re.match(r'^\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*$', testo)
    if not match:
        raise ValueError(f"durata non valida: {testo!r}")
    
    # Estrai i valori
    ore_str = match.group(1)
    minuti_str = match.group(2)
    
    # Se non ci sono gruppi (nessun match), allora è un errore
    if ore_str is None and minuti_str is None:
        raise ValueError(f"durata non valida: {testo!r}")
    
    # Gestione del caso speciale "90m" (solo minuti senza ore)
    if ore_str is None and minuti_str is not None:
        # Solo minuti
        minuti = int(minuti_str)
        if minuti < 0 or minuti >= 60:
            raise ValueError(f"durata non valida: {testo!r}")
        return minuti
    
    # Se ci sono ore e minuti
    ore = int(ore_str)
    minuti = int(minuti_str) if minuti_str is not None else 0
    
    # Controlla che i minuti siano tra 0 e 59 se specificati
    if minuti_str is not None and (minuti < 0 or minuti > 59):
        raise ValueError(f"durata non valida: {testo!r}")
    
    return ore * 60 + minuti


def formatta(minuti):
    if minuti < 0:
        raise ValueError(f"durata non valida: {minuti!r}")
    ore, resto = divmod(minuti, 60)
    if ore and resto:
        return f"{ore}h {resto}m"
    elif ore:
        return f"{ore}h"
    else:
        return f"{resto}m"


def somma(durate):
    return formatta(sum(in_minuti(d) for d in durate))