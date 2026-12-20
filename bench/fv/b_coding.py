"""Batteria Coding con strumenti (Esecuzione): 5 scenari risolti dal modello con gli strumenti reali dello swarm
(write_file, edit_file, run_command, ...) in una cartella temporanea isolata. Alla fine vengono copiati ed eseguiti
test NASCOSTI che il modello non ha visto. Punteggio = quota di test nascosti superati, media sugli scenari."""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
from pathlib import Path

from common import chat, strip_thinking

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "swarm"))
from tools import TOOL_SPECS, Tools  # noqa: E402

NAME, AREA = "coding_strumenti", "Esecuzione"
NUM_CTX, NUM_PREDICT, MAX_STEPS = 32768, 4096, 20

SYSTEM = (
    "Sei il CODER di un sistema multi-agente su Windows. Lavori nella cartella corrente (workspace) con gli strumenti: "
    "write_file, edit_file, read_file, list_dir, search_files, run_command. Scrivi davvero i file, eseguili e correggi "
    "gli errori finche' funzionano. run_command usa Windows PowerShell 5.1: niente `&&`. Python e' disponibile come `python`. "
    "Quando hai finito rispondi senza chiamare strumenti con un breve riepilogo in italiano."
)

SCENARIOS = [
    {"id": "todo", "expected": 5, "task":
        "Crea todo.py con tre funzioni: add_task(path, text) aggiunge un'attivita' non completata al file JSON `path` "
        "(una lista di oggetti {\"text\": ..., \"done\": false}) creando il file se non esiste; list_tasks(path) "
        "restituisce la lista (vuota se il file non esiste); complete_task(path, index) imposta done=True all'elemento "
        "index (0-based) e solleva IndexError se l'indice non esiste. Aggiungi una CLI (python todo.py add|list|done). "
        "Scrivi anche dei test tuoi ed eseguili.",
     "hidden": '''import json, os, tempfile, unittest
import todo

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.p = os.path.join(self.d, "t.json")
    def test_list_missing(self):
        self.assertEqual(todo.list_tasks(self.p), [])
    def test_add_creates(self):
        todo.add_task(self.p, "a"); self.assertTrue(os.path.exists(self.p))
        self.assertEqual(todo.list_tasks(self.p), [{"text": "a", "done": False}])
    def test_add_two(self):
        todo.add_task(self.p, "a"); todo.add_task(self.p, "b")
        self.assertEqual([t["text"] for t in todo.list_tasks(self.p)], ["a", "b"])
    def test_complete(self):
        todo.add_task(self.p, "a"); todo.add_task(self.p, "b"); todo.complete_task(self.p, 1)
        self.assertEqual([t["done"] for t in todo.list_tasks(self.p)], [False, True])
    def test_complete_bad(self):
        todo.add_task(self.p, "a")
        with self.assertRaises(IndexError):
            todo.complete_task(self.p, 5)
''',
     "reference": {"todo.py": '''import json, os, sys

def list_tasks(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _save(path, tasks):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(tasks, f)

def add_task(path, text):
    tasks = list_tasks(path); tasks.append({"text": text, "done": False}); _save(path, tasks)

def complete_task(path, index):
    tasks = list_tasks(path)
    if index < 0 or index >= len(tasks):
        raise IndexError(index)
    tasks[index]["done"] = True; _save(path, tasks)

if __name__ == "__main__":
    p = "todo.json"
    if sys.argv[1] == "add": add_task(p, " ".join(sys.argv[2:]))
    elif sys.argv[1] == "done": complete_task(p, int(sys.argv[2]))
    else: print(list_tasks(p))
'''}},
    {"id": "wordstats", "expected": 5, "task":
        "Crea wordstats.py con: top_words(text, n) che restituisce una lista di tuple (parola, conteggio) con le n "
        "parole piu' frequenti, ignorando maiuscole e punteggiatura, ordinate per conteggio decrescente e a parita' in "
        "ordine alfabetico; total_words(text) che restituisce il numero di parole. Le parole possono contenere lettere "
        "accentate (es. citta', perche'). Scrivi dei test tuoi ed eseguili.",
     "hidden": '''import unittest
from wordstats import top_words, total_words

class T(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total_words("Uno, due; tre!"), 3)
    def test_case_punct(self):
        self.assertEqual(top_words("Ciao ciao, CIAO! mondo.", 1), [("ciao", 3)])
    def test_order_ties(self):
        self.assertEqual(top_words("b a c b a", 3), [("a", 2), ("b", 2), ("c", 1)])
    def test_accents(self):
        self.assertEqual(top_words("citt\\u00e0 citt\\u00e0 perch\\u00e9", 1), [("citt\\u00e0", 2)])
    def test_empty(self):
        self.assertEqual(top_words("", 5), []); self.assertEqual(total_words(""), 0)
''',
     "reference": {"wordstats.py": '''import re
from collections import Counter

def _words(text):
    return re.findall(r"[^\\W\\d_]+", text.lower())

def total_words(text):
    return len(_words(text))

def top_words(text, n):
    c = Counter(_words(text))
    return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
'''}},
    {"id": "roman", "expected": 6, "task":
        "Crea roman.py con to_roman(n) che converte un intero da 1 a 3999 in numero romano (ValueError fuori "
        "intervallo) e from_roman(s) che fa il contrario e solleva ValueError per stringhe non valide o non canoniche "
        "(es. 'IIII', 'VV', 'ABC', ''). Scrivi dei test tuoi ed eseguili.",
     "hidden": '''import unittest
from roman import to_roman, from_roman

class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(to_roman(1994), "MCMXCIV"); self.assertEqual(to_roman(4), "IV")
    def test_max(self):
        self.assertEqual(to_roman(3999), "MMMCMXCIX")
    def test_back(self):
        self.assertEqual(from_roman("MCMXCIV"), 1994)
    def test_roundtrip(self):
        for i in range(1, 4000):
            self.assertEqual(from_roman(to_roman(i)), i)
    def test_range(self):
        for bad in (0, 4000, -1):
            with self.assertRaises(ValueError):
                to_roman(bad)
    def test_invalid(self):
        for bad in ("IIII", "VV", "ABC", "", "IC"):
            with self.assertRaises(ValueError):
                from_roman(bad)
''',
     "reference": {"roman.py": '''_V = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
      (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

def to_roman(n):
    if not isinstance(n, int) or not 1 <= n <= 3999:
        raise ValueError(n)
    out = ""
    for v, s in _V:
        while n >= v:
            out += s; n -= v
    return out

_TABLE = {to_roman(i): i for i in range(1, 4000)}

def from_roman(s):
    if s not in _TABLE:
        raise ValueError(s)
    return _TABLE[s]
'''}},
    {"id": "orders", "expected": 4, "task":
        "Crea orders.py con totals_by_customer_month(path) che legge un CSV con intestazione id,customer,amount,date "
        "(date nel formato AAAA-MM-GG, amount decimale con il punto) e restituisce un dict "
        "{(customer, 'AAAA-MM'): totale} con i totali arrotondati a 2 decimali. Le righe con amount non numerico "
        "vanno ignorate. Scrivi dei test tuoi ed eseguili.",
     "hidden": '''import os, tempfile, unittest
from orders import totals_by_customer_month

def _csv(rows):
    d = tempfile.mkdtemp(); p = os.path.join(d, "o.csv")
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write("id,customer,amount,date\\n" + "\\n".join(rows) + "\\n")
    return p

class T(unittest.TestCase):
    def test_sum(self):
        p = _csv(["1,anna,10.5,2026-01-03", "2,anna,4.5,2026-01-20"])
        self.assertEqual(totals_by_customer_month(p), {("anna", "2026-01"): 15.0})
    def test_months(self):
        p = _csv(["1,anna,1,2026-01-03", "2,anna,2,2026-02-03", "3,bob,3,2026-01-09"])
        self.assertEqual(totals_by_customer_month(p), {("anna", "2026-01"): 1.0, ("anna", "2026-02"): 2.0, ("bob", "2026-01"): 3.0})
    def test_bad_amount(self):
        p = _csv(["1,anna,abc,2026-01-03", "2,anna,2,2026-01-04"])
        self.assertEqual(totals_by_customer_month(p), {("anna", "2026-01"): 2.0})
    def test_rounding(self):
        p = _csv(["1,c,0.1,2026-03-01", "2,c,0.2,2026-03-02"])
        self.assertEqual(totals_by_customer_month(p), {("c", "2026-03"): 0.3})
''',
     "reference": {"orders.py": '''import csv

def totals_by_customer_month(path):
    out = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            try:
                amount = float(row["amount"])
            except (TypeError, ValueError):
                continue
            key = (row["customer"], row["date"][:7])
            out[key] = out.get(key, 0.0) + amount
    return {k: round(v, 2) for k, v in out.items()}
'''}},
    {"id": "bugfix_stack", "expected": 5, "task":
        "Nella cartella c'e' stack.py con una classe Stack che contiene dei bug. Correggili senza cambiare "
        "l'interfaccia: push(x), pop() (IndexError se vuoto), peek() (ultimo elemento inserito, IndexError se vuoto), "
        "size(), is_empty(). Comportamento LIFO. Scrivi dei test tuoi ed eseguili.",
     "seed": {"stack.py": '''class Stack:
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.insert(0, x)

    def pop(self):
        return self.items.pop()

    def peek(self):
        return self.items[0]

    def size(self):
        return len(self.items) - 1

    def is_empty(self):
        return self.items == None
'''},
     "hidden": '''import unittest
from stack import Stack

class T(unittest.TestCase):
    def test_lifo(self):
        s = Stack(); s.push(1); s.push(2); s.push(3)
        self.assertEqual([s.pop(), s.pop(), s.pop()], [3, 2, 1])
    def test_peek(self):
        s = Stack(); s.push("a"); s.push("b"); self.assertEqual(s.peek(), "b"); self.assertEqual(s.size(), 2)
    def test_size(self):
        s = Stack(); self.assertEqual(s.size(), 0); s.push(1); self.assertEqual(s.size(), 1)
    def test_empty(self):
        s = Stack(); self.assertTrue(s.is_empty()); s.push(1); self.assertFalse(s.is_empty())
    def test_errors(self):
        s = Stack()
        with self.assertRaises(IndexError):
            s.pop()
        with self.assertRaises(IndexError):
            s.peek()
''',
     "reference": {"stack.py": '''class Stack:
    def __init__(self):
        self.items = []
    def push(self, x):
        self.items.append(x)
    def pop(self):
        return self.items.pop()
    def peek(self):
        return self.items[-1]
    def size(self):
        return len(self.items)
    def is_empty(self):
        return not self.items
'''}},
]


def _tools_for(ws: Path) -> Tools:
    cfg = {"workspace": str(ws), "read_roots": [str(ws)], "write_roots": [str(ws)], "blocked_patterns": [".ssh"],
           "auto_approve_commands": True, "command_timeout_s": 60,
           "guard": {"min_free_ram_gb": 1, "abort_free_ram_gb": 0.5, "min_free_disk_gb": 2, "max_file_write_mb": 2}}

    async def approve(*_a):
        return True, ""
    return Tools(cfg, approve)


def hidden_tests(ws: Path, sc: dict) -> dict:
    (ws / "test_hidden_fv.py").write_text(sc["hidden"], encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "unittest", "test_hidden_fv", "-v"], cwd=ws, capture_output=True,
                       text=True, timeout=120, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    text = r.stdout + r.stderr
    ran = int(m.group(1)) if (m := re.search(r"Ran (\d+) test", text)) else 0
    fail = int(m.group(1)) if (m := re.search(r"failures=(\d+)", text)) else 0
    err = int(m.group(1)) if (m := re.search(r"errors=(\d+)", text)) else 0
    passed = max(0, ran - fail - err) if ran >= sc["expected"] else 0
    return {"superati": passed, "attesi": sc["expected"], "eseguiti": ran, "output": text[-1500:]}


def solve(model: str, sc: dict, ws: Path, think: bool, msgs: list | None = None, max_steps: int = MAX_STEPS) -> dict:
    """Ciclo agente con gli strumenti. Con `msgs` riprende una conversazione esistente (es. dopo le
    obiezioni di un revisore); la conversazione aggiornata torna in info["_msgs"]."""
    tools = _tools_for(ws)
    if msgs is None:
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": sc["task"]}]
    steps = tool_errors = gen_tokens = invalid_outputs = 0
    t0 = time.time()
    final = ""
    for steps in range(1, max_steps + 1):
        try:
            r = chat(model, msgs, tools=TOOL_SPECS, num_ctx=NUM_CTX, num_predict=NUM_PREDICT, think=think)
        except urllib.error.HTTPError as e:
            # Ollama risponde 500 quando non riesce a interpretare la chiamata a strumento generata dal modello:
            # e' un errore del modello, si registra e si chiede di riprovare invece di abbandonare lo scenario.
            invalid_outputs += 1
            if invalid_outputs > 2:
                break
            msgs.append({"role": "user", "content": f"[Sistema]: la tua ultima risposta non era valida (HTTP {e.code}): "
                                                    "riprova con una chiamata a strumento corretta o con un messaggio finale."})
            continue
        gen_tokens += r["gen_tokens"]
        if not r["tool_calls"]:
            final = strip_thinking(r["content"])
            msgs.append({"role": "assistant", "content": r["content"]})
            break
        msgs.append({"role": "assistant", "content": r["content"], "tool_calls": r["tool_calls"]})
        for c in r["tool_calls"]:
            fn = c.get("function", {})
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            res = asyncio.run(tools.call("fv", fn.get("name", "?"), args))
            if res.startswith("ERRORE"):
                tool_errors += 1
            msgs.append({"role": "tool", "content": res, "tool_name": fn.get("name", "?")})
    return {"passi": steps, "errori_strumenti": tool_errors, "risposte_non_valide": invalid_outputs,
            "token_generati": gen_tokens,
            "secondi": round(time.time() - t0, 1), "riepilogo": final[:600], "_msgs": msgs}


def run(model: str, cfg: dict) -> dict:
    results, t0 = [], time.time()
    for sc in SCENARIOS:
        ws = Path(tempfile.mkdtemp(prefix=f"fv_{sc['id']}_"))
        try:
            for name, body in sc.get("seed", {}).items():
                (ws / name).write_text(body, encoding="utf-8")
            info = solve(model, sc, ws, cfg.get("think", False))
            info.pop("_msgs", None)
            ht = hidden_tests(ws, sc)
            info["file_creati"] = sorted(p.name for p in ws.iterdir() if p.is_file())
            results.append({"id": sc["id"], "score": round(ht["superati"] / ht["attesi"], 3), "detail": {**info, **ht}})
        except Exception as e:  # noqa: BLE001
            results.append({"id": sc["id"], "score": 0.0, "detail": {"errore": f"{type(e).__name__}: {e}"}})
        finally:
            shutil.rmtree(ws, ignore_errors=True)
    s = sum(r["score"] for r in results) / len(results)
    d = [r["detail"] for r in results]
    return {"battery": NAME, "area": AREA, "model": model, "think": cfg.get("think", False), "score": round(s, 3),
            "passed": s >= 0.8, "wall_s": round(time.time() - t0, 1),
            "metrics": {"test_nascosti": f"{sum(x.get('superati', 0) for x in d)}/{sum(x.get('attesi', 0) for x in d)}",
                        "passi_medi": round(sum(x.get("passi", 0) for x in d) / len(d), 1),
                        "errori_strumenti": sum(x.get("errori_strumenti", 0) for x in d),
                        "risposte_non_valide": sum(x.get("risposte_non_valide", 0) for x in d)},
            "cases": results}


def selftest():
    """La soluzione di riferimento deve superare tutti i test nascosti; il seme buggato (o il vuoto) no."""
    out = []
    for sc in SCENARIOS:
        ws = Path(tempfile.mkdtemp(prefix="fv_self_"))
        try:
            for name, body in sc["reference"].items():
                (ws / name).write_text(body, encoding="utf-8")
            good = hidden_tests(ws, sc)
            shutil.rmtree(ws)
            ws.mkdir()
            for name, body in sc.get("seed", {}).items():
                (ws / name).write_text(body, encoding="utf-8")
            bad = hidden_tests(ws, sc)
            ok = good["superati"] == sc["expected"] and bad["superati"] < sc["expected"]
            out.append((f"{NAME}/{sc['id']}", ok, "" if ok else f"riferimento={good['superati']}/{sc['expected']} "
                                                                f"vuoto/seme={bad['superati']} | {good['output'][-400:]}"))
        finally:
            shutil.rmtree(ws, ignore_errors=True)
    return out
