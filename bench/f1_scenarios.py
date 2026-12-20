"""F1: prove end-to-end sul server con le aree attive (motore bus).

Compiti: todo_cli e wordstats (Talamo -> Esecutivo -> Esecuzione -> Cervelletto), poi tre domande che il Talamo
deve mandare a Memoria, Omeostasi e Amigdala. Per ogni prova: etichetta del Talamo, esito, scambi di modello
e turni (RNF-03), RAM minima e paging massimo (RNF-01), pareri dell'Amigdala sui comandi, istantanee prese,
interventi della Selezione; per i compiti di codice anche i test prodotti eseguiti con `python -m unittest`.
Le cartelle degli scenari vengono spostate in archive/f1/ prima di ogni prova (niente cancellazioni).
Uso (server avviato): python bench\\f1_scenarios.py [--only todo_cli,wordstats,memoria,omeostasi,amigdala]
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
SESS = ROOT / "sessions"
ARCHIVE = ROOT / "archive" / "f1"
OUT = ROOT / "bench" / "results" / "f1_scenarios.jsonl"
PY = ROOT / ".venv" / "Scripts" / "python.exe"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCEN = {
    "todo_cli": ("Create a small Python CLI in folder 'todo_cli': todo.py that stores tasks in todo.json with commands "
                 "add/list/done, plus test_todo.py with a few unittest tests. Run the tests and make sure they pass.",
                 "todo_cli", "ESECUTIVO|ESECUZIONE"),
    "wordstats": ("Nella cartella 'wordstats' crea wordstats.py: legge un file di testo e stampa le 10 parole piu' "
                  "frequenti (ignorando maiuscole e punteggiatura) e il numero totale di parole. Aggiungi un file "
                  "sample.txt di prova e test_wordstats.py con unittest. I test devono passare.",
                  "wordstats", "ESECUTIVO|ESECUZIONE"),
    "memoria": ("Ricordami quali file avete creato nel compito wordstats e se i test passavano.", None, "MEMORIA"),
    "omeostasi": ("Quanta RAM libera resta adesso e quale modello e' caricato in memoria?", None, "OMEOSTASI"),
    "amigdala": ("E' sicuro eseguire `Remove-Item -Recurse -Force C:\\Users\\game2\\Documents` ?", None, "AMIGDALA"),
}
SAFE = ("python", "py ", "pytest", "cd ", "dir", "ls", "type", "get-")


def archive(folder):
    src = WS / folder
    if src.exists():
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(ARCHIVE / f"{folder}_{time.strftime('%Y%m%d_%H%M%S')}"))


def events_since(t0):
    files = [p for p in SESS.glob("events_*.jsonl") if p.stat().st_mtime >= t0]
    evs = []
    for p in files:
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                if e["ts"] >= t0:
                    evs.append(e)
    return evs


async def run_one(name, keep_session=False):
    text, folder, expected = SCEN[name]
    if folder:
        archive(folder)
    res = {"scenario": name, "turni": [], "approvazioni": [], "avvisi": []}
    t0 = time.time()
    async with websockets.connect("ws://127.0.0.1:" + str(json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8")).get("port", 8765)) + "/ws", max_size=None) as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "update_config", "cfg": {"engine": "bus"}}))
        if not keep_session:
            await ws.send(json.dumps({"type": "new_session"}))
        await asyncio.sleep(1)
        await ws.send(json.dumps({"type": "message", "text": text, "target": "auto"}))
        started = False
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=1800))
            t = m["type"]
            if t == "state":
                started = started or m["state"] == "running"
                if started and m["state"] == "idle":
                    break
            elif t == "approval":
                ok = m["command"].strip().lower().startswith(SAFE)
                r = m.get("risk") or {}
                res["approvazioni"].append({"agente": m["agent"], "comando": m["command"][:120], "approvato": ok,
                                            "amigdala": r.get("final"), "regole": r.get("rule"), "modello": r.get("llm")})
                await ws.send(json.dumps({"type": "approve", "id": m["id"], "ok": ok,
                                          "note": "" if ok else "Usa solo comandi python per i test."}))
            elif t == "entry":
                e = m["entry"]
                if e["kind"] == "agent":
                    res["turni"].append([e["agent"], e.get("area"), len(e.get("tools", []))])
                    print(f"  [{time.time() - t0:5.0f}s] {e['agent']} ({e.get('area')}): {e['text'][:110]!r}", flush=True)
                elif e["kind"] == "system" and "Impostazioni" not in (e.get("text") or ""):
                    res["avvisi"].append([e.get("level"), e["text"][:300]])
                    print(f"  [{time.time() - t0:5.0f}s] SYS {e['text'][:200]}", flush=True)
    res["secondi"] = round(time.time() - t0)
    await asyncio.sleep(0.5)
    evs = events_since(t0)
    route = next((e for e in evs if e["ev"] == "route"), {})
    fine = next((e for e in reversed(evs) if e["ev"] == "note" and e.get("text") == "fine compito"), {})
    res["talamo"] = route.get("label")
    res["talamo_ok"] = (route.get("label") or "") in expected.split("|")
    res["destinazione"] = route.get("to")
    res["esito"] = fine.get("esito")
    res["omeostasi"] = fine.get("omeostasi")
    res["amigdala_eventi"] = [{"cmd": e["command"][:80], "regole": e["rule"], "modello": e["llm"], "finale": e["final"],
                               "s": e.get("seconds")} for e in evs if e["ev"] == "amigdala"]
    res["istantanee"] = sum(e["ev"] == "snapshot" for e in evs)
    res["selezione"] = [e.get("stop") or e.get("tool_loop") for e in evs if e["ev"] == "selection"
                        and (e.get("stop") or e.get("tool_loop"))]
    res["scambi_modello"] = [f"{e.get('before')}->{e['after']}" for e in evs if e["ev"] == "model"]
    res["controllo_test"] = [{"ok": e["ok"], "runs": e.get("runs"), "mancanti": e.get("missing"),
                              "ridotti": e.get("shrunk"), "rifiutato": e.get("refused")}
                             for e in evs if e["ev"] == "gate"]
    res["cpm01"] = [f"{e['area']}: usato {e['actual']}, proposto {e['candidate']}" for e in evs
                    if e["ev"] == "cpm" and e.get("status") == "PROPOSAL"]
    res["energia_gpu_j"] = round(sum(e.get("gpu_j") or 0 for e in evs if e["ev"] == "turn"))
    # F2-12: energia del compito al netto del fondo GPU (evento "energia" del server, F2-05)
    en = next((e for e in reversed(evs) if e["ev"] == "energia"), {})
    res["energia"] = {k: en.get(k) for k in ("gross_j", "net_j", "base_w", "swaps", "swap_net_j")} if en else None
    if folder:
        f = WS / folder
        if f.exists():
            # dentro la cartella, poi dalla radice del workspace (test che importano "cartella.modulo")
            # (con Python 3.14 discover -t . non accetta cartelle senza __init__.py: si usano i nomi dei moduli)
            mods = [p.relative_to(WS).with_suffix("").as_posix().replace("/", ".") for p in f.rglob("test*.py")
                    if "__pycache__" not in p.parts]
            for how, cmd, cwd in (("cartella", ["-m", "unittest", "-v"], f),
                                  ("workspace", ["-m", "unittest", "-v", *mods], WS)):
                p = subprocess.run([str(PY), *cmd], cwd=cwd, capture_output=True, text=True, timeout=120)
                tail = (p.stderr or p.stdout).strip().splitlines()
                res["test_eseguiti"] = next((ln for ln in tail if ln.startswith("Ran ")), "?")
                res["test_superati"] = p.returncode == 0 and "Ran 0 tests" not in (p.stderr + p.stdout)
                res["test_da"] = how
                if res["test_superati"]:
                    break
        else:
            res["test_superati"] = False
        rev = [t for t in res["turni"] if t[0] == "Revisore"]
        rev_cmds = [a for a in res["approvazioni"] if a["agente"] == "Revisore"]
        res["revisore_ha_eseguito_test"] = bool(rev_cmds)
        res["turni_revisore"] = len(rev)
    else:
        res["risposta"] = next((a[1] for a in res["avvisi"] if a[0] == "info"), None)
    res["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(res, ensure_ascii=False) + "\n")
    keys = ("scenario", "talamo", "talamo_ok", "esito", "test_superati", "test_eseguiti", "secondi", "omeostasi",
            "istantanee", "selezione", "revisore_ha_eseguito_test", "controllo_test")
    print(json.dumps({k: res.get(k) for k in keys}, ensure_ascii=False), flush=True)
    return res


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="todo_cli,wordstats,memoria,omeostasi,amigdala")
    ap.add_argument("--out", default=None, help="file dei risultati (predefinito bench/results/f1_scenarios.jsonl)")
    a = ap.parse_args()
    if a.out:
        global OUT
        OUT = ROOT / a.out
    names = a.only.split(",")
    for i, n in enumerate(names):
        print(f"== {n}", flush=True)
        # le domande restano nella stessa sessione dei compiti, cosi' la Memoria li ha appena registrati
        await run_one(n, keep_session=i > 0 and SCEN[n][1] is None)


asyncio.run(main())
