"""F2-10: classifica di CPM01 ricalcolata sui dati appresi, con le scale fisse (F2-07) e con quelle per area.

Lavora su una copia temporanea della memoria (memory/cpm01.lordi.json se c'e', altrimenti memory/cpm01.json):
non cambia niente. Per ogni area appresa: modello caricato = quello usato davvero, poi un altro modello caricato.
Uso: python bench\\cpm_rescore.py
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from core.advisor import Advisor  # noqa: E402

STATS = {"ram_free_gb": 14.0, "vram_total_gb": 12.8, "vram_used_gb": 12.0}
SIZES = {"qwen3-coder:30b": 17697, "glm-4.7-flash:latest": 18138}


def main():
    src = ROOT / "memory" / "cpm01.lordi.json"
    if not src.exists():
        src = ROOT / "memory" / "cpm01.json"
    data = json.loads(src.read_text(encoding="utf-8"))
    areas = {}
    for k in data["memory"]:
        _, model, area = json.loads(k)
        areas[area] = model
    cands = sorted(set(SIZES) | set(areas.values()))
    print(f"Dati: {src.name}, {len(data['memory'])} voci; candidati {cands}\n")
    with tempfile.TemporaryDirectory() as d:
        for scale in ("fisso", "area"):
            p = Path(d) / f"{scale}.json"
            shutil.copy(src, p)
            raw = json.loads(p.read_text(encoding="utf-8"))
            raw["joules"] = "netti"   # niente migrazione: confronto sugli stessi numeri
            p.write_text(json.dumps(raw), encoding="utf-8")
            a = Advisor(p, cands, SIZES, scale=scale)
            print(f"== scala {scale}")
            for area, used in areas.items():
                other = next(m for m in cands if m != used)
                for loaded in (used, other):
                    r = a.consult(area, used, loaded, STATS, 1000.0)
                    rk = ", ".join(f"{x['id'].split(':')[0]} {x['score']:.3f}" for x in r["ranking"])
                    tag = "d'accordo" if r["agree"] else f"propone {r['candidate']}"
                    print(f"  {area:12} usato {used.split(':')[0]:13} caricato {loaded.split(':')[0]:13} "
                          f"-> {tag:32} [{rk}]")
            print()


main()
