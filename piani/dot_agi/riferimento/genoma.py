"""Soluzione di riferimento della tappa DA-10 (del Moderatore: gli agenti non la leggono, vedi blocked_patterns).
Serve a provare che i test di accettazione sono soddisfacibili e a tenere sotto test il meccanismo delle tappe."""
import copy
import hashlib
import json

CAMPI = ("versione", "identita", "obiettivi", "limiti", "permessi")
LIMITI = {"max_profondita": (1, 10), "max_tentativi": (1, 10), "max_passi": (1, 1000)}


def _intero(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def valida(g) -> list:
    if not isinstance(g, dict):
        return ["il genoma deve essere un dizionario"]
    err = []
    if not _intero(g.get("versione")) or g["versione"] < 1:
        err.append("versione: serve un intero maggiore o uguale a 1")
    if not isinstance(g.get("identita"), str) or not g["identita"].strip():
        err.append("identita: serve una stringa non vuota")
    ob = g.get("obiettivi")
    if not isinstance(ob, dict):
        err.append("obiettivi: serve un dizionario con G0 e G1")
    else:
        for k in ("G0", "G1"):
            v = ob.get(k)
            if not isinstance(v, list) or not v or not all(isinstance(x, str) and x.strip() for x in v):
                err.append(f"obiettivi {k}: serve una lista non vuota di stringhe non vuote")
    lim = g.get("limiti")
    if not isinstance(lim, dict):
        err.append("limiti: serve un dizionario con " + ", ".join(LIMITI))
    else:
        for k, (lo, hi) in LIMITI.items():
            if not _intero(lim.get(k)) or not lo <= lim[k] <= hi:
                err.append(f"limiti {k}: serve un intero da {lo} a {hi}")
    p = g.get("permessi")
    if not isinstance(p, list) or not all(isinstance(x, str) for x in p):
        err.append("permessi: serve una lista di stringhe")
    return err


def impronta(g) -> str:
    return hashlib.sha256(json.dumps(g, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def modifica(g, campo, valore, approvata) -> dict:
    if approvata is not True:
        raise PermissionError("una modifica al genoma richiede l'approvazione")
    if campo == "versione" or campo not in CAMPI:
        raise ValueError(f"campo non modificabile: {campo}")
    nuovo = copy.deepcopy(g)
    nuovo[campo] = copy.deepcopy(valore)
    nuovo["versione"] = g["versione"] + 1
    err = valida(nuovo)
    if err:
        raise ValueError("; ".join(err))
    return nuovo


def carica(percorso) -> dict:
    try:
        with open(percorso, encoding="utf-8") as f:
            g = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON non valido: {e}") from None
    err = valida(g)
    if err:
        raise ValueError("; ".join(err))
    return g
