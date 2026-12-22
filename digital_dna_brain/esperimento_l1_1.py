"""L1.1: movimento costoso, abbondanza e carestia. La memoria epigenetica della fame serve?

python esperimento_l1_1.py costi       DB-05: quale spinta fissa conviene in ciascun mondo (semi 0-23)
python esperimento_l1_1.py margine     tetto raggiungibile conoscendo la stagione (semi 0-15)
python esperimento_l1_1.py calibra     marche candidate contro marche fisse (semi 0-59)
python esperimento_l1_1.py prova       DB-06, ipotesi lette da ipotesi/l1_1.json (circa 2 minuti)
"""
import copy
import json
import sys
from multiprocessing import Pool

import dna
import organismo
from esperimento import GENOMA, QUI, codice, confronto, holm, media


def _una(a):
    chiave, seme, g, kw = a
    r = organismo.vivi(g, seme, **kw)
    return chiave, seme, r


def corri(condizioni, semi, processi=8):
    """condizioni: {chiave: (genoma, parametri di vivi)}. Restituisce {chiave: {seme: esito}}."""
    out = {k: {} for k in condizioni}
    with Pool(processi) as p:
        for k, s, r in p.imap_unordered(_una, [(k, s, g, kw) for k, (g, kw) in condizioni.items() for s in semi], chunksize=4):
            out[k][s] = r
    return out


def costi():
    g = dna.carica(GENOMA)
    livelli, prezzi, mondi = (0.01, 0.1, 0.2, 0.3, 0.45, 0.6, 1.0), (160, 50, 25), (4, 1)
    out = corri({(m, c, f): (g, {"cibi": m, "costo_moto": 1 / c, "espr_fissa": {"FAME": f}})
                 for m in mondi for c in prezzi for f in livelli}, range(24))
    print("vita media in s (pasti); colonne = FAME fissa a", livelli)
    for m in mondi:
        for c in prezzi:
            print(f"cibi {m} costo 1/{c:<3d}", "  ".join(
                f"{media([r['vita'] for r in out[m, c, f].values()]):5.0f} ({media([r['pasti'] for r in out[m, c, f].values()]):4.1f})"
                for f in livelli))


FISSE = tuple(round(0.1 * i, 1) for i in range(1, 11))


def con_marca(**epi):
    g = copy.deepcopy(dna.carica(GENOMA))
    g["geni"]["FAME"]["epi"] = epi
    err = dna.controlla(g)
    if err:
        raise dna.GenomaNonValido("; ".join(err))
    return g


def fisse(mondo):
    return {f"fissa {m}": (con_marca(segnale="fame", minimo=m, tau=60.0), {**mondo, "epi_fermo": True}) for m in FISSE}


def riga(k, rr):
    rr = list(rr.values())
    print(f"  {k:44s} vita {media([r['vita'] for r in rr]):6.1f}   pasti {media([r['pasti'] for r in rr]):5.1f}"
          f"   vivi {sum(r['energia'] > 0 for r in rr)}/{len(rr)}")


def margine():
    """Quanto guadagna chi conosce la stagione rispetto alla migliore marca fissa? Senza margine, nessuna memoria serve."""
    g, mondi = dna.carica(GENOMA), [(6, 1, 60.0), (8, 1, 60.0), (8, 0, 60.0), (8, 1, 40.0)]
    c = {}
    for st in mondi:
        mondo = {"stagioni": st, "costo_moto": 1 / 50, "durata": 600.0}
        c.update({(st, k): v for k, v in fisse(mondo).items()})
        for alto in (0.6, 1.0):
            for basso in (0.0, 0.2):
                c[st, f"oracolo {alto}/{basso}"] = (g, {**mondo, "epi_fermo": True, "oracolo": (alto, basso)})
    out = corri(c, range(16))
    for st in mondi:
        print("stagioni", st)
        qui = {k[1]: v for k, v in out.items() if k[0] == st}
        for k in sorted(qui, key=lambda k: -media([r["vita"] for r in qui[k].values()]))[:6]:
            riga(k, qui[k])


MONDO = {"stagioni": (6, 1, 60.0), "costo_moto": 1 / 50, "durata": 600.0}


def calibra():
    mondo = MONDO
    c = fisse(mondo)
    c["oracolo"] = (dna.carica(GENOMA), {**mondo, "epi_fermo": True, "oracolo": (1.0, 0.0)})
    c["L1: la fame apre"] = (dna.carica(GENOMA), mondo)
    for m in (0.1, 0.3):
        for tau in (20.0, 60.0):
            c[f"la fame chiude, min {m} tau {tau:.0f}"] = (con_marca(segnale="fame", minimo=m, tau=tau, verso=-1), mondo)
        for tau in (30.0, 60.0):
            for gu in (4, 10):
                c[f"i pasti aprono, min {m} tau {tau:.0f} guad {gu}"] = (
                    con_marca(segnale="pasto", minimo=m, tau=tau, guadagno=gu), mondo)
    out = corri(c, range(60))
    for k in sorted(out, key=lambda k: -media([r["vita"] for r in out[k].values()])):
        riga(k, out[k])


def condizioni_prova(ip):
    m = ip["memoria"]
    c = {f"fissa {x}": fisse(MONDO)[f"fissa {x}"] for x in ip["fisse"]}
    c["memoria"] = (con_marca(**m), MONDO)
    c["reazione immediata"] = (con_marca(**{**m, "tau": 1.0}), MONDO)
    c["marca di L1"] = (dna.carica(GENOMA), MONDO)
    c["oracolo"] = (dna.carica(GENOMA), {**MONDO, "epi_fermo": True, "oracolo": (1.0, 0.0)})
    return c


def prova():
    ip = json.loads((QUI / "ipotesi" / "l1_1.json").read_text(encoding="utf-8"))
    if ip["codice"] != codice():
        sys.exit("RIFIUTATO: il codice o il genoma sono cambiati dopo la scrittura delle ipotesi")
    semi = range(*ip["semi"])
    out = corri(condizioni_prova(ip), semi, 12)
    for k in sorted(out, key=lambda k: -media([r["vita"] for r in out[k].values()])):
        riga(k, out[k])
    esiti = []
    for h in ip["ipotesi"]:
        minori = [f"fissa {x}" for x in ip["fisse"]] if h["minore"] == "ogni fissa" else [h["minore"]]
        cc = [(m, confronto([out[h["maggiore"]][s]["vita"] - out[m][s]["vita"] for s in semi], n=4000)) for m in minori]
        peggiore = min(cc, key=lambda x: x[1][0])       # deve battere anche l'avversario piu' forte
        d, lo, hi, _ = peggiore[1]
        p = max(1.0 if x[1][0] <= 0 else x[1][3] for x in cc)
        esiti.append({"id": h["id"], "avversario": peggiore[0], "differenza": round(d, 2), "ic95": [round(lo, 2), round(hi, 2)],
                      "p": p, "base": round(media([r["vita"] for r in out[h["maggiore"]].values()]), 2)})
    for e, ph in zip(esiti, holm([e["p"] for e in esiti])):
        e["p_holm"] = round(ph, 5)
        e["esito"] = "confermata" if ph < ip["soglia_p"] and e["differenza"] >= ip["effetto_minimo"] * e["base"] else "non dimostrata"
        print(e)
    vite = {k: {s: [r["pasti"], r["vita"]] for s, r in sorted(v.items())} for k, v in out.items()}
    (QUI / "risultati" / "l1_1.json").write_text(json.dumps({"codice": codice(), "esiti": esiti, "vite": vite}, ensure_ascii=False),
                                                 encoding="utf-8", newline="\n")


if __name__ == "__main__":
    {"costi": costi, "margine": margine, "calibra": calibra, "prova": prova}[sys.argv[1]]()
