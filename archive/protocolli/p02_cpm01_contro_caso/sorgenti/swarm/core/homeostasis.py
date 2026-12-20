"""Area Omeostasi (F1-01): guardie della macchina e scheduler a fasi per modello. Deterministica.

Guardie (RNF-01, RNF-02): check(stats, guard) -> azioni, funzione pura chiamata ogni 2 s dal server.
  RAM libera < min_free_ram_gb (2,5)   -> avviso al Moderatore
  RAM libera < abort_free_ram_gb (1,2) -> interruzione della generazione
  disco C: < min_free_disk_gb (5)      -> pausa (le scritture sono gia' rifiutate dagli strumenti)
  file di paging oltre max_swap_pct    -> avviso
Ammissione: admit(stats, guard) prima di caricare un modello; sotto 2,5 GB liberi il caricamento attende.

Scheduler (RNF-03): pick(queue, loaded, model_of, now) sceglie il prossimo messaggio da consegnare.
  1. priorita' 3 prima di tutto;
  2. un messaggio che aspetta da piu' di 120 s;
  3. affinita': un messaggio per il modello gia' caricato;
  4. altrimenti in ordine di arrivo.
I messaggi per aree senza modello (deterministiche) contano come "gia' caricati": costano zero.
Swaps conta gli scambi di modello per compito e il rapporto con i turni.
"""
from __future__ import annotations

import time
from typing import Callable

MAX_WAIT_S = 120


def check(stats: dict, guard: dict) -> list[tuple[str, str]]:
    """Azioni da compiere per le misure attuali: lista di (azione, motivo); azione in warn|abort|pause."""
    out = []
    ram = stats.get("ram_free_gb")
    if ram is not None:
        if ram < guard["abort_free_ram_gb"]:
            out.append(("abort", f"RAM critica ({ram} GB liberi): generazione interrotta per evitare blocchi"))
        elif ram < guard["min_free_ram_gb"]:
            out.append(("warn", f"RAM libera bassa ({ram} GB)"))
    disk = stats.get("disk_free_gb")
    if disk is not None and disk < guard["min_free_disk_gb"]:
        out.append(("pause", f"Spazio disco basso ({disk} GB): swarm in pausa, scritture bloccate"))
    swap = stats.get("swap_pct")
    if swap is not None and swap > guard.get("max_swap_pct", 60):
        out.append(("warn", f"File di paging molto usato ({swap}%)"))
    return out


def admit(stats: dict, guard: dict) -> tuple[bool, str]:
    ram = stats.get("ram_free_gb", 0)
    if ram < guard["min_free_ram_gb"]:
        return False, f"RAM libera insufficiente per caricare un modello ({ram} GB < {guard['min_free_ram_gb']})"
    return True, ""


def pick(queue: list[dict], loaded: str | None, model_of: Callable[[dict], str | None],
         now: float | None = None, queued_at: dict | None = None) -> int:
    """Indice del messaggio da consegnare. queued_at: id della busta -> istante di arrivo in coda."""
    if not queue:
        raise IndexError("coda vuota")
    now = time.time() if now is None else now
    queued_at = queued_at or {}
    for i, env in enumerate(queue):
        if env.get("priority", 1) >= 3:
            return i
    for i, env in enumerate(queue):
        if now - queued_at.get(env["id"], now) > MAX_WAIT_S:
            return i
    for i, env in enumerate(queue):
        m = model_of(env)
        if m is None or m == loaded:
            return i
    return 0


class Swaps:
    """Scambi di modello grande per compito (RNF-03: al massimo 1 ogni 3 turni in media)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.swaps = 0
        self.loads = 0
        self.turns = 0

    def model_change(self, before: str | None, after: str):
        if before is None:
            self.loads += 1      # primo caricamento: non e' uno scambio
        elif before != after:
            self.swaps += 1

    def turn(self):
        self.turns += 1

    def report(self) -> dict:
        return {"turni": self.turns, "scambi": self.swaps, "caricamenti": self.loads,
                "scambi_per_turno": round(self.swaps / self.turns, 2) if self.turns else 0.0,
                "rnf03_ok": self.turns == 0 or self.swaps / self.turns <= 1 / 3 + 1e-9}
