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
    if m.group(2) is not None and (minuti < 0 or minuti > 59):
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
