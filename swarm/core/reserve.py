"""Riserva di turni per la verifica e stima della domanda di turni (F2-11, idea da SPEACE-WSNE-28 scheda 7).

- Riserva: quando restano `reserve` turni automatici, le aree di lavoro non ne usano piu'. Se c'e' lavoro non
  ancora verificato il turno va al Revisore (area con la route "done"); se il Revisore ha appena verificato, il
  compito si ferma li' col suo resoconto. Cosi' nessun compito si chiude per il limite di turni con lavoro che
  nessuno ha controllato. La logica sta in Brain; qui le regole pure.
- Domanda: per ogni etichetta del Talamo una media mobile dei turni usati, D <- 0,75 D + 0,25 Y. Un compito
  fermato dal limite conta un turno in piu' (domanda vera sconosciuta, almeno uno oltre il limite).
  E' solo un'indicazione per il Moderatore: non cambia il limite.
"""
from __future__ import annotations

import json
from pathlib import Path

ALPHA = 0.25
PRIOR = 4.0


def reserve_due(max_turns: int | None, turns: int, reserve: int) -> bool:
    """True se i turni rimasti sono solo quelli tenuti per la verifica: un'area di lavoro non ne usa piu'.
    Brain li da' al Revisore se c'e' lavoro non verificato, altrimenti chiude: l'ultima parola resta la verifica."""
    return max_turns is not None and reserve > 0 and max_turns - turns <= reserve


class TurnDemand:
    def __init__(self, path: Path, prior: float = PRIOR, alpha: float = ALPHA):
        self.path = Path(path)
        self.prior, self.alpha = prior, alpha
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}

    def expected(self, label: str | None) -> float:
        return float(self.data.get(label or "?", {}).get("D", self.prior))

    def update(self, label: str | None, turns: int, hit_limit: bool) -> dict:
        key = label or "?"
        y = turns + (1 if hit_limit else 0)
        d = (1 - self.alpha) * self.expected(key) + self.alpha * y
        rec = self.data.get(key, {"n": 0})
        rec.update(D=round(d, 3), n=rec.get("n", 0) + 1, ultimo=y)
        self.data[key] = rec
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=1, ensure_ascii=False), encoding="utf-8")
        return {"label": key, "Y": y, "D": rec["D"], "n": rec["n"]}
