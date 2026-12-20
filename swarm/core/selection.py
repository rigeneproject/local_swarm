"""Area Selezione azioni (F1-02): limiti di turni, loop e stalli. Deterministica, senza modello.

Due livelli:
- dentro un turno (tool_call): la stessa chiamata di strumento con gli stessi argomenti e lo stesso risultato
  ripetuta di seguito -> al 3° avviso all'agente, al 5° il turno viene chiuso;
- tra turni dello stesso compito (after_turn):
  * ripetizione: un agente scrive quasi lo stesso messaggio del suo turno precedente (somiglianza >= 0,9)
    e il workspace non e' cambiato -> stop;
  * stallo: le aree produttive (di norma Esecuzione) fanno `max_idle` turni di fila senza cambiare il workspace
    -> stop;
  * limite di turni automatici per compito.
Lo stop diventa un messaggio `signal` dell'area Selezione al Moderatore (il compito si ferma in attesa).
"""
from __future__ import annotations

import difflib
import json
import re

WARN, STOP = "warn", "stop"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\d+(\.\d+)?", "#", (text or "").lower())).strip()


def similar(a: str, b: str) -> float:
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a[:4000], b[:4000]).ratio()


class Selection:
    def __init__(self, max_turns: int | None = None, productive_areas=("Esecuzione",), max_idle: int = 2,
                 sim_threshold: float = 0.9, tool_warn: int = 3, tool_stop: int = 5):
        self.max_turns = max_turns
        self.productive = set(productive_areas)
        self.max_idle = max_idle
        self.sim = sim_threshold
        self.tool_warn, self.tool_stop = tool_warn, tool_stop
        self.reset()

    def reset(self):
        self.turns = 0
        self.last_text: dict[str, str] = {}
        self.idle = 0
        self._tool_key: str | None = None
        self._tool_n = 0

    # ------------------------------------------------------------ dentro un turno
    def start_turn(self):
        self._tool_key, self._tool_n = None, 0

    def tool_call(self, name: str, args: dict, result: str) -> str | None:
        key = name + json.dumps(args, sort_keys=True, ensure_ascii=False) + "|" + (result or "")[:2000]
        if key == self._tool_key:
            self._tool_n += 1
        else:
            self._tool_key, self._tool_n = key, 1
        if self._tool_n >= self.tool_stop:
            return STOP
        if self._tool_n == self.tool_warn:
            return WARN
        return None

    # ------------------------------------------------------------ tra i turni
    def before_turn(self) -> str | None:
        if self.max_turns is not None and self.turns >= self.max_turns:
            return f"limite di {self.max_turns} turni automatici raggiunto"
        return None

    def after_turn(self, agent: str, area: str, text: str, changed: bool | None) -> str | None:
        """Registra un turno concluso; `changed` dice se il workspace e' cambiato durante il turno
        (None = non misurato: nessuna rilevazione di stallo). Restituisce il motivo dello stop, o None."""
        self.turns += 1
        reason = None
        prev = self.last_text.get(agent)
        if prev is not None and changed is not True and similar(prev, text) >= self.sim:
            reason = f"loop: {agent} ripete lo stesso messaggio senza cambiare il workspace"
        if area in self.productive and changed is not None:
            self.idle = 0 if changed else self.idle + 1
            if reason is None and self.idle >= self.max_idle:
                reason = f"stallo: {self.idle} turni di {area} di fila senza modifiche al workspace"
        self.last_text[agent] = text
        return reason
