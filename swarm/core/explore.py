"""F2-09: esplorazione per valore dell'informazione (VOI), in differita.

I turni reali non cambiano mai. Dopo un compito di codice il server salva un "registro di prova": copia del
workspace prima e dopo, testo del compito, turni e profili degli agenti, verdetto del controllo dei test.
bench/explore.py, avviato a mano quando lo swarm e' fermo, decide con questo modulo quali coppie area-modello
vale la pena provare e rigioca un turno registrato con il modello alternativo in una copia isolata
(workspace/.replay), senza comandi per il modello: i test li esegue solo il controllo automatico.

Stima della qualita': regressione ridge (bayesiana) sugli esiti 0/1, con variabili intercetta + modello + area
+ coppia modello-area. Un modello mai provato in un'area prende forza da come va nelle altre aree e da quanto e'
difficile l'area; con gli esiti propri la stima della coppia converge a quelli (prima di I-37 la variabile di
coppia mancava: un modello buono in un'area e scarso in un'altra non era rappresentabile).

Valore di una prova (regola d'arresto, I-37). Per la coppia candidata (m, a) il termine di paragone e' il migliore
degli ALTRI modelli dell'area (quello in uso compreso), con scarto delle stime D = mu(m,a) - mu(altro,a).
Un lotto di k prove sposta lo scarto stimato di una quantita' casuale con deviazione
    s_k = sqrt(NOISE * k / (1 + k*v)) * |d'A^-1 x|      (x = variabili della coppia, d = x - x_altro, v = x'A^-1 x)
e la scelta migliora in media di  s_k * f(-|D|/s_k),  f(z) = z*Phi(z) + phi(z)  (gradiente della conoscenza).
VOI per prova = orizzonte (compiti futuri nell'area) x miglioramento del lotto / k, sul lotto migliore k = 1..orizzonte.
Costo di una prova in unita' di qualita': prezzo x (secondi stimati della prova / secondi di riferimento dell'area),
con il riferimento di F2-10.
Si prova se n < min_prove (criterio di F2-09: almeno 3 esiti per coppia) oppure VOI per prova > costo.

Prima di I-37 il VOI era orizzonte x miglioramento atteso con informazione perfetta (k infinito), confrontato con
il costo di una sola prova, e il termine di paragone comprendeva il candidato stesso: la regola non si fermava mai.
Si conta solo l'effetto sulla scelta nell'area della prova e solo contro il migliore degli altri: con piu' di due
modelli il valore e' sottostimato (prudente verso il fermarsi).

Coppie escluse per decisione (I-39): la configurazione puo' elencare in explore.exclude le coppie area-modello che
il Moderatore ha gia' deciso di non usare, con il motivo. Stima e VOI restano calcolati e mostrati, ma la coppia
non si prova mai: nessun esito cambierebbe la decisione.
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
    """Regressione ridge su esiti 0/1 con variabili intercetta + modello + area + coppia modello-area (one-hot)."""

    def __init__(self, rows: list[tuple[str, str, float]], models: list[str], areas: list[str], lam: float = LAMBDA,
                 prior_mean: float = 0.7):
        self.models, self.areas = list(models), list(areas)
        self.prior = prior_mean
        self.n = 1 + len(self.models) + len(self.areas) + len(self.models) * len(self.areas)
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
        return v + [1.0 if (model, area) == (m, a) else 0.0 for m in self.models for a in self.areas]

    def quad(self, u: list[float], x: list[float]) -> float:
        """u' A^-1 x, con A = X'X + lambda I."""
        return sum(u[i] * sum(self.inv[i][j] * x[j] for j in range(self.n)) for i in range(self.n))

    def predict(self, model: str, area: str) -> tuple[float, float]:
        x = self.x(model, area)
        mu = self.prior + sum(wi * xi for wi, xi in zip(self.w, x))
        return min(max(mu, 0.0), 1.0), math.sqrt(max(NOISE * self.quad(x, x), 1e-12))


def expected_improvement(mu: float, sd: float, best: float) -> float:
    z = (mu - best) / sd
    pdf = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    cdf = 0.5 * (1 + math.erf(z / math.sqrt(2)))
    return max(sd * pdf + (mu - best) * cdf, 0.0)


def trial_value(fit: Ridge, model: str, area: str, other: str | None, horizon: int) -> tuple[float, int]:
    """Valore per prova del lotto migliore di prove sulla coppia (model, area), e ampiezza del lotto.
    other = il migliore degli altri modelli dell'area; None = nessun termine di paragone (si usa la qualita' iniziale)."""
    x = fit.x(model, area)
    v = fit.quad(x, x)
    if other is None:
        gap, c = fit.predict(model, area)[0] - fit.prior, v
    else:
        gap = fit.predict(model, area)[0] - fit.predict(other, area)[0]
        c = fit.quad([p - q for p, q in zip(x, fit.x(other, area))], x)
    best, batch = 0.0, 1
    for k in range(1, max(int(horizon), 1) + 1):
        s = math.sqrt(NOISE * k / (1 + k * v)) * abs(c)     # quanto k prove possono spostare lo scarto stimato
        val = horizon * expected_improvement(-abs(gap), s, 0.0) / k if s > 1e-9 else 0.0
        if val > best:
            best, batch = val, k
    return best, batch


def decide(rows: list[tuple[str, str, float]], models: list[str], areas: list[str],
           ref_seconds: dict[str, float], trial_seconds: dict[str, float], cfg: dict | None = None,
           current: dict[str, str] | None = None) -> list[dict]:
    """Una voce per coppia (modello, area): n, mu, sd, VOI per prova, lotto, costo di una prova, esplora.
    current = modello usato davvero per area: riceve gia' esiti reali a ogni compito e non si prova mai in differita
    (senza current si usa la coppia migliore gia' provata)."""
    c = dict(DEFAULTS, **(cfg or {}))
    excluded = {(e["model"], e["area"]): e.get("reason") or "decisione del Moderatore" for e in c.get("exclude") or []}
    fit = Ridge(rows, models, areas)
    count: dict[tuple[str, str], int] = {}
    for m, a, _ in rows:
        count[(m, a)] = count.get((m, a), 0) + 1
    out = []
    for a in areas:
        tried = [m for m in models if count.get((m, a), 0) > 0]
        best_m = (current or {}).get(a) or (max(tried, key=lambda m: fit.predict(m, a)[0]) if tried else None)
        rivals = [m for m in models if m in tried or m == best_m]
        for m in models:
            n = count.get((m, a), 0)
            mu, sd = fit.predict(m, a)
            incumbent = m == best_m     # la scelta attuale riceve gia' esiti reali a ogni compito: non si prova
            other = max((o for o in rivals if o != m), key=lambda o: fit.predict(o, a)[0], default=None)  # il migliore degli altri
            best = fit.predict(other, a)[0] if other else fit.prior
            voi, batch = (0.0, 0) if incumbent else trial_value(fit, m, a, other, c["horizon"])
            cost = c["price"] * trial_seconds.get(a, ref_seconds.get(a, 60.0)) / max(ref_seconds.get(a, 60.0), 1e-6)
            out.append({"model": m, "area": a, "n": n, "mu": round(mu, 3), "sd": round(sd, 3), "best": round(best, 3),
                        "voi": round(voi, 3), "batch": batch, "cost": round(cost, 3), "incumbent": incumbent,
                        "excluded": excluded.get((m, a)),      # motivo, se la coppia e' esclusa per decisione
                        "explore": not incumbent and (m, a) not in excluded and (n < c["min_trials"] or voi > cost)})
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


def rows_from_campaigns(results_dir: Path, registry: Path) -> list[tuple[str, str, float]]:
    """Esiti delle campagne registrate (F2-12, I-38): sono prove in differita dello stesso tipo di quelle di F2-09,
    quindi la regola non deve chiedere di rifarle. Contano entrambe le varianti, anche quella del modello in uso:
    cosi' il candidato e' confrontato con esiti della stessa origine (nelle prove il Coder non puo' eseguire i test
    e correggersi, quindi riesce meno che nei compiti reali). Valgono solo le righe dei blocchi completi
    (campagna_<nome>.jsonl) la cui impronta del protocollo e' nel registro."""
    registered: dict[str, set[str]] = {}
    if Path(registry).exists():
        for line in Path(registry).read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                registered.setdefault(e["nome"], set()).add(e["sha256"])
    rows = []
    for name in sorted(registered):
        f = Path(results_dir) / f"campagna_{name}.jsonl"
        for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
            if line.strip():
                r = json.loads(line)
                if r.get("protocollo_sha256") in registered[name] and r.get("esito") is not None \
                        and r.get("modello") and r.get("area"):
                    rows.append((r["modello"], r["area"], 1.0 if r["esito"] else 0.0))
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
