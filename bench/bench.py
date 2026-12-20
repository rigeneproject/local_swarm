"""Benchmark Ollama models: load time, prompt/gen speed, VRAM/RAM split.
Uso: python bench.py <model> <num_ctx> [num_ctx ...]
Solo stdlib, cosi' gira anche senza venv."""
import json, subprocess, sys, time, urllib.request

HOST = "http://127.0.0.1:11434"
PROMPT = ("Write a Python function that parses a CSV file of orders (id, customer, amount, date) "
          "and returns total amount per customer per month. Include type hints and a short docstring.")


def post(path, body, timeout=900):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get(path):
    with urllib.request.urlopen(HOST + path, timeout=30) as r:
        return json.loads(r.read())


def gpu_used_mb():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.strip()
    return int(out.splitlines()[0])


def free_ram_gb():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                         capture_output=True, text=True).stdout.strip()
    return round(int(out) / 1024 / 1024, 1)


def unload_all():
    for m in get("/api/ps").get("models", []):
        post("/api/generate", {"model": m["name"], "keep_alive": 0})
    time.sleep(3)


def run(model, ctx, think=None):
    body = {"model": model, "prompt": PROMPT, "stream": False, "keep_alive": "5m",
            "options": {"num_ctx": ctx, "num_predict": 400, "temperature": 0.2}}
    if think is not None:
        body["think"] = think
    t0 = time.time()
    r = post("/api/generate", body)
    wall = time.time() - t0
    ps = [m for m in get("/api/ps")["models"] if m["name"].startswith(model.split(":")[0])]
    size = ps[0]["size"] if ps else 0
    vram = ps[0]["size_vram"] if ps else 0
    res = {
        "model": model, "ctx": ctx, "wall_s": round(wall, 1),
        "load_s": round(r.get("load_duration", 0) / 1e9, 1),
        "prompt_tps": round(r.get("prompt_eval_count", 0) / max(r.get("prompt_eval_duration", 1) / 1e9, 1e-9), 1),
        "gen_tps": round(r.get("eval_count", 0) / max(r.get("eval_duration", 1) / 1e9, 1e-9), 1),
        "gen_tokens": r.get("eval_count"),
        "size_gb": round(size / 1e9, 1), "gpu_pct": round(100 * vram / size) if size else 0,
        "nvsmi_used_mb": gpu_used_mb(), "free_ram_gb": free_ram_gb(),
    }
    print(json.dumps(res), flush=True)
    return res


if __name__ == "__main__":
    model = sys.argv[1]
    for c in sys.argv[2:]:
        unload_all()
        run(model, int(c), think=False if "nemotron" in model else None)
