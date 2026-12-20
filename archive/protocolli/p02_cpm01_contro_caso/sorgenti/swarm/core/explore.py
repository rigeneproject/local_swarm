"""F2-09: esplorazione per valore dell'informazione (VOI), in differita.

I turni reali non cambiano mai. Dopo un compito di codice il server salva un "registro di prova": copia del
workspace prima e dopo, testo del compito, turni e profili degli agenti, verdetto del controllo dei test.
bench/explore.py, avviato a mano quando lo swarm e' fermo, decide con questo modulo quali coppie area-modello
vale la pena provare e rigioca un turno registrato con il modello alternativo in una copia isolata
(workspace/.replay), senza comandi per il modello: i test li esegue solo il controllo automatico.

Stima della qualita': regressione ridge (bayesiana) sugli esiti 0/1, con variabili intercetta + modello + area.
Un modello mai provato in un'area prende forza da come va nelle altre aree e da quanto e' difficile l'area.
Per ogni coppia candidata (m, a):  mu, sd = media e incertezza della qualita' stimata;  best = la coppia migliore
gia' provata nell'area;  EI = sd*phi(z) + (mu-best)*Phi(z), z = (mu-best)/sd  (miglioramento atteso);
VOI = orizzonte (compiti futuri nell'area) x EI.  Costo della prova in unita' di qualita':
prezzo x (secondi stimati della prova / secondi di riferimento dell'area), con il riferimento di F2-10.
Si prova se n < min_prove (criterio di F2-09: almeno 3 esiti per coppia) oppure VOI > costo.
"""
from __future__ import annotations

import json
import math
import shutil
import time
from pathlib import Path

LAMBDA = 1.0        # forza della ridge (prior sui coefficienti)
NOISE = 0.25        # varianza di un esito 0/1 nel caso peggiore (p = 0,5)
DEFAULTS = {"horizon": 30, "price": 0.05, "min_trials": 3, "max_runs": 6}
REPLAY_DIRNAME = ".replay"
KEEP_RECORDS = 12


# ---------------------------------------------------------------- algebra minima (niente numpy)
def _solve(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    """Risolve A X = B con eliminazione di Gauss e pivot parziale (A simmetrica definita positiva)."""
    n = len(a)
    m = [row[:] + brow[:] for row, brow in zip(a, b)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        piv = m[c][c]
        m[c] = [v / piv for v in m[c]]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [row[n:] for row in m]


class Ridge:
    """Regressione ridge su esiti 0/1 con variabili intercetta + modello + area (one-hot)."""

    def __init__(self, rows: list[tuple[str, str, float]], models: list[str], areas: list[str], lam: float = LAMBDA,
                 prior_mean: float = 0.7):
        self.models, self.areas = list(models), list(areas)
        self.prior = prior_mean
        self.n = 1 + len(self.models) + len(self.areas)
        xtx = [[lam if i == j else 0.0 for j in range(self.n)] for i in range(self.n)]
        xty = [[0.0] for _ in range(self.n)]
        for m, a, y in rows:
            x = self.x(m, a)
            for i in range(self.n):
                xty[i][0] += x[i] * (y - self.prior)     # si stima lo scarto dalla qualita' iniziale
                for j in range(self.n):
                    xtx[i][j] += x[i] * x[j]
        ident = [[1.0 if i == j else 0.0 for j in range(self.n)] for i in range(self.n)]
        self.inv = _solve(xtx, ident)
        self.w = [r[0] for r in _solve(xtx, xty)]

    def x(self, model: str, area: str) -> list[float]:
        v = [1.0] + [1.0 if model == m else 0.0 for m in self.models] + [1.0 if area == a else 0.0 for a in self.areas]
        return v

    def predict(self, model: str, area: str) -> tuple[float, float]:
        x = self.x(model, area)
        mu = self.prior + sum(wi * xi for wi, xi in zip(self.w, x))
        var = NOISE * sum(x[i] * sum(self.inv[i][j] * x[j] for j in range(self.n)) for i in range(self.n))
        return min(max(mu, 0.0), 1.0), math.sqrt(max(var, 1e-12))


def expected_improvement(mu: float, sd: float, best: float) -> float:
    z = (mu - best) / sd
    pdf = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    cdf = 0.5 * (1 + math.erf(z / math.sqrt(2)))
    return max(sd * pdf + (mu - best) * cdf, 0.0)


def decide(rows: list[tuple[str, str, float]], models: list[str], areas: list[str],
           ref_seconds: dict[str, float], trial_seconds: dict[str, float], cfg: dict | None = None,
           current: dict[str, str] | None = None) -> list[dict]:
    """Una voce per coppia (modello, area): n, mu, sd, VOI, costo, esplora.
    current = modello usato davvero per area: riceve gia' esiti reali a ogni compito e non si prova mai in differita
    (senza current si usa la coppia migliore gia' provata)."""
    c = dict(DEFAULTS, **(cfg or {}))
    fit = Ridge(rows, models, areas)
    count: dict[tuple[str, str], int] = {}
    for m, a, _ in rows:
        count[(m, a)] = count.get((m, a), 0) + 1
    out = []
    for a in areas:
        tried = [m for m in models if count.get((m, a), 0) > 0]
        best_m = (current or {}).get(a) or (max(tried, key=lambda m: fit.predict(m, a)[0]) if tried else None)
        best = max((fit.predict(m, a)[0] for m in tried), default=fit.prior)
        for m in models:
            n = count.get((m, a), 0)
            mu, sd = fit.predict(m, a)
            incumbent = m == best_m     # la scelta attuale riceve gia' esiti reali a ogni compito: non si prova
            voi = 0.0 if incumbent else c["horizon"] * expected_improvement(mu, sd, best)
            cost = c["price"] * trial_seconds.get(a, ref_seconds.get(a, 60.0)) / max(ref_seconds.get(a, 60.0), 1e-6)
            out.append({"model": m, "area": a, "n": n, "mu": round(mu, 3), "sd": round(sd, 3), "best": round(best, 3),
                        "voi": round(voi, 3), "cost": round(cost, 3), "incumbent": incumbent,
                        "explore": not incumbent and (n < c["min_trials"] or voi > cost)})
    return out


# ---------------------------------------------------------------- dati
def rows_from_events(events: list[dict]) -> list[tuple[str, str, float]]:
    """Esiti reali: eventi cpm_learn (una riga per modello/area imparati in un compito con verdetto)."""
    rows = []
    for e in events:
        if e.get("ev") == "cpm_learn" and e.get("verified") is not None:
            for l in e.get("learned") or []:
                rows.append((l["model"], l["area"], 1.0 if l["verified"] else 0.0))
    return rows


def rows_from_trials(path: Path) -> list[tuple[str, str, float]]:
    rows = []
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                t = json.loads(line)
                if t.get("outcome") is not None:
                    rows.append((t["model"], t["area"], 1.0 if t["outcome"] else 0.0))
    return rows


def ignore_dirs(skip: set[str]):
    def _ign(_dir, names):
        return [n for n in names if n in skip or n.startswith(".")]
    return _ign


def copy_workspace(src: Path, dst: Path, skip: set[str]):
    shutil.copytree(src, dst, ignore=ignore_dirs(skip), dirs_exist_ok=False)


def prune_records(root: Path, archive: Path, keep: int = KEEP_RECORDS):
    """Tiene gli ultimi `keep` registri; i piu' vecchi vanno in archive (niente cancellazioni)."""
    recs = sorted((p for p in Path(root).iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime) \
        if Path(root).exists() else []
    for p in recs[:-keep] if len(recs) > keep else []:
        archive.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(archive / f"{p.name}_{time.strftime('%Y%m%d_%H%M%S')}"))
