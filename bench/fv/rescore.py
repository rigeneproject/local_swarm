"""Ricalcola i punteggi di una batteria sulle risposte gia' salvate (senza rieseguire i modelli),
dopo una correzione del criterio. Aggiorna i JSON dei risultati e riscrive le righe di summary.jsonl.

Uso: python bench\\fv\\rescore.py revisione"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import BATTERIES, OUT  # noqa: E402
from common import default_aggregate  # noqa: E402

name = sys.argv[1]
mod = BATTERIES[name]
cases = {c["id"]: c for c in mod.CASES}
updated = {}
for f in sorted(OUT.glob(f"*_{name}*.json")):
    res = json.loads(f.read_text(encoding="utf-8"))
    for r in res["cases"]:
        if r["id"] not in cases or "output" not in r:
            continue
        # vecchi risultati salvavano solo 2000 caratteri: su una risposta tagliata il ricalcolo non e' affidabile
        if r.get("output_len", len(r["output"])) > len(r["output"]) or ("output_len" not in r and len(r["output"]) >= 2000):
            r["rescore_skipped"] = "risposta salvata incompleta: punteggio originale mantenuto"
            continue
        r["score"], r["detail"] = mod.score(cases[r["id"]], r["output"])
    agg = getattr(mod, "aggregate", default_aggregate)
    s, passed, metrics = agg(res["cases"])
    old = res["score"]
    res.update(score=s, passed=passed, metrics=metrics, rescored=True)
    f.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    updated[(res["model"], res["timestamp"])] = res
    print(f"{res['model']:<26} {old} -> {s} passed={passed}")

summary = OUT / "summary.jsonl"
lines = []
for ln in summary.read_text(encoding="utf-8").splitlines():
    row = json.loads(ln)
    res = updated.get((row["model"], row["timestamp"]))
    if row["battery"] == name and res:
        row.update(score=res["score"], passed=res["passed"], metrics=res["metrics"], rescored=True)
    lines.append(json.dumps(row, ensure_ascii=False))
summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
