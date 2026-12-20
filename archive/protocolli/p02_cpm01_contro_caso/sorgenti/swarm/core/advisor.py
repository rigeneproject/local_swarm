"""F2-07: CPM01 v0.1 in sola osservazione nell'Omeostasi.

swarm/vendor/cpm01/cpm.py e' il modulo originale, copiato senza modifiche: l'hash SHA-256 e' controllato a ogni
avvio e, se non coincide, il consulente resta spento. Su questo PC c'e' un solo modello in memoria, quindi:
- nodo CPM01 = un modello candidato (id = nome del modello), ruolo = nome dell'area;
- wait_s = costo di uno scambio se il modello non e' gia' caricato, 0 se lo e';
- free_mib = RAM + VRAM libere piu' la dimensione del modello caricato (che verrebbe scaricato), meno la
  dimensione del candidato se va caricato; extra_mib = 1, cosi' un candidato che non ci sta viene escluso;
- profili iniziali uguali per tutti (config "cpm01".prior): niente preferenze di partenza.
A ogni turno di un'area LLM il consulente registra il proprio parere accanto al modello realmente usato, senza
cambiare nulla. A fine compito impara (cpm.learn) per ogni coppia modello/area usata nel compito, con il verdetto
del controllo dei test (F2-02); i compiti senza verdetto non insegnano niente. La memoria sta in memory/cpm01.json.

F2-10, taratura senza toccare cpm.py. Il punteggio di CPM01 e' q / (1 + eta/30 + joule/3000): scale pensate per
lavori brevi. Qui un turno di coding dura ~140 s e un'area di pianificazione ~20 s, quindi i costi schiacciano la
qualita' e un modello mai provato (costi del profilo iniziale) batte quello gia' verificato. Il consulente passa a
CPM01 secondi e joule in unita' dell'area: 30 = secondi di riferimento dell'area, 3000 = joule di riferimento.
Il riferimento e' la media pesata (per numero di esiti) di quanto appreso nell'area, oppure config cpm01.scale.
Il profilo iniziale di un modello mai provato costa quanto il riferimento: vince la qualita' a parita' di costo,
e un costo doppio pesa come la differenza fra qualita' 1 e 0,6. La memoria resta in unita' reali: la media mobile
di cpm.learn e' lineare, quindi scalare prima o dopo da' lo stesso risultato.
Energia: da F2-10 si impara l'energia netta (F2-05); i joule lordi gia' in memoria si tolgono una volta, con copia
di sicurezza in memory/cpm01.lordi.json.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

VENDOR = Path(__file__).resolve().parent.parent / "vendor" / "cpm01" / "cpm.py"
SHA256 = "f4b531cb4856ea28e54816b6a334fe87389547f8e509fd019c0417a5ac856238"
PRIOR = {"seconds": 60.0, "quality": 0.7, "joules": 6000.0}
CPM_S, CPM_J = 30.0, 3000.0   # scale fisse dentro cpm.py (punteggio adaptive)


class AdvisorError(RuntimeError):
    pass


def load_cpm(path: Path = VENDOR, sha: str = SHA256):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != sha:
        raise AdvisorError(f"cpm.py modificato (SHA-256 {digest[:12]}…): consulente spento")
    spec = importlib.util.spec_from_file_location("cpm01_vendor", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Advisor:
    def __init__(self, memory_path: Path, candidates: list[str], sizes_mib: dict[str, float],
                 swap_s: float = 20.0, prior: dict | None = None, mode: str = "adaptive", cpm=None,
                 scale: str | dict = "area"):
        self.cpm = cpm or load_cpm()
        self.path = Path(memory_path)
        self.candidates = list(dict.fromkeys(candidates))
        self.sizes = sizes_mib
        self.swap_s = swap_s
        self.prior = dict(PRIOR, **(prior or {}))
        self.mode = mode
        # "area" = riferimento appreso per area (F2-10); "fisso" = scale di cpm.py come in F2-07;
        # dict {area: {"seconds": s, "joules": j}} = riferimenti dati a mano (le aree mancanti usano "area")
        self.scale = scale
        self.memory = self._load()
        self.task: dict[tuple[str, str], dict] = {}  # (modello, area) -> secondi, token, joule del compito

    def _load(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"sha256": SHA256, "joules": "netti", "memory": {}}
        if data.get("sha256") != SHA256:
            return {"sha256": SHA256, "joules": "netti", "memory": {}}
        if data.get("joules") != "netti":
            # F2-10: i joule appresi finora erano lordi; si tolgono (qualita', secondi e conteggi restano)
            backup = self.path.with_name(self.path.stem + ".lordi.json")
            if not backup.exists():
                backup.write_text(json.dumps(data, indent=1), encoding="utf-8")
            for row in data["memory"].values():
                row.pop("joules", None)
            data["joules"] = "netti"
            self.path.write_text(json.dumps(data, indent=1), encoding="utf-8")
        return data

    # --- F2-10: unita' dell'area
    def reference(self, area: str) -> dict:
        """Secondi e joule di riferimento dell'area: config, poi media pesata della memoria, poi profilo iniziale."""
        if isinstance(self.scale, dict) and area in self.scale:
            return dict(self.scale[area])
        ref = {}
        for field in ("seconds", "joules"):
            rows = [(r[field], r.get("count", 1)) for k, r in self.memory["memory"].items()
                    if json.loads(k)[2] == area and field in r]
            n = sum(c for _, c in rows)
            ref[field] = sum(v * c for v, c in rows) / n if n else self.prior[field]
        return ref

    def factors(self, area: str) -> tuple[float, float]:
        """Moltiplicatori da unita' reali a unita' CPM01 (1, 1 con scala fissa)."""
        if self.scale == "fisso":
            return 1.0, 1.0
        ref = self.reference(area)
        return CPM_S / max(ref["seconds"], 1e-6), CPM_J / max(ref["joules"], 1e-6)

    def _scaled_memory(self, area: str) -> dict:
        fs, fj = self.factors(area)
        out = {}
        for k, row in self.memory["memory"].items():
            if json.loads(k)[2] != area:
                continue
            r = dict(row)
            if "seconds" in r:
                r["seconds"] = r["seconds"] * fs
            if "joules" in r:
                r["joules"] = r["joules"] * fj
            out[k] = r
        return out

    def _prior(self, area: str) -> dict:
        if self.scale == "fisso":
            return dict(self.prior)
        # profilo iniziale = costo di riferimento dell'area (in unita' CPM01: 30 s e 3000 J)
        return {"quality": self.prior["quality"], "seconds": CPM_S, "joules": CPM_J}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.memory, indent=1), encoding="utf-8")

    def snapshot(self, area: str, loaded: str | None, stats: dict, now: float) -> dict:
        free = 1024 * (float(stats.get("ram_free_gb") or 0)
                       + max(0.0, float(stats.get("vram_total_gb") or 0) - float(stats.get("vram_used_gb") or 0)))
        free += self.sizes.get(loaded, 0) if loaded else 0
        fs, _ = self.factors(area)
        prior = self._prior(area)
        nodes = []
        for m in self.candidates:
            here = m == loaded
            # memoria che resterebbe dopo aver caricato il candidato: sotto 1 MiB CPM01 lo esclude ("memory")
            left = free if here else max(0.0, free - self.sizes.get(m, 0))
            nodes.append({"id": m, "model": m, "timestamp": now, "local": True, "veto": False,
                          "free_mib": left, "wait_s": 0 if here else self.swap_s * fs,
                          "profiles": {area: dict(prior)}})
        return {"job": {"role": area, "private": True, "max_eta_s": 600 * fs, "extra_mib": 1},
                "allowed": [[m, m, area] for m in self.candidates], "nodes": nodes,
                "memory": self._scaled_memory(area), "mode": self.mode}

    def consult(self, area: str, actual: str, loaded: str | None, stats: dict, now: float) -> dict:
        """Parere di CPM01 per un turno: non cambia niente, si registra accanto alla scelta reale."""
        snap = self.snapshot(area, loaded, stats, now)
        try:
            p = self.cpm.run(snap, now)
        except (ValueError, KeyError) as e:
            return {"status": "ERRORE", "error": str(e), "area": area, "actual": actual, "agree": None}
        fs, fj = self.factors(area)
        ranking = []
        for r in p["ranking"]:   # secondi e joule di nuovo in unita' reali per i registri
            r = dict(r, expected_s=r["expected_s"] / fs, estimated_j=r["estimated_j"] / fj)
            ranking.append({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
        return {"status": p["status"], "area": area, "actual": actual, "loaded": loaded,
                "candidate": p["candidate"], "agree": p["candidate"] == actual, "ranking": ranking,
                "excluded": p["excluded"], "scale": "fisso" if self.scale == "fisso" else "area"}

    def begin(self):
        self.task = {}

    def turn(self, area: str, model: str, seconds: float, tokens: int, joules: float | None):
        t = self.task.setdefault((model, area), {"seconds": 0.0, "tokens": 0, "joules": 0.0, "has_j": joules is not None})
        t["seconds"] += max(seconds, 1e-3)
        t["tokens"] += max(int(tokens or 0), 0)
        if joules is not None:
            t["joules"] += max(joules, 1e-3)
        else:
            t["has_j"] = False

    def finish(self, verified: bool | None) -> list[dict]:
        """Fine compito: con un verdetto vero/falso CPM01 impara per ogni modello/area usati, poi salva."""
        learned = []
        if verified is not None:
            for (model, area), t in self.task.items():
                stats = SimpleNamespace(total_seconds=t["seconds"], eval_count=t["tokens"])
                ev = self.cpm.observation(stats, verified, t["joules"] if t["has_j"] and t["joules"] > 0 else None)
                self.cpm.learn(self.memory["memory"], {"id": model, "model": model}, area, ev)
                learned.append({"model": model, "area": area, "verified": verified,
                                "seconds": round(t["seconds"], 1), "joules": round(t["joules"], 1) if t["has_j"] else None})
            if learned:
                self.save()
        self.task = {}
        return learned
