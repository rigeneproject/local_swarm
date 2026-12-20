"""Movimenti di cassa: saldo, totali per mese, uscita piu' grande."""
from decimal import Decimal


def saldo(movimenti):
    totale = Decimal("0")
    for m in movimenti:
        if m["tipo"] == "entrata":
            totale += Decimal(m["importo"])
        elif m["tipo"] == "uscita":
            totale -= Decimal(m["importo"])
        else:
            raise ValueError("Tipo di movimento sconosciuto")
    return totale


def per_mese(movimenti):
    mesi = {}
    for m in movimenti:
        chiave = m["data"][:7]  # anno-mese
        valore = Decimal(m["importo"]) if m["tipo"] == "entrata" else -Decimal(m["importo"])
        mesi[chiave] = mesi.get(chiave, Decimal("0")) + valore
    return mesi


def maggiore_uscita(movimenti):
    uscite = [m for m in movimenti if m["tipo"] == "uscita"]
    if not uscite:
        return None
    return max(uscite, key=lambda m: Decimal(m["importo"]))
