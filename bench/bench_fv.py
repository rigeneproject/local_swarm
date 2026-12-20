"""FV-01: benchmark dei modelli a piu' contesti, con prompt corto (generazione) e lungo (~11k token, lettura).
Guardie: smette di salire di contesto se la RAM libera scende sotto 3 GB.
Uso: python bench_fv.py <modello> [<modello> ...]   -> stampa JSON per riga e salva in fv01_results.jsonl
"""
import json, sys, time
from pathlib import Path
from bench import post, get, gpu_used_mb, free_ram_gb, unload_all, PROMPT

OUT = Path(__file__).with_name("fv01_results.jsonl")
CTXS = [8192, 32768, 65536]
LONG = ("Here is a code file to review:\n" + "\n".join(
    f"def func_{i}(x):\n    '''helper {i}'''\n    return x * {i} + {i % 7}\n" for i in range(400))
        + "\nSummarize in 3 bullet points what this file does.")
MIN_FREE = 3.0


def caps(model):
    return post("/api/show", {"model": model}).get("capabilities", [])


def gen(model, prompt, ctx, think, n):
    body = {"model": model, "prompt": prompt, "stream": False, "keep_alive": "5m",
            "options": {"num_ctx": ctx, "num_predict": n, "temperature": 0.2}}
    if think is not None:
        body["think"] = think
    t0 = time.time()
    r = post("/api/generate", body, timeout=1800)
    return r, time.time() - t0


def tps(count, dur_ns):
    return round(count / max(dur_ns / 1e9, 1e-9), 1)


def bench(model):
    think = False if "thinking" in caps(model) else None
    for ctx in CTXS:
        unload_all()
        try:
            r, wall = gen(model, PROMPT, ctx, think, 300)
            ps = [m for m in get("/api/ps")["models"] if m["name"].split(":")[0] == model.split(":")[0]]
            size = ps[0]["size"] if ps else 0
            vram = ps[0]["size_vram"] if ps else 0
            free_after_load = free_ram_gb()
            r2, wall2 = gen(model, LONG, ctx, think, 100) if ctx >= 16384 else (None, 0)
            res = {
                "model": model, "ctx": ctx, "load_s": round(r.get("load_duration", 0) / 1e9, 1),
                "gen_tps": tps(r.get("eval_count", 0), r.get("eval_duration", 1)),
                "gen_tokens": r.get("eval_count"),
                "long_prompt_tokens": r2.get("prompt_eval_count") if r2 else None,
                "long_prompt_tps": tps(r2.get("prompt_eval_count", 0), r2.get("prompt_eval_duration", 1)) if r2 else None,
                "long_gen_tps": tps(r2.get("eval_count", 0), r2.get("eval_duration", 1)) if r2 else None,
                "size_gb": round(size / 1e9, 1), "gpu_pct": round(100 * vram / size) if size else 0,
                "vram_used_mb": gpu_used_mb(), "free_ram_gb": min(free_after_load, free_ram_gb()),
                "sample": (r.get("response") or "")[:120],
            }
        except Exception as e:  # noqa: BLE001
            res = {"model": model, "ctx": ctx, "error": f"{type(e).__name__}: {e}"}
        print(json.dumps(res, ensure_ascii=False), flush=True)
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
        if "error" in res or res["free_ram_gb"] < MIN_FREE:
            print(json.dumps({"model": model, "stop": f"contesti superiori saltati (RAM libera {res.get('free_ram_gb')} GB)"}), flush=True)
            break
    unload_all()


if __name__ == "__main__":
    for m in sys.argv[1:]:
        bench(m)
