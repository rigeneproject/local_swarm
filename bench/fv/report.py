"""Matrice modello x batteria dall'ultimo risultato di ogni coppia, con le metriche chiave.
Uso: python bench\\fv\\report.py [--since 2026-12-13T21:20]"""
import argparse
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results"
ap = argparse.ArgumentParser()
ap.add_argument("--since", default="")
a = ap.parse_args()

latest = {}
for f in OUT.glob("*.json"):
    r = json.loads(f.read_text(encoding="utf-8"))
    if r.get("timestamp", "") < a.since or r.get("think"):
        continue
    k = (r["model"], r["battery"])
    if k not in latest or r["timestamp"] > latest[k]["timestamp"]:
        latest[k] = r

models = sorted({m for m, _ in latest})
bats = ["instradamento", "rischio", "memoria", "pianificazione", "coding_strumenti", "revisione", "linguaggio",
        "aderenza_regole", "prestazioni"]
print("modello".ljust(26) + "".join(b[:10].rjust(11) for b in bats) + "  media  superate  tempo_min")
for m in models:
    row, tot, ok, secs = "", 0, 0, 0
    for b in bats:
        r = latest.get((m, b))
        if not r:
            row += "-".rjust(11)
            continue
        row += f"{r['score']:.2f}{'' if r['passed'] else '*'}".rjust(11)
        tot += r["score"]; ok += r["passed"]; secs += r.get("wall_s", 0)
    print(m.ljust(26) + row + f"  {tot / len(bats):.3f}  {ok}/{len(bats)}  {secs / 60:6.1f}")
print("\n* = non superata\n")
for m in models:
    print(f"== {m}")
    for b in bats:
        r = latest.get((m, b))
        if r:
            print(f"   {b:<18} {json.dumps(r['metrics'], ensure_ascii=False)[:220]}")
