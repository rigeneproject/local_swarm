"""Batteria Prestazioni (Omeostasi): usa le misure di FV-01 (bench/fv01_results.jsonl); se mancano per il modello,
esegue il benchmark. Punteggio: 70% velocita' di generazione a 32k (35 tok/s = 1.0), 30% RAM libera a 65k >= 4 GB."""
import json
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
RESULTS = BENCH / "fv01_results.jsonl"
NAME, AREA = "prestazioni", "Omeostasi"


def _rows(model):
    if not RESULTS.exists():
        return []
    rows = [json.loads(ln) for ln in RESULTS.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [r for r in rows if r.get("model", "").split(":")[0] == model.split(":")[0] and "error" not in r]


def run(model, cfg):
    t0 = time.time()
    rows = _rows(model)
    if not rows:
        sys.path.insert(0, str(BENCH))
        import bench_fv  # noqa: E402
        bench_fv.bench(model)
        rows = _rows(model)
    by_ctx = {r["ctx"]: r for r in rows}
    r32 = by_ctx.get(32768) or (rows[-1] if rows else {})
    r65 = by_ctx.get(65536)
    tps = r32.get("gen_tps", 0)
    ram_ok = bool(r65 and r65.get("free_ram_gb", 0) >= 4)
    s = 0.7 * min(1.0, tps / 35) + 0.3 * ram_ok
    return {"battery": NAME, "area": AREA, "model": model, "think": False, "score": round(s, 3), "passed": s >= 0.6,
            "wall_s": round(time.time() - t0, 1),
            "metrics": {"gen_tps_32k": tps, "long_gen_tps_32k": r32.get("long_gen_tps"),
                        "free_ram_65k_gb": r65.get("free_ram_gb") if r65 else None,
                        "load_s": r32.get("load_s")}, "cases": rows}


def selftest():
    s_fast = 0.7 * min(1.0, 40 / 35) + 0.3
    s_slow = 0.7 * min(1.0, 4 / 35) + 0.0
    return [(f"{NAME}/formula", abs(s_fast - 1.0) < 1e-9 and s_slow < 0.2, "")]
