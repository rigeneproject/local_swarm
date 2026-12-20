"""Riscrittura indipendente in Python del motore della Fase D: ricerca a round con regolazione dei costi.

Scritta dalla specifica SPEC_REGOLAZIONE_D.md, non tradotta dal codice JavaScript. Riusa dalla verifica della Fase C
il generatore di problemi, la valutazione degli alberi e la banca con chiavi esatte.

Uso:  python3 esml_d_check.py CONFIG SEME_F OUT.json      CONFIG = A oppure T1..T6; SEME_F = 0 per il braccio E
Lavora solo sull'insieme di sviluppo.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fase_c_esml", "verifica_python"))
import esml_check as C  # noqa: E402

BUDGET, SEME_SVILUPPO, N_SIMBOLI = 200000, 2026120601, 13
DIST_SVILUPPO = dict(nodi=(5, 11), prob_unario=0.3, terminali=[0.25] * 4, unari=[0.2] * 5, binari=[0.25] * 4)
CONFIG = {
    "T1": dict(round=[10000, 20000, 40000], alpha=0.5, soglia=4, k=50),
    "T2": dict(round=[10000, 20000, 40000], alpha=0.5, soglia=5, k=50),
    "T3": dict(round=[10000, 20000, 40000], alpha=0.0, soglia=4, k=50),
    "T4": dict(round=[10000, 20000, 40000], alpha=0.5, soglia=4, k=100),
    "T5": dict(round=[20000, 40000], alpha=0.5, soglia=4, k=50),
    "T6": dict(round=[5000, 10000, 20000], alpha=0.5, soglia=4, k=50),
}
BETA, GAMMA, REFRATTARIO, TOLLERANZA = 1.0, 0.5, 1, 1e-6


def arrotonda(x):
    return math.floor(x + 0.5)


# ---------------------------------------------------------------- forme ed evidenza
def firma(v):
    n = len(v)
    m = 0.0
    for x in v:
        m += x
    m /= n
    q = 0.0
    for x in v:
        q += (x - m) * (x - m)
    sd = math.sqrt(q / n)
    if not sd > 1e-12:
        return None
    segno, z = 0, []
    for x in v:
        zi = (x - m) / sd
        if segno == 0 and abs(zi) > 1e-3:
            segno = 1 if zi > 0 else -1
        z.append(zi)
    return tuple(arrotonda(segno * zi / TOLLERANZA) for zi in z)


def correlazione(v, y):
    n = len(v)
    mv = my = 0.0
    for i in range(n):
        mv += v[i]
        my += y[i]
    mv /= n
    my /= n
    a = b = c = 0.0
    for i in range(n):
        dv, dy = v[i] - mv, y[i] - my
        a += dv * dy
        b += dv * dv
        c += dy * dy
    return abs(a / math.sqrt(b * c)) if (b > 0 and c > 0) else 0.0


class Raccoglitore:
    """Raggruppa le formule tenute in un round per forma e calcola l'evidenza per simbolo."""

    def __init__(self, yp):
        self.yp, self.forme = yp, {}

    def aggiungi(self, v, maschera):
        f = firma(v)
        if f is None:
            return
        c = self.forme.get(f)
        if c is None:
            c = [0, [0] * N_SIMBOLI, correlazione(v, self.yp), len(self.forme)]
            self.forme[f] = c
        c[0] += 1
        for i in range(N_SIMBOLI):
            if (maschera >> i) & 1:
                c[1][i] += 1

    def evidenza(self, k):
        tutte = list(self.forme.values())
        n = len(tutte)
        media, var = [0.0] * N_SIMBOLI, [0.0] * N_SIMBOLI
        for c in tutte:
            for i in range(N_SIMBOLI):
                f = c[1][i] / c[0]
                media[i] += f
                var[i] += f * f
        for i in range(N_SIMBOLI):
            media[i] = media[i] / n if n else 0.0
            var[i] = max(0.0, var[i] / n - media[i] * media[i]) if n else 0.0
        migliori = sorted(tutte, key=lambda c: (-c[2], c[3]))[:k]
        ke, e = len(migliori), [0.0] * N_SIMBOLI
        if ke:
            for i in range(N_SIMBOLI):
                if not var[i] > 1e-12:
                    continue
                t = 0.0
                for c in migliori:
                    t += c[1][i] / c[0]
                e[i] = (t / ke - media[i]) / math.sqrt(var[i] / ke)
        return e, n


# ---------------------------------------------------------------- dinamica
class Regolatore:
    def __init__(self, costi, alpha, soglia):
        self.c, self.alpha, self.base, self.delta = list(costi), alpha, soglia, soglia
        self.u, self.th, self.r = [0.0] * N_SIMBOLI, [float(soglia)] * N_SIMBOLI, [0] * N_SIMBOLI

    def passo(self, e):
        imp = [0] * N_SIMBOLI
        for i in range(N_SIMBOLI):
            self.u[i] = self.alpha * self.u[i] + BETA * e[i]
        for i in range(N_SIMBOLI):
            if self.r[i] > 0:
                self.r[i] -= 1
                continue
            if self.u[i] >= self.th[i]:
                imp[i] = 1
            elif self.u[i] <= -self.th[i]:
                imp[i] = -1
            if imp[i]:
                self.c[i] = min(C.COSTO_MAX, max(C.COSTO_MIN, self.c[i] - imp[i]))
                self.u[i] = 0.0
                self.r[i] = REFRATTARIO
        for i in range(N_SIMBOLI):
            self.th[i] = self.base + GAMMA * (self.th[i] - self.base) + self.delta * abs(imp[i])
        return sum(1 for x in imp if x)


def permutazione_F(seme_f, codice_insieme, id_problema):
    r = C.generatore((seme_f * 100003 + codice_insieme * 7919 + id_problema * 104729) & C.M32)
    while True:
        p = list(range(N_SIMBOLI))
        for i in range(N_SIMBOLI - 1, 0, -1):
            j = int(math.floor(r() * (i + 1)))
            p[i], p[j] = p[j], p[i]
        if all(p[i] != i for i in range(N_SIMBOLI)):
            return p


# ---------------------------------------------------------------- banca con maschere e raccoglitore
class BancaD(C.Banca):
    def __init__(self, problema, budget, raccoglitore):
        super().__init__(problema, budget)
        self.traccia_max, self.maschere, self.racc = 0, [], raccoglitore

    def offri(self, M, ops, sin, des):
        prima = len(self.op)
        fermo = super().offri(M, ops, sin, des)
        for i in range(prima, len(self.op)):                      # formule tenute da questa chiamata, in ordine
            o, l, r = self.op[i], self.sx[i], self.dx[i]
            m = (1 << o) | (self.maschere[l] if l >= 0 else 0) | (self.maschere[r] if r >= 0 else 0)
            self.maschere.append(m)
            if self.racc is not None:
                self.racc.aggiungi(self.valori[i].tolist(), m)
        return fermo


def un_round(problema, costi, budget, racc):
    """Formule per costo totale crescente, nell'ordine del protocollo della Fase C, fino al budget del round."""
    b = BancaD(problema, budget, racc)
    inizio, fermo = [0] * (C.LIVELLO_MAX + 2), False
    for c in range(1, C.LIVELLO_MAX + 1):
        inizio[c] = len(b.op)
        for u in range(4):
            if not fermo and costi[u] == c:
                fermo = b.offri(C.terminale(b, u), [u], [-1], [-1])
        for u in range(4, 9):
            liv = c - costi[u]
            if fermo or liv < 1:
                continue
            a0, a1 = inizio[liv], inizio[liv + 1]
            if a1 > a0:
                fermo = b.offri(C.UNARIE[u](b.valori[a0:a1]), np.full(a1 - a0, u), np.arange(a0, a1), np.full(a1 - a0, -1))
        for o in range(9, 13):
            resto, comm = c - costi[o], o in (9, 11)
            for la in range(1, resto):
                if fermo:
                    break
                lb = resto - la
                if comm and la > lb:
                    continue
                a0, a1, b0, b1 = inizio[la], inizio[la + 1], inizio[lb], inizio[lb + 1]
                for i in range(a0, a1):
                    j0 = i if (comm and la == lb) else b0
                    if j0 >= b1:
                        continue
                    lim = min(b1, j0 + (b.budget - b.valutate))
                    fermo = b.offri(C.BINARIE[o](b.valori[i], b.valori[j0:lim]), np.full(lim - j0, o), np.full(lim - j0, i), np.arange(j0, lim))
                    if fermo:
                        break
            if fermo:
                break
        inizio[c + 1] = len(b.op)
        if fermo:
            break
    return b


def ricerca_D(problema, costi, cfg, perm):
    totale, rounds = 0, (cfg["round"] if cfg else [])
    reg = Regolatore(costi, cfg["alpha"] if cfg else 0.0, cfg["soglia"] if cfg else 4)
    yp = problema["Y"][:C.N_SONDA].tolist()
    impulsi, per, trovata = 0, [], None
    for r in range(len(rounds) + 1):
        ultimo = r == len(rounds)
        budget = BUDGET - totale if ultimo else min(rounds[r], BUDGET - totale)
        racc = None if ultimo else Raccoglitore(yp)
        costi_round = "".join(map(str, reg.c))
        b = un_round(problema, reg.c, budget, racc)
        totale += b.valutate
        rec = dict(round=r + 1, costi=costi_round, valutate=b.valutate, tenute=len(b.op))
        per.append(rec)
        if b.trovata is not None:
            trovata = b.trovata
            break
        if not ultimo:
            e, n_forme = racc.evidenza(cfg["k"])
            if perm is not None:
                e2 = [0.0] * N_SIMBOLI
                for i in range(N_SIMBOLI):
                    e2[perm[i]] = e[i]
                e = e2
            ns = reg.passo(e)
            impulsi += ns
            rec.update(forme=n_forme, impulsi=ns)
    return trovata, totale, "".join(map(str, reg.c)), impulsi, per


def problemi_sviluppo():
    viste = set()
    C.genera_problemi(C.SEMI["addestramento"], C.PER_INSIEME, C.DIST_IID, viste)
    C.genera_problemi(C.SEMI["prova_iid"], C.PER_INSIEME, C.DIST_IID, viste)
    C.genera_problemi(C.SEMI["prova_alterata"], C.PER_INSIEME, C.DIST_ALT, viste)
    return C.genera_problemi(SEME_SVILUPPO, 60, DIST_SVILUPPO, viste)


def main():
    nome, seme_f, dest = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    cfg = None if nome == "A" else CONFIG[nome]
    out = []
    for p in problemi_sviluppo():
        perm = permutazione_F(seme_f, 3, p["id"]) if seme_f else None
        t, tot, costi, imp, per = ricerca_D(p, [2] * 13, cfg, perm)
        fun = C.equivalente(t, p["albero"], 424242, 0.0, 1.0, 2000) if t is not None else False
        out.append(dict(id=p["id"], generatrice=p["formula"], funzionale_in_dominio=fun, valutate=tot, formula=C.scrivi(t) if t is not None else None,
                        costi_finali=costi, impulsi=imp, round=[dict(round=x["round"], costi=x["costi"], valutate=x["valutate"], tenute=x["tenute"], forme=x.get("forme"), impulsi=x.get("impulsi")) for x in per]))
    json.dump(out, open(dest, "w"), ensure_ascii=False)
    print(nome, seme_f, "recuperi", sum(1 for o in out if o["funzionale_in_dominio"]), "valutate", sum(o["valutate"] for o in out), flush=True)


if __name__ == "__main__":
    main()
