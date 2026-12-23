"""Lo strato che cambia: fenotipo (come si esprime il genoma), episodi, versioni. Tutto reversibile."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import time
from collections import Counter
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
INIZIALE = {"riflesso": True, "rotta": ["rapido", "esperto"], "silenziati": {}, "tentativi": {"rapido": 1, "esperto": 1},
            "pensiero": {"rapido": 500, "esperto": 0}, "esempi": 0, "adattatori": {"rapido": None, "esperto": None}}


def scrivi(p: Path, o) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    for i in range(20):         # su Windows la sostituzione fallisce se l'interfaccia sta leggendo il file
        try:
            t.replace(p)
            return
        except PermissionError:
            if i == 19:
                raise
            time.sleep(0.05)


def _terne(t: str) -> Counter:
    t = re.sub(r"\s+", " ", t.lower())
    return Counter(t[i:i + 4] for i in range(len(t) - 3))


def somiglianza(a: str, b: str) -> float:
    x, y = _terne(a), _terne(b)
    n = math.sqrt(sum(v * v for v in x.values()) * sum(v * v for v in y.values()))
    return sum(v * y[k] for k, v in x.items()) / n if n else 0.0


class Epigenoma:
    def __init__(self, radice: Path = RADICE):
        self.e, self.abilita_dir = radice / "epigenoma", radice / "genoma" / "abilita"
        f = self.e / "fenotipo.json"
        self.stato = json.loads(f.read_text("utf-8")) if f.exists() else {"generazione": 0, "fenotipo": copy.deepcopy(INIZIALE)}
        ep = self.e / "episodi.jsonl"
        self.episodi = [json.loads(r) for r in ep.read_text("utf-8").splitlines() if r] if ep.exists() else []

    @property
    def fenotipo(self) -> dict:
        return copy.deepcopy(self.stato["fenotipo"])

    # --- episodi e abilita'
    def ricorda(self, compito, esito: dict) -> None:
        """Solo compiti di esperienza: sentinelle e prova non devono mai entrare in memoria."""
        if compito.insieme != "esperienza" or "#" in compito.id:
            raise ValueError(f"{compito.id}: un compito di '{compito.insieme}' non puo' entrare in memoria")
        vecchi = [t for x in self.episodi if x["id"] == compito.id for t in x["tentativi"]]     # gli errori passati restano: servono da lezione
        self.episodi = [x for x in self.episodi if x["id"] != compito.id]
        self.episodi.append({"id": compito.id, "famiglia": compito.famiglia, "testo": compito.testo, "risolto": esito["risolto"],
                             "livello": esito["livello"], "codice": esito["codice"] if esito["risolto"] else None,
                             "tentativi": vecchi + [{k: t[k] for k in ("livello", "codice", "ok", "nascosti_ok", "riscontro")} for t in esito["passi"]]})
        self.e.mkdir(parents=True, exist_ok=True)
        (self.e / "episodi.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in self.episodi), "utf-8", newline="\n")
        if esito["risolto"] and not self.abilita(compito.impronta):
            scrivi(self.abilita_dir / f"{compito.impronta}.json",
                   {"id": compito.id, "versione": 1, "testo": compito.testo, "codice": esito["codice"],
                    "sha256": hashlib.sha256(esito["codice"].encode()).hexdigest()})

    def abilita(self, impronta: str) -> str | None:
        """Codice di un'abilita' verificata, solo se il file non e' stato alterato."""
        f = self.abilita_dir / f"{impronta}.json"
        if not f.exists():
            return None
        d = json.loads(f.read_text("utf-8"))
        return d["codice"] if hashlib.sha256(d["codice"].encode()).hexdigest() == d["sha256"] else None

    def simili(self, testo: str, n: int, minimo: float = 0.3) -> list[dict]:
        c = [(somiglianza(testo, x["testo"]), x) for x in self.episodi if x["risolto"] and x["testo"] != testo]
        return [x for s, x in sorted(c, key=lambda q: -q[0])[:n] if s >= minimo]

    # --- versioni del fenotipo
    def promuovi(self, fenotipo: dict, motivo: str, misure: dict) -> None:
        g = self.stato["generazione"]
        scrivi(self.e / "versioni" / f"g{g:03d}.json", self.stato)
        self.stato = {"generazione": g + 1, "fenotipo": copy.deepcopy(fenotipo), "motivo": motivo, "misure": misure}
        scrivi(self.e / "fenotipo.json", self.stato)

    def ripristina(self, generazione: int) -> None:
        vecchio = json.loads((self.e / "versioni" / f"g{generazione:03d}.json").read_text("utf-8"))
        self.promuovi(vecchio["fenotipo"], f"ripristino della generazione {generazione}", vecchio.get("misure", {}))
