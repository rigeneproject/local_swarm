"""Durate: da testo a minuti e ritorno."""
import re

_FORMATO = re.compile(r"^\s*(?:(\d+)(?::(\d+))?\s*h)?\s*(?:(\d+)\s*m)?\s*$")


def in_minuti(testo):
    if not testo or not testo.strip():
        raise ValueError(f"durata non valida: {testo!r}")
    m = _FORMATO.match(testo)
    if not m:
        raise ValueError(f"durata non valida: {testo!r}")
    
    ore = int(m.group(1) or 0)
    minuti = int(m.group(2) or 0)
    
    # Se è specificato il gruppo 2 (minuti), controlla che siano tra 0 e 59
    if m.group(2) is not None:
        if minuti < 0 or minuti > 59:
            raise ValueError(f"durata non valida: {testo!r}")
    
    # Se è specificato il gruppo 1 (ore) e il gruppo 2 (minuti), allora la regex è corretta
    if m.group(1) is not None and m.group(2) is not None:
        return ore * 60 + minuti
    elif m.group(1) is not None and m.group(2) is None:
        # Solo ore, es. "2h"
        return ore * 60
    elif m.group(1) is None and m.group(2) is not None:
        # Solo minuti, es. "90m"
        return minuti
    else:
        # Nessuno specificato, ma la regex lo permette, quindi restituisce 0
        return 0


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
