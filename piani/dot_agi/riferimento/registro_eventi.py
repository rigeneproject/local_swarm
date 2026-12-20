"""Soluzione di riferimento della tappa DA-11 (del Moderatore)."""
import hashlib
import json
import os

GENESI = "0" * 64
CHIAVI = ("n", "prec", "evento", "impronta")


def impronta(prec, n, evento) -> str:
    testo = json.dumps([prec, n, evento], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(testo.encode("utf-8")).hexdigest()


def _righe(percorso) -> list:
    if not os.path.exists(percorso):
        return []
    with open(percorso, encoding="utf-8") as f:
        return [r for r in f.read().split("\n") if r.strip()]


def leggi(percorso) -> list:
    return [json.loads(r) for r in _righe(percorso)]


def verifica(percorso):
    prec = GENESI
    for k, riga in enumerate(_righe(percorso), 1):
        try:
            r = json.loads(riga)
            ok = (isinstance(r, dict) and all(c in r for c in CHIAVI) and r["n"] == k and r["prec"] == prec
                  and r["impronta"] == impronta(prec, k, r["evento"]))
        except ValueError:
            ok = False
        if not ok:
            return False, k
        prec = r["impronta"]
    return True, None


def aggiungi(percorso, evento) -> dict:
    if not isinstance(evento, dict):
        raise TypeError("l'evento deve essere un dizionario")
    if not verifica(percorso)[0]:
        raise ValueError("il registro esistente non supera la verifica: non aggiungo")
    righe = leggi(percorso)
    prec = righe[-1]["impronta"] if righe else GENESI
    n = len(righe) + 1
    riga = {"n": n, "prec": prec, "evento": evento, "impronta": impronta(prec, n, evento)}
    with open(percorso, "a", encoding="utf-8") as f:
        f.write(json.dumps(riga, ensure_ascii=False) + "\n")
    return riga
