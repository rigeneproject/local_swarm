"""Corpo, ambiente e vita dell'organismo.

Anello simulato: geni -> cervello -> movimento -> cibo ed energia -> segnali -> geni.
"""
import math
import random

from cervello import Cervello
from dna import Incoerenza, Nucleo

LATO = 100.0        # lato del mondo quadrato
CIBI = 4
PORTATA = 14.0      # distanza a cui l'odore cala a 1/e
ANTENNA = 3.0       # distanza dei sensori dal centro del corpo
RAGGIO_PASTO = 3.0
V_MAX = 14.0        # unita'/s con motori a 1
GIRO = 9.0          # rad/s per differenza 1 fra i motori
COSTO_BASE = 1.0 / 110.0
COSTO_MOTO = 1.0 / 160.0
PASTO = 0.30
DT = 0.005
OGNI_CORPO = 4      # passi del cervello per passo del corpo (20 ms)
OGNI_GENI = 20      # passi del cervello per passo dei geni (100 ms)


class Mondo:
    def __init__(self, seme, cibi=CIBI):
        self.rng = random.Random(f"mondo-{seme}")
        self.cibi = [self.nuovo() for _ in range(cibi)]

    def nuovo(self):
        return [self.rng.uniform(5, LATO - 5), self.rng.uniform(5, LATO - 5)]

    def odore(self, x, y):
        return min(1.0, sum(math.exp(-math.hypot(cx - x, cy - y) / PORTATA) for cx, cy in self.cibi))


def vivi(genoma, seme, durata=300.0, spenti=(), epi_fermo=False, segnali_tagliati=False, espr_fissa=None,
         cibi=CIBI, costo_moto=COSTO_MOTO, stagioni=None, oracolo=None, traccia=False):
    """Una vita intera. Restituisce le misure e, se chiesto, la traccia per la vista.

    segnali_tagliati: dopo lo sviluppo i geni non ricevono piu' nulla da cervello e corpo.
    stagioni: (cibi in abbondanza, cibi in carestia, durata di ciascun periodo in s); l'inizio e' sfasato
    a caso per ogni seme. None = mondo costante con `cibi`.
    oracolo: (marca di FAME in abbondanza, in carestia): conosce la stagione, e' il tetto per una memoria.
    espr_fissa: valori costanti per i geni di funzione (controllo: stesso livello, nessuna dinamica).
    """
    rng = random.Random(f"corpo-{seme}")
    mondo = Mondo(seme, cibi)
    nucleo = Nucleo(genoma, spenti, epi_fermo)
    nucleo.sviluppa(genoma["sviluppo"]["durata"])
    cerv = Cervello(nucleo.espr, genoma["sviluppo"], rng)
    if espr_fissa:
        if any(genoma["geni"][n]["tipo"] != "funzione" for n in espr_fissa):
            raise ValueError("espr_fissa vale solo per i geni di funzione")
        nucleo.espr.update(espr_fissa)
        segnali_tagliati = True
    somma, letture = {n: 0.0 for n in nucleo.espr}, 0
    x = y = LATO / 2
    ang = rng.uniform(-math.pi, math.pi)
    energia, pasti, cammino, sazio = 0.7, 0, 0.0, 0.0
    fase = random.Random(f"stagione-{seme}").uniform(0, 2 * stagioni[2]) if stagioni else 0.0
    quadri = []
    passi = int(round(durata / DT))
    odore = (0.0, 0.0)
    t = 0.0
    for k in range(passi):
        t = k * DT
        motore = cerv.passo(DT, odore, nucleo.espr)
        if k % OGNI_CORPO == 0:
            dt = DT * OGNI_CORPO
            vel = V_MAX * (motore[0] + motore[1]) / 2
            ang += GIRO * (motore[1] - motore[0]) * dt
            x += vel * math.cos(ang) * dt
            y += vel * math.sin(ang) * dt
            if not (0 <= x <= LATO and 0 <= y <= LATO):      # rimbalzo sul bordo
                x, y = min(LATO, max(0.0, x)), min(LATO, max(0.0, y))
                ang = math.atan2(LATO / 2 - y, LATO / 2 - x) + rng.uniform(-0.8, 0.8)
            cammino += vel * dt
            energia -= (COSTO_BASE + costo_moto * vel / V_MAX) * dt
            if stagioni:
                voluti = stagioni[int((t + fase) / stagioni[2]) % 2]
                while len(mondo.cibi) > voluti:
                    mondo.cibi.pop()
                while len(mondo.cibi) < voluti:
                    mondo.cibi.append(mondo.nuovo())
            for i, (cx, cy) in enumerate(mondo.cibi):
                if math.hypot(cx - x, cy - y) < RAGGIO_PASTO:
                    mondo.cibi[i] = mondo.nuovo()
                    energia = min(1.0, energia + PASTO)
                    pasti += 1
                    sazio = 1.0
                    cerv.apprendi(nucleo.espr)
            # angolo positivo = sinistra
            odore = tuple(mondo.odore(x + ANTENNA * math.cos(ang + s * 0.7), y + ANTENNA * math.sin(ang + s * 0.7))
                          for s in (1, -1))
            if energia <= 0.0:
                energia = 0.0
                break
        if k % OGNI_GENI == 0:
            dt = DT * OGNI_GENI
            sazio *= 1.0 - dt / 5.0
            if oracolo:
                nucleo.acc["FAME"] = oracolo[int((t + fase) / stagioni[2]) % 2]
            if not segnali_tagliati:
                nucleo.passo(dt, {"fame": 1.0 - energia, "attivita": cerv.attivita, "pasto": sazio,
                                  "odore": (odore[0] + odore[1]) / 2})
            letture += 1
            for n, v in nucleo.espr.items():
                somma[n] += v
            cerv.dimentica(dt)
            cerv.controlla()
            if not (math.isfinite(x + y + ang) and 0.0 <= energia <= 1.0):
                raise Incoerenza(f"corpo: x={x} y={y} energia={energia}")
            if traccia:
                quadri.append({
                    "t": round(t, 2), "x": round(x, 2), "y": round(y, 2), "a": round(ang, 3),
                    "e": round(energia, 3), "p": pasti,
                    "c": [[round(a, 1), round(b, 1)] for a, b in mondo.cibi],
                    "g": [round(v, 3) for v in nucleo.espr.values()],
                    "m": [round(v, 3) for v in nucleo.acc.values()],
                    "s": cerv.sparati[:], "h": [round(s[3], 3) for s in cerv.sinapsi]})
                cerv.sparati = [0] * cerv.n
    fine = t + DT
    esito = {"seme": seme, "pasti": pasti, "vita": round(fine, 2), "cammino": round(cammino, 1),
             "energia": round(energia, 3), "neuroni": cerv.n, "sinapsi": len(cerv.sinapsi),
             "attivita": round(cerv.attivita, 4), "espr": {n: round(v, 3) for n, v in nucleo.espr.items()},
             "espr_media": {n: round(v / max(1, letture), 4) for n, v in somma.items()},
             "acc": {n: round(v, 3) for n, v in nucleo.acc.items()}}
    if traccia:
        esito["traccia"] = {"quadri": quadri, "geni": list(nucleo.espr), "neuroni": cerv.neuroni,
                            "sinapsi": [[s[0], s[1], round(s[2], 3)] for s in cerv.sinapsi],
                            "lato": LATO, "epi": [n for n, d in genoma["geni"].items() if d.get("epi")]}
    return esito
