"""Confronta i risultati della riscrittura Python con i risultati archiviati della Fase C (JavaScript).

Uso: python3 confronta.py CARTELLA_JS CARTELLA_PY REPORT.json
"""
import json
import os
import sys

js_dir, py_dir, dest = sys.argv[1], sys.argv[2], sys.argv[3]
CAMPI = ["funzionale_in_dominio", "equivalente_dominio_esteso", "sintattico", "valutate", "esito", "formula"]
rep = dict(prove={}, apprendimento={}, differenze=[])

for braccio in ["A", "B"] + ["C%d" % i for i in range(1, 6)] + ["D%d" % i for i in range(1, 6)]:
    fp = os.path.join(py_dir, "py_test_%s.json" % braccio)
    if not os.path.exists(fp):
        continue
    J, P = json.load(open(os.path.join(js_dir, "test_%s.json" % braccio))), json.load(open(fp))
    celle = uguali = 0
    for insieme in ("iid", "alterata"):
        for a, b in zip(J[insieme]["per_problema"], P[insieme]["per_problema"]):
            celle += 1
            diff = [c for c in CAMPI if a[c] != b[c]]
            if diff:
                rep["differenze"].append(dict(braccio=braccio, insieme=insieme, problema=a["id"], campi=diff,
                                              js={c: a[c] for c in diff}, py={c: b[c] for c in diff}))
            else:
                uguali += 1
    rep["prove"][braccio] = dict(celle=celle, identiche=uguali, genoma_uguale=J["genoma"] == P["genoma"],
                                 recuperi_js=[J["iid"]["recuperi_funzionali"], J["alterata"]["recuperi_funzionali"]],
                                 recuperi_py=[P["iid"]["recuperi_funzionali"], P["alterata"]["recuperi_funzionali"]],
                                 formule_valutate_js=J["iid"]["valutate"] + J["alterata"]["valutate"],
                                 formule_valutate_py=P["iid"]["valutate"] + P["alterata"]["valutate"])

for i in range(1, 6):
    fp = os.path.join(py_dir, "py_learn_%d.json" % i)
    if not os.path.exists(fp):
        continue
    J, P = json.load(open(os.path.join(js_dir, "learn_%d.json" % i))), json.load(open(fp))
    r = {}
    for k in ("C", "D"):
        r[k] = dict(genoma_uguale=J[k]["genoma"] == P[k]["genoma"], costo_uguale=J[k]["costo_apprendimento"] == P[k]["costo_apprendimento"],
                    recuperi_uguali=J[k]["recuperi_addestramento"] == P[k]["recuperi_addestramento"], genomi_valutati_uguali=J[k]["genomi_valutati"] == P[k]["genomi_valutati"],
                    genoma="".join(map(str, P[k]["genoma"])), costo_py=P[k]["costo_apprendimento"], costo_js=J[k]["costo_apprendimento"])
    r["storia_uguale"] = [(h["genoma"], h["recuperi"], h["costo_cumulato"]) for h in J["C"]["storia"]] == [(h["genoma"], h["recuperi"], h["costo_cumulato"]) for h in P["C"]["storia"]]
    rep["apprendimento"][str(i)] = r

tot = sum(v["celle"] for v in rep["prove"].values())
ok = sum(v["identiche"] for v in rep["prove"].values())
rep["riepilogo"] = dict(celle_di_prova=tot, celle_identiche=ok, bracci=len(rep["prove"]), corse_di_apprendimento=len(rep["apprendimento"]),
                        corse_identiche=sum(1 for r in rep["apprendimento"].values() if r["storia_uguale"] and all(r[k][c] for k in ("C", "D") for c in ("genoma_uguale", "costo_uguale", "recuperi_uguali", "genomi_valutati_uguali"))))
json.dump(rep, open(dest, "w"), ensure_ascii=False, indent=1)
print(json.dumps(rep["riepilogo"], ensure_ascii=False))
for b, v in rep["prove"].items():
    print(b, v["identiche"], "/", v["celle"], "valutate js/py", v["formule_valutate_js"], v["formule_valutate_py"])
for d in rep["differenze"][:10]:
    print("DIFF", json.dumps(d, ensure_ascii=False))
for i, r in rep["apprendimento"].items():
    print("corsa", i, "C", r["C"], "D", r["D"], "storia", r["storia_uguale"])
