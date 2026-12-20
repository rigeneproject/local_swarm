"""Esegue le batterie FV su uno o piu' modelli e salva i risultati.

Uso:
  python bench\\fv\\run.py --models glm-4.7-flash:latest,devstral:24b --batteries all [--think]
  python bench\\fv\\run.py --models qwen3-coder:30b --batteries instradamento,rischio

Risultati: bench/fv/results/<data>_<modello>_<batteria>.json  +  una riga per batteria in results/summary.jsonl
Guardia: prima di ogni batteria controlla la RAM libera (si ferma sotto 3 GB a modello scaricato)."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import b_amigdala, b_coding, b_linguaggio, b_memoria, b_pianificazione, b_prestazioni, b_regole, b_revisione, b_talamo  # noqa: E401,E402
from common import free_ram_gb, run_battery, unload_all  # noqa: E402

BATTERIES = {m.NAME: m for m in (b_talamo, b_amigdala, b_memoria, b_pianificazione, b_coding,
                                 b_revisione, b_linguaggio, b_regole, b_prestazioni)}
OUT = HERE / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--batteries", default="all")
    ap.add_argument("--think", action="store_true", help="attiva il ragionamento sui modelli che lo supportano")
    a = ap.parse_args()
    names = list(BATTERIES) if a.batteries == "all" else [b.strip() for b in a.batteries.split(",")]
    for n in names:
        if n not in BATTERIES:
            sys.exit(f"Batteria sconosciuta: {n}. Disponibili: {', '.join(BATTERIES)}")
    OUT.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    for model in [m.strip() for m in a.models.split(",") if m.strip()]:
        unload_all()
        time.sleep(2)
        ram = free_ram_gb()
        if 0 <= ram < 3:
            print(json.dumps({"model": model, "skip": f"RAM libera {ram} GB < 3"}), flush=True)
            continue
        for n in names:
            res = run_battery(BATTERIES[n], model, {"think": a.think})
            res["timestamp"] = datetime.now().isoformat(timespec="seconds")
            safe = re.sub(r"[^\w.-]", "_", model)
            (OUT / f"{stamp}_{safe}_{n}{'_think' if a.think else ''}.json").write_text(
                json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            line = {k: res[k] for k in ("timestamp", "model", "battery", "area", "think", "score", "passed", "wall_s", "metrics")}
            with (OUT / "summary.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
            print(json.dumps(line, ensure_ascii=False), flush=True)
        unload_all()


if __name__ == "__main__":
    main()
