"""Controlli e tabelle riproducibili dai dati grezzi. Richiede solo NumPy."""
import json
from pathlib import Path
import numpy as np


def read(name):
    return [json.loads(line) for line in Path(name + ".jsonl").read_text().splitlines()]


dev, test = read("sviluppo"), read("conferma")
seeds = range(101, 109)
orders = ["prod", "diff"]
groups = "ABCDE"
rates = [.003, .01, .03]
assert len(dev) == 24 and len(test) == 80
scores = {}
for g in "AB":
    scores[g] = {}
    for rate in rates:
        rows = [r for r in dev if r["group"] == g and r["lr"] == rate]
        assert {(r["seed"], r["first"]) for r in rows} == {
            (s, o) for s in (11, 12) for o in orders}
        scores[g][rate] = np.mean([r[k] for r in rows for k in ("switch_old_id", "end_new_id")])
lookup = {(r["group"], r["seed"], r["first"]): r for r in test}
assert len(lookup) == 80
for (g, s, o), r in lookup.items():
    ref = "A" if g in "AC" else "B"
    assert r["lr"] == min(scores[ref], key=scores[ref].get)
    for k in r:
        if k.startswith("start"):
            assert r[k] == lookup["A", s, o][k]
        if k.startswith("switch"):
            assert r[k] == lookup[ref, s, o][k]
    r["forget"] = r["end_old_id"] - r["switch_old_id"]
    for domain in ("id", "ood"):
        r[domain] = (r["end_old_" + domain] + r["end_new_" + domain])/2

fields = [k for k in test[0] if k not in ("seed", "first", "group", "lr")]
boot = np.random.default_rng(2026).integers(0, 8, size=(10000, 8))
summary = {}
lines = []
add = lines.append


def table(head, rows):
    add("| " + " | ".join(head) + " |")
    add("|" + "---|" * len(head))
    for row in rows:
        add("| " + " | ".join(map(str, row)) + " |")
    add("")


def ci(a):
    assert np.isfinite(a).all()
    low, high = np.quantile(a[boot].mean(axis=1), [.025, .975])
    return [float(a.mean()), float(low), float(high)]


def interval(stats):
    m, lo, hi = stats
    return f"{m:.4f} [{lo:.4f}, {hi:.4f}]"


add("# WSNE-02 · Misure di conferma\n")
add("Errori quadratici medi su esempi esclusi dall’addestramento. ID indica il dominio di addestramento e OOD la cornice esterna. Valori inferiori sono migliori. Le parentesi riportano intervalli bootstrap descrittivi al 95% su otto semi.\n")
add("## Scelta del tasso su dati di sviluppo\n")
table(["Metodo"] + list(map(str, rates)), [[g] + [f"{v:.6f}" for v in scores[g].values()] for g in "AB"])
for label, selected in [("Entrambi gli ordini", orders), ("Prodotto poi differenza", ["prod"]),
                        ("Differenza poi prodotto", ["diff"])]:
    add(f"## {label}\n")
    vectors = {g: {k: np.array([np.mean([lookup[g, s, o][k] for o in selected])
                                 for s in seeds]) for k in fields} for g in groups}
    stats = {g: {k: ci(a) for k, a in v.items()} for g, v in vectors.items()}
    summary[label] = dict(metrics=stats, contrasts={})
    table(["Gruppo", "Primo ID iniziale", "Al cambio", "Finale", "Secondo ID al cambio", "Dopo 20", "Dopo 100"],
          [[g] + [f"{stats[g][k][0]:.5f}" for k in ("start_old_id", "switch_old_id", "end_old_id",
                                                        "switch_new_id", "early_new_id", "end_new_id")] for g in groups])
    table(["Gruppo", "Dimenticanza", "ID finale", "OOD finale"],
          [[g] + [interval(stats[g][k]) for k in ("forget", "id", "ood")] for g in groups])
    checks = []
    for g in groups:
        m = {k: v[0] for k, v in stats[g].items()}
        gain = 1 - m["switch_old_id"]/m["start_old_id"]
        adapt = 1 - m["end_new_id"]/m["switch_new_id"]
        keep = gain >= .5 and m["forget"] <= .01
        outside = m["ood"] <= 2*m["id"] and all(m["end_"+k+"_ood"] < m["start_"+k+"_ood"] for k in ("old", "new"))
        checks.append([g, f"{gain:.1%}", f"{adapt:.1%}", "sì" if keep else "no",
                       f'{m["ood"]/m["id"]:.2f}', "sì" if outside else "no", f'{m["seconds_stage2"]:.3f}'])
    table(["Gruppo", "Acquisizione", "Adattamento", "Conservazione", "OOD/ID", "Criterio OOD", "Secondi fase 2"], checks)
    contrasts = []
    for pair in ("CA", "DB", "DE", "BA", "DC"):
        left, right = pair
        diffs = {k: ci(vectors[left][k] - vectors[right][k]) for k in fields}
        summary[label]["contrasts"][pair] = diffs
        passed = diffs["forget"][2] < 0 and diffs["end_new_id"][0] <= .01
        contrasts.append([left+"−"+right] + [interval(diffs[k]) for k in ("forget", "end_new_id", "ood")]
                         + ["sì" if passed else "no"])
    table(["Confronto", "Δ dimenticanza", "Δ secondo ID", "Δ OOD", "Vantaggio di conservazione"], contrasts)

Path("misure.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
Path("statistiche.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", newline="\n")
print("Verificati 24 record di sviluppo e 80 di conferma.")
