"""F2-12: test esatti per confronti appaiati fra due varianti (A, B) sugli stessi compiti.

Unita' di analisi = compito: ogni coppia e' lo stesso compito eseguito con A e con B (nello stesso blocco).
- esito si'/no  -> test di McNemar esatto: conta solo le coppie discordanti (A si' B no, A no B si');
                   sotto l'ipotesi nulla sono binomiali con p = 1/2. Bilaterale.
- misura continua (joule netti, secondi) -> test esatto di permutazione dei segni sulle differenze B - A:
                   sotto l'ipotesi nulla ogni differenza ha lo stesso segno con probabilita' 1/2.
                   Esatto fino a MAX_EXACT differenze non nulle; oltre, Monte Carlo con seme fisso (segnalato).
Nessuna dipendenza esterna.
"""
from __future__ import annotations

import itertools
import math
import random
import statistics

MAX_EXACT = 16


def mcnemar_exact(b: int, c: int) -> float:
    """b = coppie con solo A riuscito, c = coppie con solo B riuscito. p bilaterale."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def min_discordant(alpha: float) -> int:
    """Coppie discordanti tutte nello stesso verso necessarie per arrivare sotto alpha (potenza minima)."""
    n = 1
    while mcnemar_exact(n, 0) > alpha:
        n += 1
    return n


def sign_flip(diffs: list[float], rounds: int = 20000, seed: int = 0) -> tuple[float, bool]:
    """p bilaterale per la media delle differenze. Ritorna (p, esatto)."""
    d = [x for x in diffs if x != 0]
    if not d:
        return 1.0, True
    obs = abs(sum(d)) - 1e-9
    if len(d) <= MAX_EXACT:
        hits = sum(1 for signs in itertools.product((1, -1), repeat=len(d))
                   if abs(sum(s * x for s, x in zip(signs, d))) >= obs)
        return hits / 2 ** len(d), True
    rnd = random.Random(seed)
    hits = sum(1 for _ in range(rounds) if abs(sum(x if rnd.random() < 0.5 else -x for x in d)) >= obs)
    return (hits + 1) / (rounds + 1), False


def holm(pvalues: list[float]) -> list[float]:
    """F2-14: p corretti con Holm per piu' confronti, nello stesso ordine dell'ingresso."""
    m = len(pvalues)
    adj, prev = [0.0] * m, 0.0
    for rank, i in enumerate(sorted(range(m), key=lambda k: pvalues[k])):
        prev = max(prev, min(1.0, (m - rank) * pvalues[i]))
        adj[i] = prev
    return adj


def random_policy_test(outcomes: list[dict[str, bool]], choices: list[str]) -> dict:
    """F2-14: una politica di scelta contro la scelta a caso, a pari numero di prove.
    outcomes[u] = {candidato: esito} per l'unita' u (tabella completa: ogni candidato provato su ogni unita');
    choices[u] = candidato scelto dalla politica, fissato prima delle misure.
    Controllo: per ogni unita' un candidato estratto a caso, uniforme e indipendente. La distribuzione dei
    successi del caso e' esatta (convoluzione delle unita'). p_sopra = P(caso >= politica), p_sotto = P(caso <= politica).
    Con due soli candidati e una politica che sceglie sempre lo stesso, coincide con il test dei segni a una coda."""
    dist = [1.0]
    for o in outcomes:
        q = sum(1 for v in o.values() if v) / len(o)
        new = [0.0] * (len(dist) + 1)
        for s, pr in enumerate(dist):
            new[s] += pr * (1 - q)
            new[s + 1] += pr * q
        dist = new
    ok = sum(1 for o, c in zip(outcomes, choices) if o[c])
    return {"n": len(outcomes), "politica_ok": ok,
            "caso_atteso": round(sum(i * pr for i, pr in enumerate(dist)), 2),
            "p_sopra": round(min(1.0, sum(dist[ok:])), 4), "p_sotto": round(min(1.0, sum(dist[:ok + 1])), 4)}


def break_even(learning_cost: float | None, per_success_ref: float | None, per_success_new: float | None):
    """F2-14: successi dopo i quali il costo dell'apprendimento e' ripagato dal risparmio per successo.
    None se manca un dato o se la scelta appresa non costa meno per successo (non si ripaga mai)."""
    if learning_cost is None or per_success_ref is None or per_success_new is None:
        return None
    gain = per_success_ref - per_success_new
    return round(learning_cost / gain, 1) if gain > 0 else None


def paired_binary(pairs: list[tuple[bool, bool]]) -> dict:
    a = sum(1 for x, _ in pairs if x)
    b_ok = sum(1 for _, y in pairs if y)
    only_a = sum(1 for x, y in pairs if x and not y)
    only_b = sum(1 for x, y in pairs if y and not x)
    n = len(pairs)
    return {"n": n, "a_ok": a, "b_ok": b_ok, "solo_a": only_a, "solo_b": only_b,
            "diff": round((b_ok - a) / n, 3) if n else None, "p": round(mcnemar_exact(only_a, only_b), 4)}


def paired_continuous(pairs: list[tuple[float, float]], seed: int = 0) -> dict:
    pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
    if not pairs:
        return {"n": 0, "p": None}
    diffs = [y - x for x, y in pairs]
    p, exact = sign_flip(diffs, seed=seed)
    ma = statistics.median(x for x, _ in pairs)
    mb = statistics.median(y for _, y in pairs)
    return {"n": len(pairs), "mediana_a": round(ma, 1), "mediana_b": round(mb, 1),
            "media_diff": round(statistics.fmean(diffs), 1),
            "rapporto_mediane": round(mb / ma, 3) if ma else None, "p": round(p, 4), "esatto": exact}
