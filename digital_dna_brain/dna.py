"""Genoma ed epigenoma con geni astratti.

Genoma     = il file JSON: non cambia durante la vita.
Epigenoma  = accessibilita' di ogni gene (0..1): cambia lentamente con l'esperienza.
Espressione = quanto prodotto del gene c'e' adesso (0..1).
"""
import hashlib
import json
import math

SEGNALI = ("fame", "attivita", "pasto", "odore")
TIPI = ("sviluppo", "funzione")
RICHIESTI = ("ARC", "SENS", "MOTO", "CROCE", "SINA", "FAME", "PLAST")      # FRENO e' facoltativo


class GenomaNonValido(ValueError):
    pass


class Incoerenza(RuntimeError):
    """Una grandezza e' uscita dai limiti in cui ha senso: la simulazione si ferma."""


def _numero(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= v <= hi


def controlla(g):
    """Elenco dei problemi del genoma; vuoto se e' valido."""
    geni = g.get("geni")
    if not isinstance(geni, dict):
        return ["manca 'geni'"]
    err = [f"manca il gene {n}" for n in RICHIESTI if n not in geni]
    for n, d in geni.items():
        ignote = set(d) - {"ruolo", "tipo", "base", "tau", "regola", "segnali", "epi"}
        if ignote:
            err.append(f"{n}: chiavi sconosciute {sorted(ignote)}")
        if d.get("tipo") not in TIPI:
            err.append(f"{n}: tipo non valido")
        if not _numero(d.get("base"), -20, 20):
            err.append(f"{n}: base fuori da -20..20")
        if not _numero(d.get("tau"), 0.5, 600):
            err.append(f"{n}: tau fuori da 0.5..600")
        for campo, noti in (("regola", geni), ("segnali", SEGNALI)):
            for k, w in d.get(campo, {}).items():
                if k not in noti:
                    err.append(f"{n}: {campo} cita {k}, che non esiste")
                if not _numero(w, -20, 20):
                    err.append(f"{n}: peso di {k} fuori da -20..20")
        if d.get("tipo") == "sviluppo" and (d.get("segnali") or d.get("epi")):
            err.append(f"{n}: un gene di sviluppo non riceve segnali dalla vita")
        e = d.get("epi")
        if e is not None and not (e.get("segnale") in SEGNALI and _numero(e.get("minimo"), 0, 1)
                                  and _numero(e.get("tau"), 1, 6000)
                                  and e.get("verso", 1) in (1, -1) and _numero(e.get("guadagno", 1), 0, 100)
                                  and not set(e) - {"segnale", "minimo", "tau", "verso", "guadagno"}):
            err.append(f"{n}: epi non valido")
    s = g.get("sviluppo", {})
    if not _numero(s.get("durata"), 1, 600):
        err.append("sviluppo: durata fuori da 1..600")
    for k in ("sensoriali_max", "motori_max"):
        if not (isinstance(s.get(k), int) and 1 <= s[k] <= 200):
            err.append(f"sviluppo: {k} fuori da 1..200")
    return err


def carica(percorso):
    with open(percorso, encoding="utf-8") as f:
        g = json.load(f)
    err = controlla(g)
    if err:
        raise GenomaNonValido("; ".join(err))
    return g


def impronta(g):
    return hashlib.sha256(json.dumps(g, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class Nucleo:
    """Espressione dei geni e marche epigenetiche di un organismo."""

    def __init__(self, genoma, spenti=(), epi_fermo=False):
        self.geni = genoma["geni"]
        ignoti = set(spenti) - set(self.geni)
        if ignoti:
            raise GenomaNonValido(f"geni da spegnere sconosciuti: {sorted(ignoti)}")
        self.spenti = set(spenti)
        self.epi_fermo = epi_fermo
        self.espr = {n: 0.0 for n in self.geni}
        self.acc = {n: (d["epi"]["minimo"] if d.get("epi") else 1.0) for n, d in self.geni.items()}

    def passo(self, dt, segnali):
        nuovi = {}
        for n, d in self.geni.items():
            if n in self.spenti:
                nuovi[n] = 0.0
                continue
            u = d["base"]
            for k, w in d["regola"].items():
                u += w * self.espr[k]
            for k, w in d["segnali"].items():
                u += w * segnali[k]
            bersaglio = self.acc[n] / (1.0 + math.exp(-u))
            nuovi[n] = self.espr[n] + min(1.0, dt / d["tau"]) * (bersaglio - self.espr[n])
            e = d.get("epi")
            if e and not self.epi_fermo:
                quota = min(1.0, e.get("guadagno", 1) * segnali[e["segnale"]])
                if e.get("verso", 1) < 0:       # il segnale chiude il gene invece di aprirlo
                    quota = 1.0 - quota
                meta = e["minimo"] + (1.0 - e["minimo"]) * quota
                self.acc[n] += min(1.0, dt / e["tau"]) * (meta - self.acc[n])
        self.espr = nuovi
        for n in self.geni:
            if not (0.0 <= self.espr[n] <= 1.0 and 0.0 <= self.acc[n] <= 1.0):
                raise Incoerenza(f"gene {n}: espressione {self.espr[n]}, accessibilita' {self.acc[n]}")

    def sviluppa(self, durata, dt=0.1):
        zero = {s: 0.0 for s in SEGNALI}
        fermo, self.epi_fermo = self.epi_fermo, True
        for _ in range(int(round(durata / dt))):
            self.passo(dt, zero)
        self.epi_fermo = fermo
