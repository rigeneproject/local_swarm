"""Soluzione di riferimento della tappa DA-13 (del Moderatore: gli agenti non la leggono)."""
import copy

STATI = ("ATTIVO", "RAGGIUNTO", "SCOMPONI", "RIPROVA", "ATTESA", "BLOCCATO", "OBSOLETO", "SOSPESO", "REVISIONE", "FERMATO")
FINALI = ("RAGGIUNTO", "OBSOLETO", "FERMATO")
LIVELLI = ("G0", "G1", "G2", "G3", "G4")
EVENTI = ("STOP", "OBSOLETO", "NEGATO", "VERIFICATO", "FALLITO", "INCERTO", "ATTENDI", "EVENTO", "IMPEDIMENTO",
          "SBLOCCO", "SOSPENDI", "RIPRENDI", "SCOMPOSTO")
LIMITI = ("max_profondita", "max_tentativi", "max_passi")
IN_CORSO = ("ATTIVO", "RIPROVA")

TABELLA = {("ATTESA", "EVENTO"): "ATTIVO", ("BLOCCATO", "SBLOCCO"): "ATTIVO", ("SOSPESO", "RIPRENDI"): "ATTIVO",
           ("REVISIONE", "RIPRENDI"): "ATTIVO", ("SCOMPONI", "SCOMPOSTO"): "ATTESA"}
for _s in IN_CORSO:
    TABELLA.update({(_s, "VERIFICATO"): "RAGGIUNTO", (_s, "INCERTO"): "REVISIONE", (_s, "ATTENDI"): "ATTESA"})
for _s in IN_CORSO + ("ATTESA",):
    TABELLA[(_s, "IMPEDIMENTO")] = "BLOCCATO"
for _s in IN_CORSO + ("ATTESA", "SCOMPONI"):
    TABELLA[(_s, "SOSPENDI")] = "SOSPESO"


def _intero(v, minimo) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= minimo


def _stringa_tra(v, valori) -> bool:
    return isinstance(v, str) and v in valori


def _controlla(o):
    if not isinstance(o, dict):
        raise ValueError("l'obiettivo deve essere un dizionario")
    if not isinstance(o.get("id"), str) or not o["id"].strip():
        raise ValueError("id: serve una stringa non vuota")
    if not _stringa_tra(o.get("livello"), LIVELLI):
        raise ValueError("livello: deve essere uno tra " + ", ".join(LIVELLI))
    if not _stringa_tra(o.get("stato"), STATI):
        raise ValueError("stato: deve essere uno tra " + ", ".join(STATI))
    for k in ("profondita", "tentativi", "passi"):
        if not _intero(o.get(k), 0):
            raise ValueError(f"{k}: serve un intero maggiore o uguale a 0")
    if not isinstance(o.get("negato"), bool):
        raise ValueError("negato: serve un booleano")
    if not isinstance(o.get("motivo"), str):
        raise ValueError("motivo: serve una stringa")


def _controlla_limiti(limiti):
    if not isinstance(limiti, dict):
        raise ValueError("limiti: serve un dizionario")
    for k in LIMITI:
        if not _intero(limiti.get(k), 1):
            raise ValueError(f"limiti {k}: serve un intero maggiore o uguale a 1")


def nuovo(id, livello, profondita=0) -> dict:
    o = {"id": id, "livello": livello, "stato": "ATTIVO", "profondita": profondita, "tentativi": 0, "passi": 0,
         "negato": False, "motivo": ""}
    _controlla(o)
    return o


def transizione(obiettivo, evento, limiti) -> dict:
    _controlla(obiettivo)
    _controlla_limiti(limiti)
    if not _stringa_tra(evento, EVENTI):
        raise ValueError(f"evento sconosciuto: {evento!r}")
    o = copy.deepcopy(obiettivo)
    stato = o["stato"]
    if stato in FINALI:                                   # a
        return o
    if evento == "STOP":                                  # b
        o.update(stato="FERMATO", motivo="stop")
        return o
    if evento == "OBSOLETO":                              # c
        o.update(stato="OBSOLETO", motivo="obsoleto")
        return o
    if o["negato"]:                                       # d
        return o
    if evento == "NEGATO":                                # e
        o.update(stato="BLOCCATO", negato=True, motivo="negato")
        return o
    if o["passi"] >= limiti["max_passi"]:                 # f
        o.update(stato="REVISIONE", motivo="limite di passi")
        return o
    if evento == "FALLITO" and stato in IN_CORSO:         # g
        o["tentativi"] += 1
        o["passi"] += 1
        if o["tentativi"] < limiti["max_tentativi"]:
            o.update(stato="RIPROVA", motivo="fallito")
        elif o["livello"] != "G4" and o["profondita"] < limiti["max_profondita"]:
            o.update(stato="SCOMPONI", motivo="fallito")
        else:
            o.update(stato="REVISIONE", motivo="tentativi esauriti")
        return o
    dopo = TABELLA.get((stato, evento))
    if dopo is None:                                      # i
        return o
    if (stato, evento) == ("REVISIONE", "RIPRENDI"):      # h
        o["tentativi"] = 0
    o.update(stato=dopo, motivo=evento.lower(), passi=o["passi"] + 1)
    return o


def figlio(obiettivo, id, limiti) -> dict:
    _controlla(obiettivo)
    _controlla_limiti(limiti)
    if obiettivo["stato"] != "SCOMPONI":
        raise ValueError("solo un obiettivo in stato SCOMPONI genera sotto-obiettivi")
    if obiettivo["livello"] == "G4":
        raise ValueError("un obiettivo G4 non si scompone")
    if obiettivo["profondita"] + 1 > limiti["max_profondita"]:
        raise ValueError("limite di profondita' raggiunto")
    return nuovo(id, LIVELLI[LIVELLI.index(obiettivo["livello"]) + 1], obiettivo["profondita"] + 1)
