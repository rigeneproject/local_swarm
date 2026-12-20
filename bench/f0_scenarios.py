"""F0-04: scenari todo_cli e wordstats con il motore classico e con il motore per aree, stesso server.

Per ogni prova: sposta la cartella dello scenario in archive/f0/ (il workspace riparte pulito), imposta il motore,
apre una sessione nuova, invia il compito come e2e.py (approva solo comandi python/lettura), poi esegue i test
prodotti con `python -m unittest` e registra l'esito in bench/results/f0_scenarios.jsonl.

Uso (server avviato): python bench\\f0_scenarios.py [--engines classic,bus] [--scenarios todo_cli,wordstats]
"""
import argparse
import asyncio
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"
ARCHIVE = ROOT / "archive" / "f0"
OUT = ROOT / "bench" / "results" / "f0_scenarios.jsonl"
PY = ROOT / ".venv" / "Scripts" / "python.exe"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TASKS = {
    "todo_cli": ("Create a small Python CLI in folder 'todo_cli': todo.py that stores tasks in todo.json with commands "
                 "add/list/done, plus test_todo.py with a few unittest tests. Run the tests and make sure they pass."),
    "wordstats": ("Nella cartella 'wordstats' crea wordstats.py: legge un file di testo e stampa le 10 parole piu' "
                  "frequenti (ignorando maiuscole e punteggiatura) e il numero totale di parole. Aggiungi un file "
                  "sample.txt di prova e test_wordstats.py con unittest. I test devono passare."),
}
SAFE = ("python", "py ", "pytest", "cd ", "dir", "ls", "type", "get-")


def archive(folder: str):
    src = WS / folder
    if src.exists():
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(ARCHIVE / f"{folder}_{time.strftime('%Y%m%d_%H%M%S')}"))


async def run_one(engine: str, scen: str) -> dict:
    archive(scen)
    res = {"engine": engine, "scenario": scen, "turni": [], "strumenti": 0, "approvazioni": [], "avvisi": []}
    t0 = time.time()
    min_free = 99.0
    async with websockets.connect("ws://127.0.0.1:" + str(json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8")).get("port", 8765)) + "/ws", max_size=None) as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "update_config", "cfg": {"engine": engine}}))
        await ws.send(json.dumps({"type": "new_session"}))
        await asyncio.sleep(1)
        await ws.send(json.dumps({"type": "message", "text": TASKS[scen], "target": "auto"}))
        started = False
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=1800))
            t = m["type"]
            if t == "stats":
                min_free = min(min_free, m["stats"]["ram_free_gb"])
            elif t == "state":
                started = started or m["state"] == "running"
                if started and m["state"] == "idle":
                    break
            elif t == "approval":
                ok = m["command"].strip().lower().startswith(SAFE)
                res["approvazioni"].append([m["agent"], m["command"][:120], ok])
                await ws.send(json.dumps({"type": "approve", "id": m["id"], "ok": ok,
                                          "note": "" if ok else "Usa solo comandi python per i test."}))
            elif t == "tool_call":
                res["strumenti"] += 1
            elif t == "entry":
                e = m["entry"]
                if e["kind"] == "agent":
                    res["turni"].append([e["agent"], e.get("area"), len(e.get("tools", [])), e["text"][:160]])
                    print(f"  [{time.time() - t0:5.0f}s] {e['agent']} ({e.get('area') or '-'}): {e['text'][:120]!r}", flush=True)
                elif e["kind"] == "system" and e.get("text") and "Impostazioni" not in e["text"]:
                    res["avvisi"].append([e.get("level"), e["text"][:200]])
                    print(f"  [{time.time() - t0:5.0f}s] SYS {e['text'][:160]}", flush=True)
    res["secondi"] = round(time.time() - t0)
    res["ram_minima_gb"] = min_free
    res["completato"] = any("complet" in a[1].lower() and a[0] == "ok" for a in res["avvisi"])
    folder = WS / scen
    if folder.exists():
        p = subprocess.run([str(PY), "-m", "unittest", "-v"], cwd=folder, capture_output=True, text=True, timeout=120)
        tail = (p.stderr or p.stdout).strip().splitlines()
        res["test_eseguiti"] = next((ln for ln in tail if ln.startswith("Ran ")), "?")
        res["test_superati"] = p.returncode == 0 and "Ran 0 tests" not in (p.stderr + p.stdout)
        res["file"] = sorted(x.name for x in folder.iterdir() if x.is_file())
    else:
        res["test_superati"], res["file"] = False, []
    res["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False) + "\n")
    print(json.dumps({k: res[k] for k in ("engine", "scenario", "completato", "test_superati", "test_eseguiti",
                                          "secondi", "strumenti", "ram_minima_gb") if k in res}, ensure_ascii=False), flush=True)
    return res


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engines", default="classic,bus")
    ap.add_argument("--scenarios", default="todo_cli,wordstats")
    a = ap.parse_args()
    for scen in a.scenarios.split(","):
        for eng in a.engines.split(","):
            print(f"== {eng} / {scen}", flush=True)
            await run_one(eng, scen)


asyncio.run(main())
