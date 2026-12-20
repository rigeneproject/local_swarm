"""Riscrittura indipendente in Python del motore della Fase C (PREREG-ESML-C1).

Scritta a partire dalle regole del protocollo, non tradotta dal codice JavaScript.
Struttura diversa: banca in blocchi numpy, doppioni riconosciuti con un dizionario di chiavi esatte
(i valori arrotondati sui 24 punti sonda), alberi come tuple, valutazione a blocchi.

Uso:
  python3 esml_check.py problemi OUT.json              # rigenera i tre insiemi di problemi
  python3 esml_check.py prova BRACCIO GENOMA OUT.json  # BRACCIO = etichetta; GENOMA = 13 cifre, oppure B
  python3 esml_check.py apprendi CORSA OUT.json        # evoluzione e ricerca casuale della corsa 1..5
  python3 esml_check.py traccia INSIEME ID GENOMA N OUT.json   # prime N candidate (operatore, sinistro, destro)
"""
import json
import math
import sys

import numpy as np

np.seterr(all="ignore")

# ---------------------------------------------------------------- parametri del protocollo
N_PUNTI, N_SONDA, EPS, VMAX = 200, 24, 1e-9, 1e6
COSTO_MIN, COSTO_MAX, COSTO_INIZIALE, LIVELLO_MAX = 1, 4, 2, 64
DIST_IID = dict(nodi=(5, 11), prob_unario=0.3, terminali=[0.35, 0.35, 0.2, 0.1],
                unari=[0.25, 0.1, 0.2, 0.05, 0.4], binari=[0.35, 0.2, 0.35, 0.1])
DIST_ALT = dict(nodi=(5, 11), prob_unario=0.3, terminali=[0.3, 0.3, 0.1, 0.3],
                unari=[0.1, 0.3, 0.2, 0.35, 0.05], binari=[0.15, 0.35, 0.15, 0.35])
SEMI = dict(addestramento=2026120501, prova_iid=2026120502, prova_alterata=2026120503,
            evoluzione=[1101, 1102, 1103, 1104, 1105], ricerca_casuale=[2201, 2202, 2203, 2204, 2205])
PER_INSIEME, BUDGET_PROVA, BUDGET_ADD, GENERAZIONI, FIGLI, P_MUT = 60, 200000, 20000, 30, 6, 2 / 13
# simboli: 0 x1, 1 x2, 2 "2", 3 pi | 4 radice, 5 valore assoluto, 6 seno, 7 coseno, 8 quadrato | 9 +, 10 -, 11 *, 12 /
M32 = 0xFFFFFFFF


def generatore(seme):
    """Generatore di numeri casuali del protocollo (mulberry32)."""
    stato = [seme & M32]

    def prossimo():
        stato[0] = (stato[0] + 0x6D2B79F5) & M32
        a = stato[0]
        t = ((a ^ (a >> 15)) * (1 | a)) & M32
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return prossimo


# ---------------------------------------------------------------- alberi: tuple (op,), (op, figlio), (op, sinistro, destro)
def valuta(t, x1, x2):
    o = t[0]
    if o == 0:
        return x1
    if o == 1:
        return x2
    if o == 2:
        return 2.0
    if o == 3:
        return math.pi
    a = valuta(t[1], x1, x2)
    if o < 9:
        if o == 4:
            return math.sqrt(a) if a >= 0 else float("nan")
        if o == 5:
            return abs(a)
        if o == 6:
            return math.sin(a) if math.isfinite(a) else float("nan")
        if o == 7:
            return math.cos(a) if math.isfinite(a) else float("nan")
        try:
            return a * a
        except OverflowError:
            return float("inf")
    b = valuta(t[2], x1, x2)
    try:
        if o == 9:
            return a + b
        if o == 10:
            return a - b
        if o == 11:
            return a * b
        if b == 0:
            if a != a or a == 0:
                return float("nan")
            neg = (a < 0) != (math.copysign(1.0, b) < 0)
            return float("-inf") if neg else float("inf")
        return a / b
    except OverflowError:
        return float("inf")


def nodi(t):
    return 1 + sum(nodi(c) for c in t[1:])


def scrivi(t):
    """Formula in notazione infissa, con le sole parentesi necessarie."""
    o = t[0]
    if o < 4:
        return ["x₁", "x₂", "2", "π"][o]
    if o == 4:
        return "√(" + scrivi(t[1]) + ")"
    if o == 5:
        return "|" + scrivi(t[1]) + "|"
    if o == 6:
        return "sin(" + scrivi(t[1]) + ")"
    if o == 7:
        return "cos(" + scrivi(t[1]) + ")"
    if o == 8:
        s = scrivi(t[1])
        return (s if t[1][0] < 4 else "(" + s + ")") + "²"

    def prec(q):
        return 3 if q < 9 else (1 if q < 11 else 2)
    p, a, b = prec(o), scrivi(t[1]), scrivi(t[2])
    if prec(t[1][0]) < p:
        a = "(" + a + ")"
    if prec(t[2][0]) < p or (prec(t[2][0]) == p and o in (10, 12)):
        b = "(" + b + ")"
    return a + [" + ", " − ", "·", " / "][o - 9] + b


NOMI = ["x1", "x2", "2", "pi", "sqrt", "abs", "sin", "cos", "sq", "add", "sub", "mul", "div"]


def canonica(t):
    o = t[0]
    if o < 4:
        return NOMI[o]
    if o < 9:
        return NOMI[o] + "(" + canonica(t[1]) + ")"
    a, b = canonica(t[1]), canonica(t[2])
    if o in (9, 11) and a > b:
        a, b = b, a
    return NOMI[o] + "(" + a + "," + b + ")"


def arrotonda(v):
    """Arrotondamento all'intero più vicino, con le metà verso l'alto, di v·10⁷."""
    return math.floor(v * 1e7 + 0.5)


# ---------------------------------------------------------------- generatore di problemi
def scegli(r, pesi):
    s = 0.0
    for w in pesi:
        s += w
    x = r() * s
    for i, w in enumerate(pesi):
        x -= w
        if x < 0:
            return i
    return len(pesi) - 1


def albero_casuale(r, n, D):
    if n == 1:
        return (scegli(r, D["terminali"]),)
    if n == 2 or r() < D["prob_unario"]:
        op = 4 + scegli(r, D["unari"])
        return (op, albero_casuale(r, n - 1, D))
    k = 1 + int(math.floor(r() * (n - 2)))
    op = 9 + scegli(r, D["binari"])
    sx = albero_casuale(r, k, D)
    dx = albero_casuale(r, n - 1 - k, D)
    return (op, sx, dx)


def impronta(t):
    r = generatore(987654321)
    out = []
    for _ in range(24):
        a = r()
        b = r()
        v = valuta(t, a, b)
        out.append(arrotonda(v) if (v == v and abs(v) <= 1e6) else "x")
    return tuple(out)


def genera_problemi(seme, quanti, D, gia_viste):
    r, out, tentativi = generatore(seme), [], 0
    while len(out) < quanti and tentativi < 200000:
        tentativi += 1
        n = D["nodi"][0] + int(math.floor(r() * (D["nodi"][1] - D["nodi"][0] + 1)))
        t = albero_casuale(r, n, D)
        dr = generatore((seme * 7919 + len(out) * 104729 + tentativi) & M32)
        X = [dr() for _ in range(2 * N_PUNTI)]
        Y, ok = [], True
        for i in range(N_PUNTI):
            v = valuta(t, X[2 * i], X[2 * i + 1])
            if not (-VMAX <= v <= VMAX):
                ok = False
                break
            Y.append(v)
        if not ok or max(Y) - min(Y) < 1e-6:
            continue
        fp = impronta(t)
        if "x" in fp or fp in gia_viste:
            continue
        gia_viste.add(fp)
        out.append(dict(id=len(out), albero=t, formula=scrivi(t), nodi=n,
                        X=np.array(X).reshape(N_PUNTI, 2), Y=np.array(Y)))
    return out


def tutti_gli_insiemi():
    viste = set()
    return dict(addestramento=genera_problemi(SEMI["addestramento"], PER_INSIEME, DIST_IID, viste),
                iid=genera_problemi(SEMI["prova_iid"], PER_INSIEME, DIST_IID, viste),
                alterata=genera_problemi(SEMI["prova_alterata"], PER_INSIEME, DIST_ALT, viste))


# ---------------------------------------------------------------- banca delle formule tenute
class Banca:
    def __init__(self, problema, budget, traccia=None):
        self.x1 = problema["X"][:N_SONDA, 0].copy()
        self.x2 = problema["X"][:N_SONDA, 1].copy()
        self.yp = problema["Y"][:N_SONDA].copy()
        self.X, self.Y = problema["X"], problema["Y"]
        self.budget = budget
        self.valori = np.empty((budget, N_SONDA))
        self.op, self.sx, self.dx = [], [], []
        self.viste = set()
        self.valutate = 0
        self.trovata = None
        self.traccia = traccia

    def albero(self, i):
        o = self.op[i]
        if o < 4:
            return (o,)
        if o < 9:
            return (o, self.albero(self.sx[i]))
        return (o, self.albero(self.sx[i]), self.albero(self.dx[i]))

    def offri(self, M, ops, sin, des):
        """Esamina in ordine le candidate (righe di M). Restituisce True se la ricerca deve fermarsi."""
        resto = self.budget - self.valutate
        if resto <= 0:
            return True
        if len(M) > resto:
            M, ops, sin, des = M[:resto], ops[:resto], sin[:resto], des[:resto]
        valide = np.all(np.abs(M) <= VMAX, axis=1)            # NaN e infiniti risultano non validi
        chiavi = np.floor(M * 1e7 + 0.5)
        chiavi[~valide] = 0.0
        chiavi += 0.0                                           # -0 diventa +0
        errore = ((M - self.yp) ** 2).sum(axis=1)
        soglia = EPS * EPS * N_SONDA
        for k in range(len(M)):
            self.valutate += 1
            if self.traccia is not None and len(self.traccia) < self.traccia_max:
                self.traccia.append((int(ops[k]), int(sin[k]), int(des[k])))
            if valide[k]:
                chiave = chiavi[k].tobytes()
                if chiave not in self.viste:
                    self.viste.add(chiave)
                    i = len(self.op)
                    self.valori[i] = M[k]
                    self.op.append(int(ops[k]))
                    self.sx.append(int(sin[k]))
                    self.dx.append(int(des[k]))
                    if errore[k] <= soglia:
                        t = self.albero(i)
                        m = 0.0
                        for p in range(N_PUNTI):
                            d = valuta(t, self.X[p, 0], self.X[p, 1]) - self.Y[p]
                            m += d * d
                        if m <= EPS * EPS * N_PUNTI:
                            self.trovata = t
                            return True
            if self.valutate >= self.budget:
                return True
        return False


UNARIE = {4: np.sqrt, 5: np.abs, 6: np.sin, 7: np.cos, 8: np.square}
BINARIE = {9: np.add, 10: np.subtract, 11: np.multiply, 12: np.divide}


def terminale(b, u):
    return [b.x1, b.x2, np.full(N_SONDA, 2.0), np.full(N_SONDA, math.pi)][u].reshape(1, N_SONDA)


def ricerca_guidata(problema, costi, budget, traccia=None, traccia_max=0):
    """Bracci A, C, D: formule per costo totale crescente. Ordine dentro il livello come da protocollo, sezione 4."""
    b = Banca(problema, budget, traccia)
    b.traccia_max = traccia_max
    inizio = [0] * (LIVELLO_MAX + 2)
    fermo = False
    for c in range(1, LIVELLO_MAX + 1):
        inizio[c] = len(b.op)
        for u in range(4):
            if not fermo and costi[u] == c:
                fermo = b.offri(terminale(b, u), [u], [-1], [-1])
        for u in range(4, 9):
            liv = c - costi[u]
            if fermo or liv < 1:
                continue
            a0, a1 = inizio[liv], inizio[liv + 1]
            if a1 > a0:
                idx = np.arange(a0, a1)
                fermo = b.offri(UNARIE[u](b.valori[a0:a1]), np.full(a1 - a0, u), idx, np.full(a1 - a0, -1))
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
                    limite = min(b1, j0 + (b.budget - b.valutate))
                    fermo = b.offri(BINARIE[o](b.valori[i], b.valori[j0:limite]), np.full(limite - j0, o),
                                    np.full(limite - j0, i), np.arange(j0, limite))
                    if fermo:
                        break
            if fermo:
                break
        inizio[c + 1] = len(b.op)
        if fermo:
            break
    return b


def ricerca_esaustiva(problema, budget, traccia=None, traccia_max=0):
    """Braccio B: formule per numero di nodi crescente, con l'ordine della Fase B."""
    b = Banca(problema, budget, traccia)
    b.traccia_max = traccia_max
    inizio, fermo = [0, 0], False
    for n in range(1, LIVELLO_MAX + 1):
        while len(inizio) <= n + 1:
            inizio.append(0)
        inizio[n] = len(b.op)
        if n == 1:
            for u in range(4):
                if not fermo:
                    fermo = b.offri(terminale(b, u), [u], [-1], [-1])
        else:
            a0, a1 = inizio[n - 1], inizio[n]
            if a1 > a0 and not fermo:                       # per ogni sottoformula, le cinque unarie in ordine
                m = a1 - a0
                blocco = np.stack([UNARIE[u](b.valori[a0:a1]) for u in range(4, 9)], axis=1).reshape(m * 5, N_SONDA)
                fermo = b.offri(blocco, np.tile(np.arange(4, 9), m), np.repeat(np.arange(a0, a1), 5), np.full(m * 5, -1))
            for ls in range(1, n - 1):
                if fermo:
                    break
                ld = n - 1 - ls
                s0, s1, d0, d1 = inizio[ls], inizio[ls + 1], inizio[ld], inizio[ld + 1]
                if d1 <= d0:
                    continue
                for i in range(s0, s1):
                    js = np.arange(d0, d1)
                    quattro = np.stack([BINARIE[o](b.valori[i], b.valori[d0:d1]) for o in range(9, 13)], axis=1)
                    ops = np.tile(np.arange(9, 13), d1 - d0).reshape(d1 - d0, 4)
                    tieni = np.ones((d1 - d0, 4), dtype=bool)
                    if ls > ld:
                        tieni[:, 0] = False
                        tieni[:, 2] = False
                    elif ls == ld:
                        salta = js < i                           # per + e ·: solo coppie con i ≤ j
                        tieni[salta, 0] = False
                        tieni[salta, 2] = False
                    righe = quattro[tieni]
                    fermo = b.offri(righe, ops[tieni], np.full(len(righe), i), np.repeat(js, 4).reshape(d1 - d0, 4)[tieni])
                    if fermo:
                        break
        inizio[n + 1] = len(b.op)
        if fermo:
            break
    return b


# ---------------------------------------------------------------- giudizio
def equivalente(cand, gen, seme, lo, hi, m):
    r, usati, diversi = generatore(seme), 0, 0
    for _ in range(m):
        x = lo + (hi - lo) * r()
        y = lo + (hi - lo) * r()
        t = valuta(gen, x, y)
        if not (-1e6 <= t <= 1e6):
            continue
        usati += 1
        p = valuta(cand, x, y)
        if not (abs(p - t) <= 1e-9 * max(1.0, abs(t))):
            diversi += 1
    return usati > 0 and diversi == 0


def giudica(b, problema):
    fun, est, sin = False, None, False
    if b.trovata is not None:
        fun = equivalente(b.trovata, problema["albero"], 424242, 0.0, 1.0, 2000)
        est = equivalente(b.trovata, problema["albero"], 424243, -3.0, 3.0, 2000)
        sin = canonica(b.trovata) == canonica(problema["albero"])
    esito = "recupero funzionale" if fun else ("formula non equivalente" if b.trovata is not None else
                                                ("budget esaurito senza soluzione" if b.valutate >= b.budget else "spazio esaurito senza soluzione"))
    return dict(id=problema["id"], funzionale_in_dominio=fun, equivalente_dominio_esteso=est, sintattico=sin,
                valutate=b.valutate, esito=esito, formula=scrivi(b.trovata) if b.trovata is not None else None)


def valuta_genoma(costi, problemi, budget):
    per = [giudica(ricerca_guidata(p, costi, budget), p) for p in problemi]
    return dict(recuperi_funzionali=sum(1 for j in per if j["funzionale_in_dominio"]), valutate=sum(j["valutate"] for j in per), per_problema=per)


def valuta_esaustiva(problemi, budget):
    per = [giudica(ricerca_esaustiva(p, budget), p) for p in problemi]
    return dict(recuperi_funzionali=sum(1 for j in per if j["funzionale_in_dominio"]), valutate=sum(j["valutate"] for j in per), per_problema=per)


# ---------------------------------------------------------------- apprendimento
def idoneita(e, n, budget):
    return e["recuperi_funzionali"] - e["valutate"] / (n * budget + 1)


class Valutatore:
    def __init__(self, problemi):
        self.problemi, self.memoria, self.costo, self.valutati = problemi, {}, 0, 0

    def __call__(self, g):
        k = "".join(map(str, g))
        if k not in self.memoria:
            e = valuta_genoma(g, self.problemi, BUDGET_ADD)
            self.costo += e["valutate"]
            self.valutati += 1
            self.memoria[k] = dict(g=list(g), recuperi=e["recuperi_funzionali"], fit=idoneita(e, len(self.problemi), BUDGET_ADD))
        return self.memoria[k]


def muta(g, r):
    c, cambiato = list(g), False
    while not cambiato:
        for i in range(len(c)):
            if r() < P_MUT:
                d = -1 if r() < 0.5 else 1
                v = min(COSTO_MAX, max(COSTO_MIN, c[i] + d))
                if v != c[i]:
                    c[i] = v
                    cambiato = True
    return c


def evolvi(seme, problemi):
    r, ev = generatore(seme), Valutatore(problemi)
    genitore = ev([COSTO_INIZIALE] * 13)
    storia = [dict(generazione=0, genoma="".join(map(str, genitore["g"])), recuperi=genitore["recuperi"], costo_cumulato=ev.costo)]
    for gen in range(1, GENERAZIONI + 1):
        migliore = genitore
        for _ in range(FIGLI):
            figlio = ev(muta(genitore["g"], r))
            if figlio["fit"] >= migliore["fit"]:
                migliore = figlio
        genitore = migliore
        storia.append(dict(generazione=gen, genoma="".join(map(str, genitore["g"])), recuperi=genitore["recuperi"], costo_cumulato=ev.costo))
    return dict(genoma=genitore["g"], recuperi_addestramento=genitore["recuperi"], costo_apprendimento=ev.costo, genomi_valutati=ev.valutati, storia=storia)


def ricerca_casuale(seme, problemi, budget_apprendimento):
    r, ev = generatore(seme), Valutatore(problemi)
    migliore = ev([COSTO_INIZIALE] * 13)
    while ev.costo < budget_apprendimento:
        g = [COSTO_MIN + int(math.floor(r() * (COSTO_MAX - COSTO_MIN + 1))) for _ in range(13)]
        c = ev(g)
        if c["fit"] > migliore["fit"]:
            migliore = c
    return dict(genoma=migliore["g"], recuperi_addestramento=migliore["recuperi"], costo_apprendimento=ev.costo, genomi_valutati=ev.valutati)


# ---------------------------------------------------------------- comandi
def main():
    cmd = sys.argv[1]
    I = tutti_gli_insiemi()
    if cmd == "problemi":
        out = {k: [dict(id=p["id"], formula=p["formula"], nodi=p["nodi"], canonica=canonica(p["albero"]),
                        y0=p["Y"][0], y199=p["Y"][199], x0=p["X"][0, 0]) for p in v] for k, v in I.items()}
        json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False)
    elif cmd == "prova":
        braccio, genoma, dest = sys.argv[2], sys.argv[3], sys.argv[4]
        if genoma == "B":
            res = dict(braccio=braccio, genoma=None, iid=valuta_esaustiva(I["iid"], BUDGET_PROVA), alterata=valuta_esaustiva(I["alterata"], BUDGET_PROVA))
        else:
            g = [int(ch) for ch in genoma]
            res = dict(braccio=braccio, genoma=g, iid=valuta_genoma(g, I["iid"], BUDGET_PROVA), alterata=valuta_genoma(g, I["alterata"], BUDGET_PROVA))
        json.dump(res, open(dest, "w"), ensure_ascii=False)
        print(braccio, genoma, "IID", res["iid"]["recuperi_funzionali"], "alterata", res["alterata"]["recuperi_funzionali"], flush=True)
    elif cmd == "apprendi":
        i, dest = int(sys.argv[2]), sys.argv[3]
        c = evolvi(SEMI["evoluzione"][i - 1], I["addestramento"])
        d = ricerca_casuale(SEMI["ricerca_casuale"][i - 1], I["addestramento"], c["costo_apprendimento"])
        json.dump(dict(corsa=i, C=c, D=d), open(dest, "w"), ensure_ascii=False)
        print("corsa", i, "C", "".join(map(str, c["genoma"])), c["recuperi_addestramento"], c["costo_apprendimento"],
              "| D", "".join(map(str, d["genoma"])), d["recuperi_addestramento"], d["costo_apprendimento"], flush=True)
    elif cmd == "traccia":
        insieme, pid, genoma, n, dest = sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), sys.argv[6]
        tr = []
        if genoma == "B":
            ricerca_esaustiva(I[insieme][pid], n, tr, n)
        else:
            ricerca_guidata(I[insieme][pid], [int(ch) for ch in genoma], n, tr, n)
        json.dump(tr, open(dest, "w"))


if __name__ == "__main__":
    main()
