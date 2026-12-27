"""Tappa DA-14: classificatore degli eventi reali dello swarm (sessions/events_*.jsonl).

Funzioni pure: non modificano l'argomento, non leggono file, non sollevano eccezioni.
"""

CLASSI = ('VERIFICATO', 'FALLITO_VERIFICATO', 'NUOVA_EVIDENZA', 'CONTESTO_CAMBIATO', 'LACUNA', 'CONFLITTO',
          'NON_VERIFICATO', 'NON_CHIARO', 'NEGATO', 'RIFIUTATO', 'STOP')


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_bool(x):
    return isinstance(x, bool)


def _str_piena(x):
    return isinstance(x, str) and x.strip() != ""


def _lista_piena(x):
    return isinstance(x, list) and len(x) > 0


def _int_o_zero(x):
    return x if _is_int(x) else 0


def _tool(e):
    result = e.get("result")
    if not isinstance(result, str):
        return "NON_CHIARO"
    if result.startswith("COMANDO RIFIUTATO") or result.startswith("Bloccato"):
        return "NEGATO"
    if result.startswith("ERRORE"):
        if "non e' permesso" in result or "non e' tra le operazioni" in result:
            return "NEGATO"
        return "LACUNA"
    if e.get("tool") in ("write_file", "edit_file") and result.startswith("OK"):
        return "CONTESTO_CAMBIATO"
    return "NUOVA_EVIDENZA"


def _amigdala(e):
    final = e.get("final")
    if not isinstance(final, str) or final not in ("ALLOW", "ASK", "BLOCK"):
        return "NON_CHIARO"
    if final == "BLOCK":
        return "NEGATO"
    rule, llm = e.get("rule"), e.get("llm")
    if isinstance(rule, str) and isinstance(llm, str) and rule != llm:
        return "CONFLITTO"
    if final == "ASK":
        return "NON_CHIARO"
    return None


def _auto_approval(e):
    ok = e.get("ok")
    if not _is_bool(ok):
        return "NON_CHIARO"
    return "NEGATO" if ok is False else None


def _contract_violation(e):
    return "NEGATO"


def _gate(e):
    ok = e.get("ok")
    if not _is_bool(ok):
        return "NON_CHIARO"
    if e.get("refused") is True:
        return "RIFIUTATO"
    passed = failed = 0
    runs = e.get("runs")
    if isinstance(runs, list):
        for r in runs:
            if isinstance(r, dict):
                passed += _int_o_zero(r.get("passed"))
                failed += _int_o_zero(r.get("failed")) + _int_o_zero(r.get("errors"))
    if ok:
        return "VERIFICATO" if passed >= 1 else "NON_VERIFICATO"
    if failed >= 1:
        return "FALLITO_VERIFICATO"
    if _lista_piena(e.get("missing")):
        return "LACUNA"
    return "CONFLITTO"


def _stage(e):
    if e.get("phase") != "fine":
        return None
    ok = e.get("ok")
    if not _is_bool(ok):
        return "NON_CHIARO"
    if ok:
        return "VERIFICATO"
    if _int_o_zero(e.get("failed")) + _int_o_zero(e.get("errors")) >= 1:
        return "FALLITO_VERIFICATO"
    if _lista_piena(e.get("missing")):
        return "LACUNA"
    return "NON_VERIFICATO"


def _note(e):
    text = e.get("text")
    if not isinstance(text, str):
        return "NON_CHIARO"
    if text.startswith("[FATTO]") and "ignorato" in text:
        return "NON_VERIFICATO"
    if text.startswith("limite di turni"):
        return "STOP"
    return None


def _selection(e):
    return "STOP" if _str_piena(e.get("stop")) else None


def _autonomy(e):
    why = e.get("why")
    if e.get("on") is False and isinstance(why, str) and why.startswith("Stop"):
        return "STOP"
    return "CONTESTO_CAMBIATO"


def _auto_approve(e):
    return "CONTESTO_CAMBIATO"


def _resume(e):
    if _str_piena(e.get("interrupted")) or _lista_piena(e.get("dropped")):
        return "CONTESTO_CAMBIATO"
    return None


def _genome(e):
    valido = e.get("valido")
    if not _is_bool(valido):
        return "NON_CHIARO"
    if valido is False:
        return "RIFIUTATO"
    cambi = e.get("cambi")
    if e.get("nuova") is True or (_is_int(cambi) and cambi >= 1):
        return "CONTESTO_CAMBIATO"
    return None


def _proposal_decision(e):
    stato = e.get("stato")
    if isinstance(stato, str):
        if stato == "rifiutata":
            return "RIFIUTATO"
        if stato == "approvata":
            return None
    return "NON_CHIARO"


def _cut(e):
    return "LACUNA"


_REGOLE = {
    "tool": _tool,
    "amigdala": _amigdala,
    "auto_approval": _auto_approval,
    "contract_violation": _contract_violation,
    "gate": _gate,
    "stage": _stage,
    "note": _note,
    "selection": _selection,
    "autonomy": _autonomy,
    "auto_approve": _auto_approve,
    "resume": _resume,
    "genome": _genome,
    "proposal_decision": _proposal_decision,
    "cut": _cut,
}


def classifica(evento):
    """Restituisce una delle CLASSI oppure None (evento senza segnale)."""
    try:
        if not isinstance(evento, dict):
            return "NON_CHIARO"
        ev = evento.get("ev")
        if not _str_piena(ev):
            return "NON_CHIARO"
        regola = _REGOLE.get(ev)
        if regola is None:
            return None
        return regola(evento)
    except Exception:
        return "NON_CHIARO"


def misura(etichettati):
    """Confronta classifica() con le classi attese di una lista di coppie (evento, attesa)."""
    try:
        coppie = list(etichettati) if etichettati is not None else []
    except Exception:
        coppie = []
    n = len(coppie)
    giusti = 0
    errori = []
    for i, coppia in enumerate(coppie):
        try:
            evento, attesa = coppia
        except Exception:
            evento, attesa = None, None
        ottenuta = classifica(evento)
        if ottenuta == attesa:
            giusti += 1
        else:
            errori.append((i, attesa, ottenuta))
    return {"n": n, "giusti": giusti, "accuratezza": (giusti / n) if n else 0.0, "errori": errori}
