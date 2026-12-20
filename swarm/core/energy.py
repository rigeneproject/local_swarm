"""F2-05 / F2-12: energia della GPU per compito e per scambio di modello, lorda e netta.

Netta = lorda - consumo di fondo della GPU (watt a riposo x secondi). Il fondo si misura per qualche
secondo prima e dopo il compito, senza chiamate al modello; si usa la media delle due misure.
L'energia di uno scambio e' una stima: fase di scarico/attesa RAM + quota di caricamento della prima
chiamata al nuovo modello (energia della chiamata x load_s / durata della chiamata).
"""
import asyncio
import time
from typing import Callable

_now = time.monotonic      # sostituibili nei test senza toccare l'orologio di asyncio
_sleep = asyncio.sleep


def net(gross_j: float | None, base_w: float | None, seconds: float) -> float | None:
    """Energia al netto del fondo; mai negativa. None se manca la misura lorda."""
    if gross_j is None:
        return None
    if base_w is None:
        return round(gross_j, 1)
    return round(max(gross_j - base_w * seconds, 0.0), 1)


def load_share(call_j: float | None, call_s: float, load_s: float) -> float | None:
    """Quota dell'energia di una chiamata spesa nel caricamento del modello."""
    if call_j is None or call_s <= 0 or load_s <= 0:
        return None
    return call_j * min(load_s / call_s, 1.0)


async def baseline_w(read: Callable[[], float | None], seconds: float = 5.0) -> float | None:
    """Potenza media della GPU (W) su una finestra senza lavoro del modello."""
    if seconds <= 0:
        return None
    e0, t0 = read(), _now()
    await _sleep(seconds)
    e1, t1 = read(), _now()
    if e0 is None or e1 is None or e1 < e0 or t1 <= t0:
        return None
    return round((e1 - e0) / (t1 - t0), 1)


class TaskEnergy:
    """Energia di un compito: contatore all'inizio e alla fine, fondo prima e dopo, scambi."""

    def __init__(self, read: Callable[[], float | None]):
        self.read = read
        self.reset()

    def reset(self):
        self.e0 = self.t0 = self.e1 = self.t1 = None
        self.base_before = self.base_after = None
        self.swaps: list[dict] = []
        self.pending: dict | None = None

    def begin(self, base_before: float | None):
        self.reset()
        self.base_before = base_before
        self.e0, self.t0 = self.read(), _now()

    @property
    def base_w(self) -> float | None:
        vals = [b for b in (self.base_before, self.base_after) if b is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    # --- scambi di modello
    def swap_start(self, before: str | None, after: str) -> dict:
        return {"before": before, "after": after, "e": self.read(), "t": _now()}

    def swap_ready(self, mark: dict):
        """Fine della fase di scarico/ammissione: il caricamento vero avviene alla prima chiamata."""
        e1 = self.read()
        mark["phase_j"] = e1 - mark["e"] if mark["e"] is not None and e1 is not None and e1 >= mark["e"] else None
        mark["phase_s"] = _now() - mark["t"]
        self.pending = mark

    def call_done(self, model: str, call_j: float | None, call_s: float, load_s: float) -> dict | None:
        """Dopo una chiamata a Ollama: se c'era uno scambio in sospeso verso questo modello, lo chiude."""
        p = self.pending
        if p is None or p["after"] != model:
            return None
        self.pending = None
        share = load_share(call_j, call_s, load_s)
        gross = None if p["phase_j"] is None and share is None else (p["phase_j"] or 0.0) + (share or 0.0)
        secs = p["phase_s"] + min(load_s, call_s)
        rec = {"before": p["before"], "after": model, "seconds": round(secs, 1),
               "gross_j": None if gross is None else round(gross, 1),
               "net_j": net(gross, self.base_before, secs), "load_s": round(load_s, 1)}
        self.swaps.append(rec)
        return rec

    def stop(self):
        """Ferma il contatore del compito; poi si misura il fondo finale e si chiama finish."""
        self.e1, self.t1 = self.read(), _now()
        self.pending = None

    def finish(self, base_after: float | None) -> dict:
        self.base_after = base_after
        return self.report()

    def report(self) -> dict:
        e1, t1 = self.e1, self.t1
        secs = (t1 - self.t0) if t1 is not None and self.t0 is not None else 0.0
        gross = (e1 - self.e0) if self.e0 is not None and e1 is not None and e1 >= self.e0 else None
        swap_g = [s["gross_j"] for s in self.swaps if s["gross_j"] is not None]
        swap_n = [s["net_j"] for s in self.swaps if s["net_j"] is not None]
        return {"seconds": round(secs, 1), "gross_j": None if gross is None else round(gross, 1),
                "base_w": self.base_w, "base_before_w": self.base_before, "base_after_w": self.base_after,
                "net_j": net(gross, self.base_w, secs),
                # cambi di modello: primo caricamento (before None) + scambi veri, come in homeostasis.Swaps
                "model_changes": len(self.swaps), "swaps": sum(1 for s in self.swaps if s["before"] is not None),
                "swap_gross_j": round(sum(swap_g), 1) if swap_g else None,
                "swap_net_j": round(sum(swap_n), 1) if swap_n else None}
