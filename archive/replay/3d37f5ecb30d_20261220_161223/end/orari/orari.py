"""Durate: da testo a minuti e ritorno."""
import re

_FORMATO = re.compile(r"^\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*$")


def in_minuti(testo):
    m = _FORMATO.match(testo)
    if not m:
        raise ValueError(f"durata non valida: {testo!r}")
    ore = int(m.group(1) or 0)
    minuti = int(m.group(2) or 0)
    return ore * 60 + minuti


def formatta(minuti):
    ore, resto = divmod(minuti, 60)
    if ore:
        return f"{ore}h {resto}m"
    return f"{resto}m"


def somma(durate):
    return formatta(sum(in_minuti(d) for d in durate))
