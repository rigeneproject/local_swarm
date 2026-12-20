"""Confronto tra motore JavaScript e riscrittura Python della Fase D, sull'insieme di sviluppo.
Uso: python3 confronta_d.py   (legge ../out_sviluppo/dump_*.json e risultati/py_*.json)"""
import glob, json, os, re
qui = os.path.dirname(os.path.abspath(__file__))
tot = dict(problemi=0, esito=0, valutate=0, costi=0, impulsi=0, round=0)
for f in sorted(glob.glob(os.path.join(qui, "risultati", "py_*.json"))):
    m = re.match(r"py_(A|T\d)(?:_E|_F(\d+))?\.json", os.path.basename(f))
    nome, seme = m.group(1), int(m.group(2) or 0)
    js = json.load(open(os.path.join(qui, "..", "out_sviluppo", "dump_%s_%d.json" % (nome, seme))))
    py = json.load(open(f))
    r = dict(problemi=len(py), esito=0, valutate=0, costi=0, impulsi=0, round=0)
    prima = None
    for a, b in zip(js, py):
        assert a["id"] == b["id"]
        ok = [a["funzionale_in_dominio"] == b["funzionale_in_dominio"], a["valutate"] == b["valutate"], a["costi_finali"] == b["costi_finali"], a["impulsi"] == b["impulsi"],
              [(x["costi"], x["valutate"], x["tenute"], x["forme"], x["impulsi"]) for x in a["round"]] == [(x["costi"], x["valutate"], x["tenute"], x["forme"], x["impulsi"]) for x in b["round"]]]
        for k, v in zip(["esito", "valutate", "costi", "impulsi", "round"], ok):
            r[k] += v
        if not all(ok) and prima is None:
            prima = (a["id"], a["round"], b["round"])
    for k in tot:
        tot[k] += r[k]
    print(nome, seme, r, "" if prima is None else "PRIMA DIVERGENZA: %r" % (prima,))
print("TOTALE", tot)
json.dump(tot, open(os.path.join(qui, "risultati", "confronto_d.json"), "w"))
