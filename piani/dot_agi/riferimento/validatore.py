"""Soluzione di riferimento della tappa DA-12 (del Moderatore)."""


def _numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _forma(d) -> list:
    if not isinstance(d, dict):
        return ["la dichiarazione non e' un dizionario"]
    m = []
    if d.get("stato") not in ("SUPERATO", "FALLITO"):
        m.append("stato: deve essere SUPERATO o FALLITO")
    c = d.get("confidenza")
    if not _numero(c) or not 0 <= c <= 1:
        m.append("confidenza: serve un numero tra 0 e 1")
    ev = d.get("evidenze")
    if not isinstance(ev, list) or not all(isinstance(e, dict) and isinstance(e.get("fonte"), str)
                                           and isinstance(e.get("citazione"), str) for e in ev):
        m.append("evidenze: serve una lista di dizionari con fonte e citazione")
    if "lacune" in d and not (isinstance(d["lacune"], list) and all(isinstance(x, str) for x in d["lacune"])):
        m.append("lacune: serve una lista di stringhe")
    return m


def giudica(dichiarazione, fonti_richieste, soglia=0.6) -> dict:
    motivi = _forma(dichiarazione)
    if not (isinstance(fonti_richieste, list) and all(isinstance(x, str) for x in fonti_richieste)):
        motivi.append("fonti_richieste: serve una lista di stringhe")
    if motivi:
        return {"esito": "NON_CHIARO", "motivi": motivi}
    d = dichiarazione
    coperte = {e["fonte"].strip() for e in d["evidenze"] if e["citazione"].strip()}
    if d["stato"] == "FALLITO":
        if coperte:
            return {"esito": "FALLITO_VERIFICATO", "motivi": ["fallimento dichiarato e provato da un'evidenza"]}
        return {"esito": "NON_VERIFICATO", "motivi": ["fallimento dichiarato senza evidenze"]}
    lacune = [x.strip() for x in d.get("lacune", []) if x.strip()]
    mancanti = [f for f in (x.strip() for x in fonti_richieste) if f not in coperte]
    if lacune or mancanti:
        return {"esito": "LACUNA", "motivi": [f"lacuna dichiarata: {x}" for x in lacune]
                + [f"fonte richiesta non coperta: {f}" for f in mancanti]}
    if not coperte:
        return {"esito": "NON_VERIFICATO", "motivi": ["nessuna evidenza con una citazione non vuota"]}
    if d["confidenza"] < soglia:
        return {"esito": "NON_VERIFICATO", "motivi": [f"confidenza {d['confidenza']} sotto la soglia {soglia}"]}
    return {"esito": "VERIFICATO", "motivi": []}
