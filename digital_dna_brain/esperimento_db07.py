"""DB-07: il gene FRENO serve in L1.1? E l'odore medio e' un segnale utile per la marca epigenetica?

python esperimento_db07.py calibra      candidati a confronto (semi 0-99)
python esperimento_db07.py prova        ipotesi lette da ipotesi/db07.json, semi riservati (circa 5 minuti)
"""
import copy
import json
import math
import sys

import dna
from esperimento import QUI, codice, confronto, holm, media
from esperimento_l1_1 import MONDO, corri, riga

L11 = dna.carica(QUI / "genomi" / "l1_1.json")
FILE = ("genomi/l1_1.json", "esperimento.py", "esperimento_l1_1.py", "esperimento_db07.py")
SCARSO = {"cibi": 2, "durata": 300.0}       # il mondo di L1, per ripetere H3


def genoma(freno=None, epi=None):
    """freno: None = gene assente, altrimenti le voci da cambiare; epi: marca di FAME (numero = costante)."""
    g = copy.deepcopy(L11)
    if freno is None:
        del g["geni"]["FRENO"]
    else:
        g["geni"]["FRENO"].update(freno)
    if epi is not None:
        g["geni"]["FAME"]["epi"] = (epi if isinstance(epi, dict)
                                    else {"segnale": "fame", "minimo": epi, "tau": 60.0, "guadagno": 0})
    err = dna.controlla(g)
    if err:
        raise dna.GenomaNonValido("; ".join(err))
    return g


def costante(x):
    """FRENO che vale sempre x: stesso livello, nessuna regolazione."""
    return {"base": math.log(x / (1 - x)), "regola": {}, "segnali": {}}


def odore(minimo, tau, guadagno):
    return {"segnale": "odore", "minimo": minimo, "tau": tau, "guadagno": guadagno}


def oracolo():
    return genoma(), {**MONDO, "epi_fermo": True, "oracolo": (1.0, 0.0)}


def ordina(out):
    for k in sorted(out, key=lambda k: -media([r["vita"] for r in out[k].values()])):
        riga(k, out[k])


def calibra():
    c = {f"senza FRENO, marca {m}": (genoma(epi=m), MONDO) for m in (0.2, 0.4, 0.6, 0.8, 1.0)}
    c["FRENO attuale (dopo il pasto)"] = (genoma({}), MONDO)
    for b, w in ((3.0, -10.0), (1.0, -10.0)):
        c[f"FRENO sazieta' {b}/{w}"] = (genoma({"base": b, "segnali": {"fame": w}}), MONDO)
    for b, w in ((2.0, -10.0), (4.0, -10.0)):
        c[f"FRENO senza odore {b}/{w}"] = (genoma({"base": b, "segnali": {"odore": w}}), MONDO)
    for tau in (5.0, 15.0, 30.0):
        for gu in (1, 2):
            c[f"odore apre, min 0.1 tau {tau:.0f} guad {gu}"] = (genoma(epi=odore(0.1, tau, gu)), MONDO)
    c["oracolo"] = oracolo()
    out = corri(c, range(100), 12)
    ordina(out)
    for k, v in out.items():
        if k.startswith("FRENO"):
            print(k, "livello medio", round(sum(r["espr_media"]["FRENO"] * r["vita"] for r in v.values())
                                            / sum(r["vita"] for r in v.values()), 3))


def condizioni_prova(ip):
    """{nome: (genoma, parametri)}; il secondo gruppo usa meno semi."""
    o, solo_moto = ip["odore"], {**MONDO, "stagioni": None}
    c = {f"senza FRENO, marca {m}": (genoma(epi=m), MONDO) for m in ip["marche"]}
    c["FRENO"] = (genoma({}), MONDO)
    c["FRENO costante"] = (genoma(costante(ip["freno_medio"])), MONDO)
    c["odore"] = (genoma(epi=odore(**o)), MONDO)
    c["odore immediato"] = (genoma(epi=odore(**{**o, "tau": 1.0})), MONDO)
    c["FRENO e odore"] = (genoma({}, odore(**o)), MONDO)
    l1 = dna.carica(QUI / "genomi" / "l1.json")
    d = {"L1 intatto": (l1, SCARSO), "L1 senza FAME": (l1, {**SCARSO, "spenti": ["FAME"]})}
    for cibi in (6, 1):
        for m in (0.0, 1.0):
            d[f"{cibi} cibi, marca {m}"] = (genoma(epi=m), {**solo_moto, "cibi": cibi, "durata": 300.0})
    return c, d


def prova():
    ip = json.loads((QUI / "ipotesi" / "db07.json").read_text(encoding="utf-8"))
    if ip["codice"] != codice(*FILE):
        sys.exit("RIFIUTATO: codice, genomi o script sono cambiati dopo la scrittura delle ipotesi")
    a, b = condizioni_prova(ip)
    out = corri(a, range(*ip["semi"]), 14)
    out.update(corri(b, range(ip["semi"][0], ip["semi"][0] + ip["semi_controlli"]), 14))
    ordina(out)
    esiti = []
    for h in ip["ipotesi"]:
        su = out[h["maggiore"]]
        minori = [k for k in out if k.startswith("senza FRENO")] if h["minore"] == "ogni marca costante" else [h["minore"]]
        cc = [(m, confronto([su[s]["vita"] - out[m][s]["vita"] for s in sorted(su)], n=4000)) for m in minori]
        nome, (d, lo, hi, _) = min(cc, key=lambda x: x[1][0])       # deve battere anche l'avversario piu' forte
        esiti.append({"id": h["id"], "maggiore": h["maggiore"], "avversario": nome, "differenza": round(d, 2),
                      "ic95": [round(lo, 2), round(hi, 2)], "p": max(1.0 if x[1][0] <= 0 else x[1][3] for x in cc),
                      "base": round(media([r["vita"] for r in su.values()]), 2)})
    for e, ph in zip(esiti, holm([e["p"] for e in esiti])):
        e["p_holm"] = round(ph, 5)
        e["esito"] = "confermata" if ph < ip["soglia_p"] and e["differenza"] >= ip["effetto_minimo"] * e["base"] else "non dimostrata"
        print(e)
    vite = {k: {s: [r["pasti"], r["vita"]] for s, r in sorted(v.items())} for k, v in out.items()}
    (QUI / "risultati" / "db07.json").write_text(json.dumps({"codice": codice(*FILE), "esiti": esiti, "vite": vite}, ensure_ascii=False),
                                                 encoding="utf-8", newline="\n")


if __name__ == "__main__":
    {"calibra": calibra, "prova": prova}[sys.argv[1]]()
