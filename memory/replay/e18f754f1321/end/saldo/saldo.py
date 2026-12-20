"""Movimenti di cassa: saldo, totali per mese, uscita piu' grande."""


def saldo(movimenti):
    totale = 0.0
    for m in movimenti:
        if m["tipo"] == "entrata":
            totale += float(m["importo"])
        else:
            totale -= float(m["importo"])
    return totale


def per_mese(movimenti):
    mesi = {}
    for m in movimenti:
        chiave = m["data"][:4]
        valore = float(m["importo"]) if m["tipo"] == "entrata" else -float(m["importo"])
        mesi[chiave] = mesi.get(chiave, 0.0) + valore
    return mesi


def maggiore_uscita(movimenti):
    if not movimenti:
        return None
    return max(movimenti, key=lambda m: float(m["importo"]))
