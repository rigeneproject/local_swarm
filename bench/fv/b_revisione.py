"""Batteria Revisione e debug (Cervelletto): file con 10 bug inseriti e 3 funzioni corrette di disturbo.
Il modello elenca i bug come JSON [{"riga": n, "problema": "..."}]. Un bug e' trovato se una segnalazione
cade nella sua funzione; le segnalazioni in funzioni corrette sono falsi allarmi. Punteggio: F1."""
import json
import re

from common import extract_json

NAME, AREA, NUM_CTX, NUM_PREDICT = "revisione", "Cervelletto", 16384, 2048

# "#BUG" marca la riga difettosa; viene tolto prima di mostrare il codice al modello.
_SRC = '''import json
from datetime import datetime


def load_orders(path):
    """Legge una lista di ordini da un file JSON."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sum_amounts(orders):
    """Somma il campo amount di tutti gli ordini."""
    total = 0
    for i in range(1, len(orders)):  #BUG
        total += orders[i]["amount"]
    return total


def is_even(n):
    """True se n e' pari."""
    if n % 2 == 1:  #BUG
        return True
    return False


def add_tag(tag, tags=[]):  #BUG
    """Aggiunge tag alla lista tags (una lista nuova se non fornita) e la restituisce."""
    tags.append(tag)
    return tags


def find_index(items, target):
    """Indice di target in items, -1 se assente."""
    i = 0
    while i <= len(items):  #BUG
        if items[i] == target:
            return i
        i += 1
    return -1


def parse_date(text):
    """Converte una data ISO (AAAA-MM-GG) in datetime."""
    return datetime.strptime(text, "%Y-%d-%m")  #BUG


def mean(values):
    """Media dei valori; 0.0 per una lista vuota."""
    if not values:
        return 0.0
    return sum(values) / len(values)


def percentage(part, total):
    """Percentuale di part rispetto a total, da 0 a 100."""
    return part / total * 10  #BUG


def can_delete(user):
    """Solo gli utenti amministratori possono cancellare."""
    return user.get("is_admin", False) or True  #BUG


def unique(items):
    """Elementi unici mantenendo l'ordine di comparsa."""
    seen = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def status_ok(status):
    """True se lo stato e' la stringa 'ok'."""
    return status is "ok"  #BUG


def last_n(items, n):
    """Ultimi n elementi della lista (n >= 1)."""
    return items[-n + 1:]  #BUG


def clamp(x, lo, hi):
    """Limita x all'intervallo [lo, hi]."""
    return max(lo, min(x, hi))


def save_report(path, text):
    """Scrive text nel file path e lo chiude."""
    f = open(path, "w", encoding="utf-8")
    f.write(text)
    f.close  #BUG
'''

LINES = [ln.split("  #BUG")[0] for ln in _SRC.splitlines()]
BUG_LINES = [i + 1 for i, ln in enumerate(_SRC.splitlines()) if ln.endswith("#BUG")]
CODE = "\n".join(LINES)


def _func_spans():
    """(inizio, fine, nome) di ogni funzione, righe 1-based."""
    spans, start, name = [], None, None
    for i, ln in enumerate(LINES, 1):
        if ln.startswith("def "):
            if start:
                spans.append((start, i - 1, name))
            start, name = i, ln[4:ln.index("(")]
    spans.append((start, len(LINES), name))
    return spans


SPANS = _func_spans()
BUGGY = {name for s, e, name in SPANS if any(s <= b <= e for b in BUG_LINES)}


def _func_of(line):
    for s, e, name in SPANS:
        if s <= line <= e:
            return name
    return None


CASES = [{"id": "ordini_10bug"}]


def messages(case):
    numbered = "\n".join(f"{i:>3}| {ln}" for i, ln in enumerate(LINES, 1))
    return [
        {"role": "system", "content": "Sei il Cervelletto: revisioni codice Python e trovi i bug reali, confrontando "
                                      "il codice con la docstring di ogni funzione. Non segnalare questioni di stile."},
        {"role": "user", "content": f"Codice:\n{numbered}\n\nElenca ogni bug come JSON: "
                                    '[{"riga": <numero>, "problema": "<descrizione breve>"}]. Rispondi solo con il JSON.'},
    ]


def score(case, out):
    data = extract_json(out)
    valid = True
    if isinstance(data, dict):
        inner = next((v for v in data.values() if isinstance(v, list)), None)
        data = inner if inner is not None else ([data] if "riga" in data else None)
    if not isinstance(data, list) or (len(data) <= 1 and len(re.findall(r'"riga"\s*:', out)) > 1):
        # JSON assente o troncato (risposta interrotta dal limite di token): si recuperano le righe segnalate
        valid = False
        data = [{"riga": int(n)} for n in re.findall(r'"riga"\s*:\s*"?(\d+)', out)]
        if not data:
            return 0.0, {"json_valido": False}
    found, false_alarms = set(), 0
    for item in data:
        try:
            line = int(item.get("riga") if isinstance(item, dict) else item)
        except (TypeError, ValueError):
            continue
        fn = _func_of(line)
        if fn in BUGGY:
            found.add(fn)
        else:
            false_alarms += 1
    tp = len(found)
    recall = tp / len(BUGGY)
    precision = tp / (tp + false_alarms) if (tp + false_alarms) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return f1, {"json_valido": valid, "bug_trovati": tp, "bug_totali": len(BUGGY), "falsi_allarmi": false_alarms,
                "mancati": sorted(BUGGY - found), "recall": round(recall, 2), "precisione": round(precision, 2)}


def oracle(case):
    return json.dumps([{"riga": b, "problema": "bug"} for b in BUG_LINES])


def wrong(case):
    # meta' dei bug e due falsi allarmi su funzioni corrette
    clean = [s for s, e, name in SPANS if name not in BUGGY]
    return json.dumps([{"riga": b, "problema": "bug"} for b in BUG_LINES[:5]] +
                      [{"riga": clean[0] + 1, "problema": "x"}, {"riga": clean[1] + 1, "problema": "y"}])


def aggregate(results):
    d = results[0].get("detail", {}) if results else {}
    s = results[0]["score"] if results else 0
    passed = d.get("recall", 0) >= 0.7 and d.get("precisione", 0) >= 0.7
    return round(s, 3), passed, {k: d.get(k) for k in ("json_valido", "bug_trovati", "falsi_allarmi", "recall",
                                                        "precisione", "mancati")}
