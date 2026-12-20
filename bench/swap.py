"""Simula turni alternati con prompt lungo (~6k token) e misura lo swap fra modelli."""
import json, time
from bench import post, get, gpu_used_mb, free_ram_gb, unload_all

LONG = ("Here is a code file to review:\n" + "\n".join(
    f"def func_{i}(x):\n    '''helper {i}'''\n    return x * {i} + {i % 7}\n" for i in range(400))
        + "\nSummarize in 3 bullet points what this file does.")

MODELS = [("qwen3-coder:30b", None), ("nemotron-3-nano:30b-a3b", False)]

unload_all()
for rnd in range(2):
    for model, think in MODELS:
        # scarica l'altro modello esplicitamente (strategia che useremo nello swarm)
        for m in get("/api/ps").get("models", []):
            if m["name"] != model:
                post("/api/generate", {"model": m["name"], "keep_alive": 0})
        body = {"model": model, "prompt": LONG, "stream": False, "keep_alive": "10m",
                "options": {"num_ctx": 16384, "num_predict": 200, "temperature": 0.2}}
        if think is not None:
            body["think"] = think
        t0 = time.time()
        r = post("/api/generate", body)
        print(json.dumps({
            "round": rnd, "model": model, "wall_s": round(time.time() - t0, 1),
            "load_s": round(r["load_duration"] / 1e9, 1),
            "prompt_tokens": r["prompt_eval_count"],
            "prompt_tps": round(r["prompt_eval_count"] / (r["prompt_eval_duration"] / 1e9), 1),
            "gen_tps": round(r["eval_count"] / (r["eval_duration"] / 1e9), 1),
            "vram_mb": gpu_used_mb(), "free_ram_gb": free_ram_gb()}), flush=True)
