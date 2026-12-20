"""Analisi delle traiettorie WSNE-03. Dipendenza: numpy."""
import json
from pathlib import Path
import numpy as np

groups = ["A", "R", "F", "D", "P", "T", "TF", "TD"]
tasks = ["Somma", "Prodotto", "Media quadratica", "Differenza", "Seno"]
seeds = range(301, 306)
raw = [json.loads(line) for line in Path("prove.jsonl").read_text().splitlines()]
runs = {(r["seed"], r["group"]): r for r in raw}
assert len(raw) == len(runs) == 40
values = {}
for (s, g), run in runs.items():
    blocks = run["blocks"]
    assert run["initial"] == runs[s, "A"]["initial"]
    assert [b["task"] for b in blocks] == [(s-301+i) % 5 for i in range(15)]
    base = runs[s, "T" if g.startswith("T") else "A"]["blocks"][0]
    assert np.allclose(blocks[0]["end"], base["end"], atol=1e-7, rtol=0)
    quotas = []
    a = np.empty((3, 5, 3))
    for i, b in enumerate(blocks):
        k = b["task"]
        assert len(b["windows"]) == 4
        for q, d in b["windows"]:
            if i == 0 or g in ("A", "T"):
                assert q == 0
            elif g in ("D", "TD"):
                assert np.isfinite(d)
                assert q == 16*(1 + sum(d > z for z in (.005, .02, .05)))
            elif g != "P":
                assert q == 32
            quotas.append(q)
        before = blocks[i-1]["end"] if i else run["initial"]
        a[i//5, k] = before[k], b["early"], b["end"][k]
    if g == "P":
        assert sorted(quotas) == sorted(q for b in runs[s, "D"]["blocks"] for q, _ in b["windows"])
    forget = a[1:, :, 0] - a[:-1, :, 2]
    final = np.array(blocks[-1]["end"])
    metrics = dict(id=final[:5].mean(), ood=final[5:].mean(), forget=forget.mean(),
                   acquired=a[0, :, 2].mean(), first8=a[0, :, 1].mean(),
                   before=a[1:, :, 0].mean(), early=a[1:, :, 1].mean(), after=a[1:, :, 2].mean(),
                   quota=np.mean(quotas[4:]), seconds=run["seconds"],
                   retained=np.mean([b.get("retained", 0)/128 for b in blocks[5:]]))
    for cycle in range(3):
        metrics[f"cycle{cycle+1}"] = np.mean(blocks[cycle*5+4]["end"][:5])
        for j, stage in enumerate(("before", "early", "after")):
            metrics[f"{stage}{cycle+1}"] = a[cycle, :, j].mean()
    for k in range(5):
        metrics[f"id{k}"] = final[k]
        metrics[f"ood{k}"] = final[5+k]
        metrics[f"forget{k}"] = forget[:, k].mean()
    for q in (16, 32, 48, 64):
        metrics[f"q{q}"] = quotas.count(q)
    values[s, g] = metrics

vectors = {g: {key: np.array([values[s, g][key] for s in seeds])
               for key in values[301, "A"]} for g in groups}
boot = np.random.default_rng(2026).integers(0, 5, size=(10000, 5))


def interval(x):
    assert np.isfinite(x).all()
    lo, hi = np.quantile(x[boot].mean(1), [.025, .975])
    return dict(mean=float(x.mean()), low=float(lo), high=float(hi), paired=x.tolist())


stats = {g: {key: interval(v) for key, v in vectors[g].items()} for g in groups}
m = {g: {key: r["mean"] for key, r in stats[g].items()} for g in groups}
lines = ["# WSNE-03 · Risultati sui cinque semi", "",
         "Ogni riga aggrega le cinque rotazioni. Gli errori sono MSE, più bassi sono migliori. "
         "La quota è il numero medio di ricordi per lotto da 128 dopo il primo blocco.", ""]


def table(title, header, rows):
    lines.extend(["## " + title, "", "| " + " | ".join(header) + " |", "|" + "---|"*len(header)])
    for row in rows:
        lines.append("| " + " | ".join(map(str, row)) + " |")
    lines.append("")


def metrics_table(title, head, keys):
    table(title, ["Gruppo"]+head, [[g]+[f"{m[g][k]:.5f}" for k in keys] for g in groups])


metrics_table("Fine di ciascun ciclo", ["ID 1", "ID 2", "ID 3", "OOD 3", "Dimenticanza", "Quota", "Secondi"],
              ["cycle1", "cycle2", "id", "ood", "forget", "quota", "seconds"])
metrics_table("Visite e ritorni", ["Prima +8", "Prima +32", "Rientro", "Rientro +8", "Rientro +32"],
              ["first8", "acquired", "before", "early", "after"])
checks = []
for g in groups:
    x = m[g]
    gain = 1 - x["after"]/x["before"]
    checks.append([g, f"{gain:.1%}"] + ["sì" if v else "no" for v in
                  (gain >= .25, x["forget"] <= .01 and x["acquired"] <= .05,
                   x["id"] <= .03, x["ood"] <= .15)])
table("Criteri assoluti", ["Gruppo", "Riduzione ai ritorni", "Recupero", "Conservazione", "ID", "OOD"], checks)

comparisons, contrast = [], {}
for left, right in [("D","F"), ("D","P"), ("TD","TF"), ("F","R"), ("R","A"),
                    ("F","A"), ("D","A"), ("TF","T"), ("TD","T")]:
    name = left+"−"+right
    d = {key: interval(vectors[left][key]-vectors[right][key]) for key in ("id","ood","forget")}
    contrast[name] = d
    gain = 1-m[left]["id"]/m[right]["id"]
    wins = sum(v < 0 for v in d["id"]["paired"])
    comparisons.append([name, f"{gain:.1%}", wins] +
        [f"{v['mean']:.5f} [{v['low']:.5f}, {v['high']:.5f}]" for v in d.values()])
table("Contrasti appaiati con intervalli bootstrap al 95%", ["Confronto", "Riduzione ID", "Vittorie ID su 5",
      "Δ ID", "Δ OOD", "Δ dimenticanza"], comparisons)
for key, title in [("id", "ID finale"), ("ood", "OOD finale"), ("forget", "Dimenticanza")]:
    metrics_table(title+" per funzione", tasks, [key+str(k) for k in range(5)])
table("Regolatore su 280 finestre per gruppo", ["Gruppo", "16", "32", "48", "64", "Vecchi esempi conservati ai ritorni"],
      [[g] + [int(vectors[g][f"q{q}"].sum()) for q in (16,32,48,64)] +
       [f'{m[g]["retained"]:.1%}'] for g in ("D","P","TD","F","TF")])
table("ID finale per seme", ["Gruppo"] + list(map(str, seeds)),
      [[g] + [f"{v:.5f}" for v in vectors[g]["id"]] for g in groups])
Path("misure.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
Path("statistiche.json").write_text(json.dumps(dict(metrics=stats, contrasts=contrast),
    indent=2, allow_nan=False)+"\n", encoding="utf-8", newline="\n")
print("40 traiettorie, 600 blocchi e 2400 finestre controllati.")
