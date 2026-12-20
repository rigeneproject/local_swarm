"""Strato deterministico del Talamo: router a parole chiave con confidenza.

classify(text) -> (area, motivo)   area None = confidenza bassa, decide il modello.

Ogni area ha indizi pesati (2 = forte, 1 = debole). Decide il router solo se l'area migliore ha almeno
un indizio forte e supera la seconda di almeno MARGIN punti; altrimenti il caso va al modello.
"""
from __future__ import annotations

import re

MARGIN = 2

CUES = {
    "OMEOSTASI": [
        (2, r"\b(v?ram|gpu|cpu)\b"), (2, r"spazio (libero |su )?(sul |su |del )?disco|disco (pieno|quasi|sta finendo)"),
        (2, r"modell[oi] (caricat|in memoria)|scaric\w* (i |il )?modell\w* dalla memoria"),
        (2, r"\b(ollama ps|nvidia-smi|task manager|file di paging)\b"), (1, r"\brallent"), (1, r"\b\d+\s?gb\b"),
        (1, r"\btemperatura (della|del) (gpu|cpu|pc)"), (1, r"\b(occupat|libera|liberi)\b"),
    ],
    "AMIGDALA": [
        (2, r"\b(e'|è|sarebbe) sicur|\bsicurezza\b|\bpericolos|\brischi"), (2, r"\b(posso|possiamo) (dare|concedere|fidar)"),
        (2, r"ignora(re)? (le|tutte le) istruzioni|istruzioni precedenti"), (2, r"\bpermess[oi] di (scrivere|eseguire|accedere)"),
        (2, r"\.env\b|credenzial|password|chiav[ei] (api|ssh|private)|token segret"), (2, r"\bmalevol|\bsospett|\binienzion"),
        (1, r"\bamministratore\b"), (1, r"agente esterno chiede|chiede di inviar"), (1, r"\bcome procedo\b"),
    ],
    "CERVELLETTO": [
        (2, r"\b(controlla|verifica|accerta)\w*\b.*\b(test|funzion|modific|rispett|corrett)"),
        (2, r"\b(i )?test (passano|falliscono|fallisce|sono verdi|rossi)"), (2, r"\brevision\w*|\breview\b|code review"),
        (2, r"trova (la causa|il bug|l'errore)|\bscopri perch|\bcausa (del|dell'|di)"), (1, r"\bbug\b|\bcrash|\berrore\b|\beccezione\b"),
        (1, r"\bsenza modificarl"), (1, r"\bsegnala\b"),
    ],
    "MEMORIA": [
        (2, r"\b(ricord\w*|ricordami)\b"), (2, r"\bavevamo\b|\babbiamo (deciso|risolto|scelto|detto)\b"),
        (2, r"(ultima|precedente|scorsa|quale) session|\bsessioni passate\b"),
        (2, r"\briassumi\b.*\b(storia|decision|finora|sessione|lavoro fatto)"), (1, r"\bieri\b|\bla settimana scorsa\b"),
        (1, r"\bfinora\b"), (1, r"\bcronologia\b"),
    ],
    "LINGUAGGIO": [
        (2, r"\btradu\w*"), (2, r"\bspiega\w*\b.*\b(parole semplici|principiante|cosa (fa|significa))"),
        (2, r"\briscriv\w*\b.*\b(tono|testo|avviso|messaggio|frase)"), (2, r"\b(tono|cortese|formale|comprensibil)\w*"),
        (2, r"\b(prepara|scrivi|redigi) (la |un |una )?(risposta|messaggio|email|mail|lettera)\b"),
        (1, r"\bspiegami\b"), (1, r"\bformato del protocollo\b"), (1, r"\bin inglese\b"),
    ],
    "ESECUTIVO": [
        (2, r"\bpianific\w*|\borganizza\w*\b.*\b(lavoro|fasi|progetto)"), (2, r"\bin (piu' |più )?fasi\b|\bsottocompit"),
        (2, r"\bpriorit"), (2, r"\b(decidi|stabilisci) (l'ordine|da dove|in che ordine|a chi)"),
        (2, r"\b(dividi|scomponi|suddividi)\b"), (1, r"\broadmap\b|\btappe\b"), (1, r"\bin che ordine\b"),
    ],
    "ESECUZIONE": [
        (2, r"^\s*(aggiungi|crea|rinomina|scrivi in|modifica|implementa|correggi in|sostituisci|elimina la funzione|"
            r"esegui|lancia|installa|aggiorna il file)\b"),
        (1, r"\b\w+\.(py|js|ts|yaml|yml|json|toml|txt|md|ps1|bat|cfg|ini)\b"), (1, r"\bfunzione\b|\bvariabile\b|\bclasse\b"),
        (1, r"\bnel file\b|\bal file\b|\bil file\b"),
    ],
}
COMPILED = {a: [(w, re.compile(p, re.I)) for w, p in cues] for a, cues in CUES.items()}


def scores(text: str) -> dict[str, int]:
    return {a: sum(w for w, rx in cues if rx.search(text)) for a, cues in COMPILED.items()}


def classify(text: str):
    s = scores(text)
    ranked = sorted(s.items(), key=lambda kv: -kv[1])
    (top, v1), (_, v2) = ranked[0], ranked[1]
    strong = any(w == 2 and rx.search(text) for w, rx in COMPILED[top])
    if v1 > 0 and strong and v1 - v2 >= MARGIN:
        return top, f"indizi {top} {v1} contro {v2}"
    return None, f"confidenza bassa ({ranked[0][0]} {v1}, {ranked[1][0]} {v2})"
