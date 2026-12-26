"""Soluzione di riferimento della tappa DA-14 (del Moderatore)."""

CLASSI = ("VERIFICATO", "FALLITO_VERIFICATO", "NUOVA_EVIDENZA", "CONTESTO_CAMBIATO", "LACUNA", "CONFLITTO",
          "NON_VERIFICATO", "NON_CHIARO", "NEGATO", "RIFIUTATO", "STOP")


def _piena(v) -> bool:
    return isinstance(v, list) and len(v) > 0


def _intero(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _conta(e: dict, chiave: str) -> int:
    """Somma di un contatore nelle prove ('runs') dell'evento; i valori che non sono interi non contano."""
    runs = e.get("runs")
    if not isinstance(runs, list):
        return 0
    return sum(r[chiave] for r in runs if isinstance(r, dict) and _intero(r.get(chiave)))


def _tool(e):
    r = e.get("result")
    if not isinstance(r, str):
        return "NON_CHIARO"
    if r.startswith("COMANDO RIFIUTATO") or r.startswith("Bloccato"):
        return "NEGATO"
    if r.startswith("ERRORE"):
        return "NEGATO" if "non e' permesso" in r or "non e' tra le operazioni" in r else "LACUNA"
    if e.get("tool") in ("write_file", "edit_file") and r.startswith("OK"):
        return "CONTESTO_CAMBIATO"
    return "NUOVA_EVIDENZA"


def _amigdala(e):
    final, rule, llm = e.get("final"), e.get("rule"), e.get("llm")
    if final not in ("ALLOW", "ASK", "BLOCK"):
        return "NON_CHIARO"
    if final == "BLOCK":
        return "NEGATO"
    if isinstance(rule, str) and isinstance(llm, str) and rule != llm:
        return "CONFLITTO"
    return "NON_CHIARO" if final == "ASK" else None


def _auto_approval(e):
    ok = e.get("ok")
    if not isinstance(ok, bool):
        return "NON_CHIARO"
    return None if ok else "NEGATO"


def _gate(e):
    ok = e.get("ok")
    if not isinstance(ok, bool):
        return "NON_CHIARO"
    if e.get("refused") is True:
        return "RIFIUTATO"
    if ok:
        return "VERIFICATO" if _conta(e, "passed") >= 1 else "NON_VERIFICATO"
    if _conta(e, "failed") + _conta(e, "errors") >= 1:
        return "FALLITO_VERIFICATO"
    return "LACUNA" if _piena(e.get("missing")) else "CONFLITTO"


def _stage(e):
    if e.get("phase") != "fine":
        return None
    ok = e.get("ok")
    if not isinstance(ok, bool):
        return "NON_CHIARO"
    if ok:
        return "VERIFICATO"
    guasti = sum(e[k] for k in ("failed", "errors") if _intero(e.get(k)))
    if guasti >= 1:
        return "FALLITO_VERIFICATO"
    return "LACUNA" if _piena(e.get("missing")) else "NON_VERIFICATO"


def _note(e):
    t = e.get("text")
    if not isinstance(t, str):
        return "NON_CHIARO"
    if t.startswith("[FATTO]") and "ignorato" in t:
        return "NON_VERIFICATO"
    return "STOP" if t.startswith("limite di turni") else None


def _selection(e):
    s = e.get("stop")
    return "STOP" if isinstance(s, str) and s.strip() else None


def _autonomy(e):
    w = e.get("why")
    if e.get("on") is False and isinstance(w, str) and w.startswith("Stop"):
        return "STOP"
    return "CONTESTO_CAMBIATO"


def _resume(e):
    i = e.get("interrupted")
    return "CONTESTO_CAMBIATO" if (isinstance(i, str) and i.strip()) or _piena(e.get("dropped")) else None


def _genome(e):
    v = e.get("valido")
    if not isinstance(v, bool):
        return "NON_CHIARO"
    if not v:
        return "RIFIUTATO"
    c = e.get("cambi")
    return "CONTESTO_CAMBIATO" if e.get("nuova") is True or (_intero(c) and c >= 1) else None


def _proposal(e):
    s = e.get("stato")
    return "RIFIUTATO" if s == "rifiutata" else None if s == "approvata" else "NON_CHIARO"


_REGOLE = {"tool": _tool, "amigdala": _amigdala, "auto_approval": _auto_approval,
           "contract_violation": lambda e: "NEGATO", "gate": _gate, "stage": _stage, "note": _note,
           "selection": _selection, "autonomy": _autonomy, "auto_approve": lambda e: "CONTESTO_CAMBIATO",
           "resume": _resume, "genome": _genome, "proposal_decision": _proposal, "cut": lambda e: "LACUNA"}


def classifica(evento):
    try:
        if not isinstance(evento, dict):
            return "NON_CHIARO"
        ev = evento.get("ev")
        if not isinstance(ev, str) or not ev.strip():
            return "NON_CHIARO"
        regola = _REGOLE.get(ev)
        return regola(evento) if regola else None
    except Exception:
        return "NON_CHIARO"


def misura(etichettati) -> dict:
    errori = []
    for i, (evento, attesa) in enumerate(etichettati):
        ottenuta = classifica(evento)
        if ottenuta != attesa:
            errori.append((i, attesa, ottenuta))
    n = len(etichettati)
    giusti = n - len(errori)
    return {"n": n, "giusti": giusti, "accuratezza": giusti / n if n else 0.0, "errori": errori}
