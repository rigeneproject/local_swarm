"""Emula in Python la funzione di hash usata da searchW (JavaScript) e conta i falsi doppioni:
formule con valori arrotondati diversi sui 24 punti sonda ma con lo stesso hash a 64 bit.
Uso: python3 hash_js.py INSIEME GENOMA BUDGET [ID...]"""
import sys, json
import numpy as np
import esml_check as E

def hash_js(V):
    """V: matrice (n, 24) dei valori. Restituisce due vettori uint32 (h1, h2) come nel motore JavaScript."""
    Z = np.floor(V * 1e7 + 0.5) + 0.0
    W = np.ascontiguousarray(Z).view(np.uint32).reshape(len(V), 24, 2)     # parole bassa e alta di ogni double
    h1 = np.full(len(V), 0x811c9dc5, dtype=np.uint64); h2 = np.full(len(V), 0x1b873593, dtype=np.uint64); M = np.uint64(0xFFFFFFFF)
    for t in range(24):
        zl = W[:, t, 0].astype(np.uint64); zh = W[:, t, 1].astype(np.uint64)
        h1 = (((h1 ^ zl) * np.uint64(0x01000193)) & M) ^ zh
        h2 = ((((h2 ^ zh) * np.uint64(0x85ebca6b)) & M) + zl) & M
        h2 = h2 ^ (h2 >> np.uint64(13))
    return h1, h2

if __name__ == "__main__":
    insieme, genoma, budget = sys.argv[1], [int(c) for c in sys.argv[2]], int(sys.argv[3])
    I = E.tutti_gli_insiemi(); ids = [int(a) for a in sys.argv[4:]] or range(60); tot = dict(tenute=0, falsi=0, costanti=0, non_costanti=0)
    for pid in ids:
        p = dict(I[insieme][pid]); p["Y"] = np.full(200, np.nan)
        b = E.ricerca_guidata(p, genoma, budget); V = b.valori[:len(b.op)]
        h1, h2 = hash_js(V); key = (h1 << np.uint64(32)) | h2
        _, first, counts = np.unique(key, return_index=True, return_counts=True)
        falsi = int((counts - 1).sum()); dup_keys = set(key[np.isin(key, np.unique(key)[counts > 1])].tolist()) if falsi else set()
        cost = np.ptp(V, axis=1) < 1e-9; seen = {}; nc = c = 0
        for i in np.nonzero(np.isin(key, list(dup_keys)))[0] if falsi else []:
            k = int(key[i])
            if k in seen:
                if cost[i]: c += 1
                else: nc += 1
            seen[k] = i
        tot["tenute"] += len(V); tot["falsi"] += falsi; tot["costanti"] += c; tot["non_costanti"] += nc
    print(json.dumps(dict(insieme=insieme, genoma=sys.argv[2], budget=budget, problemi=len(list(ids)), **tot)))
