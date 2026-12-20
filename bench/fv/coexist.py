"""FV-08: convivenza in memoria di due modelli.

Per ogni coppia (A, B), con un watchdog che campiona la RAM ogni 0,25 s e scarica tutto se la
RAM disponibile scende sotto ABORT_GB:
1. scarica tutti i modelli e misura la RAM di partenza;
2. carica A, poi B (risposta breve, keep_alive lungo) e legge /api/ps: entrambi residenti?
   quanta parte in VRAM?
3. alterna 4 chiamate A, B, A, B: load_duration > 1 s vuol dire che il modello era stato scaricato;
4. confronta i token/s con quelli dello stesso modello caricato da solo.
Una coppia passa se entrambi i modelli restano residenti senza ricaricamenti e la RAM disponibile
non scende mai sotto PASS_GB (criterio del task FV-08).

Uso: python bench\\fv\\coexist.py [--pairs coder+q38,glm+q38,coder+glm]
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from common import _post, unload_all  # noqa: E402

MODELS = {"coder": "qwen3-coder:30b", "glm": "glm-4.7-flash:latest", "q38": "qwen3.8:27b"}
# contesto per modello: 32k come nelle batterie; per l'Amigdala (verdetti brevi) si prova anche 8k
CONFIGS = {
    "coder+q38": [("coder", 32768), ("q38", 32768)],
    "glm+q38": [("glm", 32768), ("q38", 32768)],
    "coder+glm": [("coder", 32768), ("glm", 32768)],
    "coder+q38@8k": [("coder", 32768), ("q38", 8192)],
    "glm+q38@8k": [("glm", 32768), ("q38", 8192)],
}
PASS_GB, ABORT_GB = 4.0, 2.0
OUT = HERE / "results" / "coexist_summary.jsonl"
PROMPT = "Scrivi in italiano tre frasi su come si organizza una cartella di progetto Python."


class Watchdog(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.min_gb, self.aborted, self._stop = 99.0, False, threading.Event()

    def run(self):
        while not self._stop.is_set():
            gb = psutil.virtual_memory().available / 1024 ** 3
            self.min_gb = min(self.min_gb, gb)
            if gb < ABORT_GB and not self.aborted:
                self.aborted = True
                unload_all()
            time.sleep(0.25)

    def stop(self):
        self._stop.set()


def avail():
    return round(psutil.virtual_memory().available / 1024 ** 3, 1)


def call(model, ctx, npred=120):
    body = {"model": model, "stream": False, "keep_alive": "30m",
            "messages": [{"role": "user", "content": PROMPT}],
            "options": {"num_ctx": ctx, "num_predict": npred, "temperature": 0.2}}
    if model.startswith(("qwen3.8", "glm")):
        body["think"] = False
    t0 = time.time()
    r = _post("/api/chat", body, timeout=900)
    ev = r.get("eval_count", 0)
    return {"wall_s": round(time.time() - t0, 1), "load_s": round(r.get("load_duration", 0) / 1e9, 1),
            "tok_s": round(ev / max(r.get("eval_duration", 1) / 1e9, 1e-9), 1)}


def ps():
    out = {}
    for m in _post_get("/api/ps").get("models", []):
        out[m["name"]] = {"gb": round(m["size"] / 1024 ** 3, 1), "vram_gb": round(m.get("size_vram", 0) / 1024 ** 3, 1)}
    return out


def _post_get(path):
    import urllib.request
    with urllib.request.urlopen("http://127.0.0.1:11434" + path, timeout=30) as r:
        return json.loads(r.read())


def run_pair(name, alone):
    (a, ca), (b, cb) = CONFIGS[name]
    ma, mb = MODELS[a], MODELS[b]
    unload_all()
    time.sleep(3)
    res = {"coppia": name, "ram_partenza_gb": avail()}
    wd = Watchdog()
    wd.start()
    try:
        res["carico_A"] = call(ma, ca)
        res["dopo_A"] = {"ram_gb": avail(), "ps": ps()}
        if wd.aborted:
            raise RuntimeError("watchdog")
        res["carico_B"] = call(mb, cb)
        res["dopo_B"] = {"ram_gb": avail(), "ps": ps()}
        both = ma in res["dopo_B"]["ps"] and mb in res["dopo_B"]["ps"]
        res["entrambi_residenti"] = both
        seq = []
        for m, c in ((ma, ca), (mb, cb), (ma, ca), (mb, cb)):
            if wd.aborted:
                raise RuntimeError("watchdog")
            r = call(m, c)
            seq.append(dict(r, modello=m))
        res["alternanza"] = seq
        res["ricaricamenti"] = sum(1 for r in seq if r["load_s"] > 1.0)
        res["tok_s_insieme"] = {m: max(r["tok_s"] for r in seq if r["modello"] == m) for m in (ma, mb)}
        res["tok_s_da_solo"] = {ma: alone.get((ma, ca)), mb: alone.get((mb, cb))}
    except Exception as e:  # noqa: BLE001
        res["errore"] = f"{type(e).__name__}: {e}"
    finally:
        wd.stop()
        unload_all()
    res["ram_minima_gb"] = round(wd.min_gb, 1)
    res["watchdog_intervenuto"] = wd.aborted
    res["superata"] = (not wd.aborted and "errore" not in res and res.get("entrambi_residenti", False)
                       and res.get("ricaricamenti", 99) == 0 and wd.min_gb >= PASS_GB)
    return res


def measure_alone(keys):
    alone = {}
    for m, c in sorted(set(keys)):
        unload_all()
        time.sleep(3)
        call(m, c)
        alone[(m, c)] = call(m, c)["tok_s"]
        unload_all()
    return alone


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="coder+q38,glm+q38,coder+glm")
    names = ap.parse_args().pairs.split(",")
    keys = [(MODELS[k], c) for n in names for k, c in CONFIGS[n]]
    print("RAM disponibile all'avvio:", avail(), "GB", flush=True)
    alone = measure_alone(keys)
    print("tok/s da soli:", {f"{m}@{c}": v for (m, c), v in alone.items()}, flush=True)
    for n in names:
        r = run_pair(n, alone)
        r["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(json.dumps({k: r.get(k) for k in ("coppia", "superata", "entrambi_residenti", "ricaricamenti",
                                                "ram_minima_gb", "watchdog_intervenuto", "errore", "tok_s_insieme",
                                                "tok_s_da_solo")}, ensure_ascii=False), flush=True)
        if r.get("dopo_B"):
            print("   ps dopo B:", r["dopo_B"]["ps"], "RAM", r["dopo_B"]["ram_gb"], flush=True)


if __name__ == "__main__":
    main()
