"""Libreria comune delle batterie FV: chiamate a Ollama, estrazione JSON, esecuzione e autotest.

Interfaccia di una batteria "a risposta singola" (modulo b_*.py):
    NAME, AREA, NUM_CTX, NUM_PREDICT
    CASES: list[dict]                     ogni caso ha almeno "id"
    messages(case) -> list[dict]          messaggi per /api/chat
    score(case, output) -> (float 0..1, dict dettagli)
    oracle(case) -> str                   risposta perfetta (autotest: deve valere 1.0)
    wrong(case) -> str                    risposta sbagliata (autotest: deve valere < 1.0)
    aggregate(results) -> (score, passed, metrics)   opzionale
Batterie speciali (coding, prestazioni) definiscono invece run(model, cfg) e selftest().
"""
from __future__ import annotations

import json
import re
import subprocess
import time
import urllib.request

HOST = "http://127.0.0.1:11434"
_CAPS: dict[str, list[str]] = {}
# Contesto unico per tutte le batterie: cambiare num_ctx tra una chiamata e l'altra obbliga Ollama
# a ricaricare il modello (15-25 s ogni volta, e un caricamento fallito nella prima prova reale).
RUN_NUM_CTX = 32768
# Risposta salvata per intero (fino a 40k caratteri) cosi' i criteri si possono ricalcolare dopo una correzione.
OUTPUT_KEEP = 40000


def _post(path: str, body: dict, timeout: int = 1800) -> dict:
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def capabilities(model: str) -> list[str]:
    if model not in _CAPS:
        _CAPS[model] = _post("/api/show", {"model": model}).get("capabilities", [])
    return _CAPS[model]


def chat(model: str, messages: list[dict], *, tools=None, num_ctx: int | None = None, num_predict: int = 1024,
         temperature: float = 0.2, think: bool = False, keep_alive: str = "10m") -> dict:
    num_ctx = max(num_ctx or 0, RUN_NUM_CTX)
    body = {"model": model, "messages": messages, "stream": False, "keep_alive": keep_alive,
            "options": {"num_ctx": num_ctx, "num_predict": num_predict, "temperature": temperature}}
    if tools:
        body["tools"] = tools
    if "thinking" in capabilities(model):
        body["think"] = bool(think)
    t0 = time.time()
    r = _post("/api/chat", body)
    m = r.get("message", {})
    ev = r.get("eval_count", 0)
    return {
        "content": m.get("content") or "",
        "thinking": m.get("thinking") or "",
        "tool_calls": m.get("tool_calls") or [],
        "prompt_tokens": r.get("prompt_eval_count", 0),
        "gen_tokens": ev,
        "gen_tps": round(ev / max(r.get("eval_duration", 1) / 1e9, 1e-9), 1),
        "wall_s": round(time.time() - t0, 1),
        "done_reason": r.get("done_reason"),
    }


def unload_all():
    try:
        with urllib.request.urlopen(HOST + "/api/ps", timeout=30) as r:
            models = json.loads(r.read()).get("models", [])
        for m in models:
            _post("/api/generate", {"model": m["name"], "keep_alive": 0})
    except Exception:  # noqa: BLE001
        pass


def free_ram_gb() -> float:
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                         capture_output=True, text=True).stdout.strip()
    try:
        return round(int(out) / 1024 / 1024, 1)
    except ValueError:
        return -1.0


def extract_json(text: str):
    """Primo oggetto o lista JSON valido nel testo (anche dentro ```json ... ```). None se assente."""
    if not text:
        return None
    for block in re.findall(r"```(?:json)?\s*(.*?)```", text, re.S):
        try:
            return json.loads(block)
        except json.JSONDecodeError:
            pass
    for i, ch in enumerate(text):
        if ch not in "[{":
            continue
        depth, in_str, esc = 0, False, False
        for j in range(i, len(text)):
            c = text[j]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            elif c == '"':
                in_str = True
            elif c in "[{":
                depth += 1
            elif c in "]}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[i:j + 1])
                    except json.JSONDecodeError:
                        break
    return None


def strip_thinking(text: str) -> str:
    """Rimuove eventuali blocchi <think>...</think> lasciati nel contenuto."""
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def default_aggregate(results: list[dict]):
    s = sum(r["score"] for r in results) / max(len(results), 1)
    return round(s, 3), s >= 0.8, {}


def run_battery(mod, model: str, cfg: dict) -> dict:
    """Esegue una batteria a risposta singola su un modello."""
    if hasattr(mod, "run"):
        return mod.run(model, cfg)
    results, t0 = [], time.time()
    for case in mod.CASES:
        try:
            r = chat(model, mod.messages(case), num_ctx=getattr(mod, "NUM_CTX", 16384),
                     num_predict=getattr(mod, "NUM_PREDICT", 1024), think=cfg.get("think", False))
            out = strip_thinking(r["content"])
            sc, det = mod.score(case, out)
            results.append({"id": case["id"], "score": round(sc, 3), "detail": det, "output": out[:OUTPUT_KEEP], "output_len": len(out),
                            "gen_tps": r["gen_tps"], "wall_s": r["wall_s"], "gen_tokens": r["gen_tokens"],
                            "thinking_chars": len(r["thinking"]), "done_reason": r["done_reason"]})
        except Exception as e:  # noqa: BLE001
            results.append({"id": case["id"], "score": 0.0, "detail": {"errore": f"{type(e).__name__}: {e}"}})
    agg = getattr(mod, "aggregate", default_aggregate)
    score, passed, metrics = agg(results)
    return {"battery": mod.NAME, "area": mod.AREA, "model": model, "think": cfg.get("think", False),
            "score": score, "passed": bool(passed), "metrics": metrics,
            "wall_s": round(time.time() - t0, 1), "cases": results}


def selftest_simple(mod) -> list[tuple[str, bool, str]]:
    """Verifica i criteri: l'oracolo deve valere 1.0, la risposta sbagliata meno di 1.0."""
    out = []
    for case in mod.CASES:
        so, do = mod.score(case, mod.oracle(case))
        sw, dw = mod.score(case, mod.wrong(case))
        ok = abs(so - 1.0) < 1e-9 and sw < 1.0
        out.append((f"{mod.NAME}/{case['id']}", ok, "" if ok else f"oracolo={so} {do} | sbagliata={sw} {dw}"))
    return out
