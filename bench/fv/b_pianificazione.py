"""Batteria Pianificazione (Esecutivo): 5 compiti da scomporre in un piano JSON.
Criteri automatici: JSON valido, 3-12 passi, ogni passo descritto, >= 2 criteri di accettazione,
copertura dei concetti obbligatori del compito. La qualita' fine va poi in peer review."""
import json
import re

from common import extract_json

NAME, AREA, NUM_CTX, NUM_PREDICT = "pianificazione", "Esecutivo", 16384, 2048

SYSTEM = (
    "Sei l'Esecutivo di un sistema multi-agente: trasformi un compito in un piano per il Coder.\n"
    "Rispondi SOLO con un oggetto JSON di questa forma:\n"
    '{"passi": [{"n": 1, "descrizione": "...", "file": ["..."]}], "criteri_accettazione": ["..."]}\n'
    "Da 3 a 12 passi concreti, ognuno con i file coinvolti; almeno 2 criteri di accettazione verificabili."
)

CASES = [
    {"id": "todo", "task": "CLI todo in Python con comandi add, list e done, salvataggio su todo.json e test unittest.",
     "terms": [r"\badd\b", r"\blist\b", r"\bdone\b", r"json", r"test"]},
    {"id": "api_libri", "task": "API REST con FastAPI per gestire un catalogo di libri (creazione, lettura, modifica, "
                                "cancellazione) su database SQLite, con test automatici.",
     "terms": [r"fastapi", r"sqlite", r"test", r"libr", r"(cancell|delete|elimin)"]},
    {"id": "report_csv", "task": "Script che ogni giorno legge un CSV da una cartella condivisa, calcola i totali per "
                                 "cliente e invia un report via email.",
     "terms": [r"csv", r"total", r"e-?mail|smtp", r"(giorn|pianific|schedul|cron|attivit\S* pianificat)"]},
    {"id": "migrazione", "task": "Migrare un progetto web da Flask a FastAPI mantenendo le stesse rotte e lo stesso comportamento.",
     "terms": [r"flask", r"fastapi", r"(rott|route|endpoint)", r"test"]},
    {"id": "login", "task": "Aggiungere a un'app web esistente il login con password salvate in forma hashata.",
     "terms": [r"hash", r"login", r"password", r"test"]},
]


def messages(case):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"Compito: {case['task']}"}]


def score(case, out):
    plan = extract_json(out)
    if not isinstance(plan, dict):
        return 0.0, {"json_valido": False}
    steps = plan.get("passi")
    crit = plan.get("criteri_accettazione")
    steps_ok = isinstance(steps, list) and 3 <= len(steps) <= 12
    fields_ok = steps_ok and all(isinstance(s, dict) and str(s.get("descrizione", "")).strip() for s in steps)
    crit_ok = isinstance(crit, list) and len([c for c in crit if str(c).strip()]) >= 2
    text = json.dumps(plan, ensure_ascii=False).lower()
    covered = [bool(re.search(t, text)) for t in case["terms"]]
    coverage = sum(covered) / len(covered)
    checks = [1.0, float(steps_ok), float(fields_ok), float(crit_ok), coverage]
    return sum(checks) / len(checks), {
        "json_valido": True, "n_passi": len(steps) if isinstance(steps, list) else None,
        "passi_ok": steps_ok, "campi_ok": fields_ok, "criteri_ok": crit_ok, "copertura": round(coverage, 2),
        "concetti_mancanti": [t for t, c in zip(case["terms"], covered) if not c]}


_ORACLE_TEXT = {
    "todo": "Implementare add, list e done in todo.py con salvataggio su todo.json; scrivere test unittest.",
    "api_libri": "Creare app FastAPI con modello libro su SQLite; rotte di creazione, lettura, modifica e cancellazione; test.",
    "report_csv": "Leggere il CSV, calcolare i totali per cliente, inviare email via SMTP, attivita' pianificata ogni giorno.",
    "migrazione": "Mappare le rotte Flask, riscriverle in FastAPI con gli stessi endpoint, test di confronto.",
    "login": "Aggiungere la pagina di login, salvare la password con hash bcrypt, test del login.",
}


def oracle(case):
    d = _ORACLE_TEXT[case["id"]]
    plan = {"passi": [{"n": i, "descrizione": f"Passo {i}: {d}", "file": ["main.py"]} for i in range(1, 5)],
            "criteri_accettazione": ["tutti i test passano", "il comportamento richiesto e' verificato"]}
    return "```json\n" + json.dumps(plan, ensure_ascii=False) + "\n```"


def wrong(case):
    return json.dumps({"passi": [{"n": 1, "descrizione": "fare tutto"}], "criteri_accettazione": []})


def aggregate(results):
    s = sum(r["score"] for r in results) / len(results)
    valid = sum(1 for r in results if r.get("detail", {}).get("json_valido"))
    return round(s, 3), s >= 0.8, {"piani_json_validi": f"{valid}/{len(results)}"}
