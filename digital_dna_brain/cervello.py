"""Cervello di pochi neuroni a soglia, costruito leggendo l'espressione dei geni.

Due aree, ciascuna con un lato sinistro e uno destro: sensoriale e motoria.
"""
import math

from dna import Incoerenza

TAU_V = 0.020      # s, membrana
TAU_S = 0.050      # s, corrente sinaptica
TAU_TRACCIA = 1.0  # s, traccia di attivita' per l'apprendimento
TAU_OBLIO = 120.0  # s, ritorno della sinapsi al valore genetico
PESO = 0.9         # scala dei pesi sinaptici
RUMORE = 0.35
APPRENDI = 0.6
H_MIN, H_MAX = -0.8, 1.5


class Cervello:
    def __init__(self, espr, sviluppo, rng):
        ns = int(round(espr["SENS"] * sviluppo["sensoriali_max"]))
        nm = int(round(espr["MOTO"] * sviluppo["motori_max"]))
        self.neuroni = [("sens", lato) for lato in (0, 1) for _ in range(ns)]
        self.neuroni += [("moto", lato) for lato in (0, 1) for _ in range(nm)]
        self.n = len(self.neuroni)
        self.n_moto_lato = nm
        croce = espr["CROCE"]
        # sinapsi: [pre, post, peso genetico, modifica appresa]
        self.sinapsi = []
        for i, (ai, li) in enumerate(self.neuroni):
            for j, (aj, lj) in enumerate(self.neuroni):
                if ai == "sens" and aj == "moto":
                    w = PESO * (croce if li != lj else 1.0 - croce) / ns
                    self.sinapsi.append([i, j, w, 0.0])
        self.v = [rng.random() for _ in self.neuroni]
        self.i_sin = [0.0] * self.n
        self.traccia = [0.0] * self.n
        self.motore = [0.0, 0.0]
        self.attivita = 0.0
        self.rng = rng
        self.sparati = [0] * self.n   # scariche dall'ultima lettura, per la vista

    def passo(self, dt, odore, espr):
        """odore = (sinistra, destra), 0..1. Restituisce il comando motorio (sin, des), 0..1 circa."""
        v, i_sin, tr = self.v, self.i_sin, self.traccia
        gauss = self.rng.gauss
        spinta = max(0.0, 0.70 + 1.2 * espr["FAME"] - 0.8 * espr["FRENO"]) if espr["FAME"] > 0 else 0.0
        scariche = []
        ds, dv, dt_tr = 1.0 - dt / TAU_S, dt / TAU_V, 1.0 - dt / TAU_TRACCIA
        for k, (area, lato) in enumerate(self.neuroni):
            est = 3.0 * odore[lato] if area == "sens" else spinta
            v[k] += dv * (est + i_sin[k] - v[k]) + RUMORE * math.sqrt(dv) * gauss(0.0, 1.0) * 0.5
            i_sin[k] *= ds
            tr[k] *= dt_tr
            if v[k] >= 1.0:
                v[k] = 0.0
                tr[k] += 0.05
                self.sparati[k] += 1
                scariche.append(k)
            elif v[k] < -1.0:
                v[k] = -1.0
        if scariche:
            s = set(scariche)
            forza = espr["SINA"]
            for pre, post, w, h in self.sinapsi:
                if pre in s:
                    i_sin[post] += forza * w * (1.0 + h)
        m = [0.0, 0.0]
        for k in scariche:
            if self.neuroni[k][0] == "moto":
                m[self.neuroni[k][1]] += 1.0
        if self.n_moto_lato:
            for lato in (0, 1):
                freq = m[lato] / self.n_moto_lato / dt / 100.0      # 100 scariche/s = 1
                self.motore[lato] += dt / 0.1 * (freq - self.motore[lato])
        if self.n:
            self.attivita += dt / 1.0 * (min(1.0, len(scariche) / self.n / dt / 100.0) - self.attivita)
        return self.motore

    def apprendi(self, espr):
        """Al pasto si rinforzano le sinapsi che erano attive insieme."""
        for s in self.sinapsi:
            s[3] += APPRENDI * espr["PLAST"] * min(1.0, self.traccia[s[0]] * self.traccia[s[1]])
            s[3] = min(H_MAX, max(H_MIN, s[3]))

    def dimentica(self, dt):
        for s in self.sinapsi:
            s[3] *= 1.0 - dt / TAU_OBLIO

    def controlla(self):
        if not all(math.isfinite(x) and -1.0 <= x < 1.0 for x in self.v):
            raise Incoerenza("potenziale di un neurone fuori dai limiti")
        if not all(H_MIN <= s[3] <= H_MAX for s in self.sinapsi):
            raise Incoerenza("sinapsi fuori dai limiti")
        if not (0.0 <= self.attivita <= 1.0):
            raise Incoerenza("attivita' media fuori dai limiti")
