"""Registro eventi e metriche per agente (F0-05).

Ogni evento e' una riga JSON in sessions/events_<data>.jsonl con trace_id, cosi' un compito si ricostruisce
dall'ingresso all'esito (RF-03) con trace() o con `python bench\\trace.py <trace_id>`.
Eventi: sent, dropped, invalid, undelivered (bus); turn, tool (agenti); note (runtime).
Metriche per agente: turni, passi con strumenti, token, secondi, caricamenti, errori; salvate in metrics_<data>.json.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

METRIC_KEYS = ("turns", "tool_calls", "prompt_tokens", "gen_tokens", "wall_s", "load_s", "errors", "dropped")


class EventLog:
    def __init__(self, path: Path | None):
        self.path = Path(path) if path else None
        self.events: list[dict] = []
        self.metrics: dict[str, dict] = {}
        self._lock = threading.Lock()
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, ev: str, trace_id: str | None = None, **data) -> dict:
        rec = {"ev": ev, "ts": round(time.time(), 3), "trace_id": trace_id, **data}
        with self._lock:
            self.events.append(rec)
            if self.path:
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def add_metric(self, agent: str, **inc):
        m = self.metrics.setdefault(agent, {k: 0 for k in METRIC_KEYS})
        for k, v in inc.items():
            m[k] = round(m.get(k, 0) + (v or 0), 1)

    def save_metrics(self, path: Path):
        Path(path).write_text(json.dumps(self.metrics, ensure_ascii=False, indent=1), encoding="utf-8")


def load(path: Path) -> list[dict]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def trace(events: list[dict], trace_id: str) -> list[dict]:
    """Eventi del compito in ordine di tempo; per i messaggi controlla che ogni parent_id esista (catena integra)."""
    evs = sorted((e for e in events if e.get("trace_id") == trace_id), key=lambda e: e["ts"])
    return evs


def chain_problems(evs: list[dict]) -> list[str]:
    """Buchi nella catena: messaggi il cui parent_id non e' tra i messaggi del compito."""
    ids = {e["env"]["id"] for e in evs if e["ev"] == "sent"}
    probs = []
    roots = 0
    for e in evs:
        if e["ev"] != "sent":
            continue
        p = e["env"].get("parent_id")
        if p is None:
            roots += 1
        elif p not in ids:
            probs.append(f"messaggio {e['env']['id']}: parent_id {p} assente")
    if roots != 1:
        probs.append(f"{roots} messaggi senza genitore (atteso 1: l'ingresso)")
    return probs
