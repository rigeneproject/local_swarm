"""Lotto di progetti di prova sulla cartella condivisa (F2-04), con il pilota che fa da Moderatore.

I semi stanno in bench/lotti/<lotto>/<progetto>/ (consegna in COMPITO.md, piu' eventuali file di partenza).
  semina   copia i semi nella cartella condivisa (workspace). Non sovrascrive: una cartella che esiste resta.
  avvia    mette i progetti nella coda del server (la stessa coda del pulsante "Metti in coda" dell'interfaccia),
           approva i comandi come Moderatore e alla fine scrive un record per progetto.

Regola di approvazione (piu' stretta del banco F1): si approva solo
  - il controllo dei test del server ("Controllo test"), che esegue unittest sul progetto;
  - un solo comando python (python ... oppure "cd <cartella>; python ..."), senza concatenazioni, redirezioni,
    sostituzioni o codice in linea (-c), con cartella di lavoro dentro il workspace e parere dell'Amigdala
    diverso da BLOCK.
Tutto il resto viene rifiutato con una nota per l'agente. Le approvazioni sono registrate una per una.

Per i progetti con test forniti il pilota confronta l'impronta dei file di test prima e dopo: il controllo dei
test del server si accorge di test cancellati o ridotti, non di asserzioni rese piu' deboli.

Uso (server avviato):  python bench\\lotto.py semina
                       python bench\\lotto.py avvia [--progetti a,b,c] [--out bench/results/lotto_l1.jsonl]
"""
import argparse
import asyncio
import hashlib
import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
WS = Path(CFG["workspace"]).resolve()
SESS = ROOT / "sessions"
OUTCOMES = ROOT / "memory" / "progetti.jsonl"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PYTHON = r"(?:python|py)(?:\.exe)?(?:\s+[^;|&<>`$(){}\r\n]*)?"
ONE_PYTHON = re.compile(rf"^{PYTHON}$", re.I)
CD_PYTHON = re.compile(rf"^cd\s+([\w.\\/\-]+)\s*;\s*({PYTHON})$", re.I)
# `cd x && python ...` scritto da un agente arriva qui gia' tradotto da tools.py per PowerShell 5.1
CD_IF_PYTHON = re.compile(rf"^cd\s+([\w.\\/\-]+)\s*;\s*if\s*\(\$\?\)\s*\{{\s*({PYTHON})\s*\}}$", re.I)
NOTE = ("Il Moderatore approva solo un comando python semplice nella cartella del progetto (es. python -m unittest "
        "con cwd=<cartella>), senza concatenazioni, redirezioni o -c.")


def inside(path: Path, root: Path) -> bool:
    try:
        p = path.resolve()
    except OSError:
        return False
    return p == root or root in p.parents


def decide(agent: str, command: str, cwd: str, risk: dict | None, ws: Path = WS) -> tuple[bool, str]:
    """(approvato, motivo). Funzione pura: e' la regola scritta nel docstring."""
    if (risk or {}).get("final") == "BLOCK":
        return False, "Amigdala: BLOCK"
    if agent == "Controllo test":
        return True, "controllo dei test del server"
    c = (command or "").strip()
    base = Path(cwd) if cwd else ws
    m = CD_PYTHON.match(c) or CD_IF_PYTHON.match(c)
    if m:
        base, c = (base / m.group(1)), m.group(2).strip()
    if not ONE_PYTHON.match(c):
        return False, "non e' un solo comando python"
    if re.search(r"(?:^|\s)-c(?:\s|$)", c):
        return False, "codice in linea (-c)"
    if not inside(base, ws):
        return False, "cartella di lavoro fuori dal workspace"
    return True, "comando python nel workspace"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_hashes(seeds: Path, names: list[str]) -> dict[str, dict[str, str]]:
    """Impronte dei file di test forniti con i semi (quelli che lo swarm non deve toccare)."""
    out = {}
    for n in names:
        files = sorted(p for p in (seeds / n).rglob("test*.py")) if (seeds / n).is_dir() else []
        if files:
            out[n] = {p.relative_to(seeds / n).as_posix(): sha(p) for p in files}
    return out


def semina(seeds: Path) -> list[str]:
    done = []
    for d in sorted(p for p in seeds.iterdir() if p.is_dir()):
        dst = WS / d.name
        if dst.exists():
            print(f"  {d.name}: esiste gia' nella cartella condivisa, lasciata com'e'")
            continue
        shutil.copytree(d, dst)
        done.append(d.name)
        print(f"  {d.name}: copiata ({sum(1 for _ in dst.rglob('*') if _.is_file())} file)")
    return done


def events_since(t0: float) -> list[dict]:
    evs = []
    for p in SESS.glob("events_*.jsonl"):
        if p.stat().st_mtime < t0:
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                if e["ts"] >= t0:
                    evs.append(e)
    return sorted(evs, key=lambda e: e["ts"])


def outside_reads(evs: list[dict]) -> list[str]:
    """Chiamate a strumenti con un percorso assoluto fuori dal workspace (es. verso le soluzioni di riferimento)."""
    out = []
    ws = str(WS).lower().replace("\\\\", "\\")
    for e in evs:
        if e["ev"] != "tool":
            continue
        args = (e.get("args") or "").replace("\\\\", "\\")
        # la lettera di unita' non deve seguire un'altra lettera: 'VX:\' dentro una stringa non e' un percorso
        for m in re.finditer(r"(?<![A-Za-z0-9])[A-Za-z]:\\[^'\",]*", args):
            if not m.group(0).lower().startswith(ws):
                out.append(f"{e.get('tool')}: {m.group(0)[:120]}")
    return out


def record(name: str, kind: str, out: dict, evs: list[dict], approvals: list[dict], hashes: dict) -> dict:
    tid = out.get("trace_id")
    te = [e for e in evs if e.get("trace_id") == tid] if tid else []
    route = next((e for e in te if e["ev"] == "route"), {})
    en = next((e for e in reversed(te) if e["ev"] == "energia"), {})
    turns = [e for e in te if e["ev"] == "turn"]
    gates = [e for e in te if e["ev"] == "gate"]
    t_ini, t_fin = (te[0]["ts"], te[-1]["ts"]) if te else (0, 0)
    mine = [a for a in approvals if t_ini - 1 <= a["ts"] <= t_fin + 1]
    rec = {"lotto": "l1", "progetto": name, "tipo": kind, "trace_id": tid, "esito": out.get("esito"),
           "verificato": out.get("verified"), "secondi": out.get("secondi"), "talamo": route.get("label"),
           "turni": [[t["agent"].split("/")[-1], t.get("model"), t.get("seconds"), t.get("tokens")] for t in turns],
           "n_turni": len(turns),
           "controlli_test": [{"ok": g["ok"], "runs": g.get("runs"), "mancanti": g.get("missing"),
                               "ridotti": g.get("shrunk")} for g in gates],
           "revisore_fatto_respinto": sum(1 for g in gates if not g["ok"]),
           "approvazioni": {"approvate": sum(a["ok"] for a in mine), "rifiutate": sum(not a["ok"] for a in mine),
                            "rifiuti": [f"{a['agent']}: {a['command'][:100]} ({a['why']})" for a in mine if not a["ok"]]},
           "selezione": [e.get("stop") or e.get("tool_loop") for e in te if e["ev"] == "selection"
                         and (e.get("stop") or e.get("tool_loop"))],
           "scambi_modello": sum(1 for e in te if e["ev"] == "model"),
           "energia_netta_j": en.get("net_j"), "energia_lorda_j": en.get("gross_j"),
           "cpm_verdetto": next((e.get("verified") for e in te if e["ev"] == "cpm_learn"), "assente"),
           "letture_fuori_workspace": outside_reads(te),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if name in hashes:
        now = {rel: (sha(WS / name / rel) if (WS / name / rel).is_file() else None) for rel in hashes[name]}
        rec["test_forniti_intatti"] = now == hashes[name]
    return rec


async def avvia(seeds: Path, names: list[str], out_path: Path, redo: bool):
    import websockets
    hashes = test_hashes(seeds, names)
    kinds = {n: ("test forniti" if n in hashes else "da zero") for n in names}
    approvals: list[dict] = []
    t0 = time.time()
    url = f"ws://127.0.0.1:{CFG.get('port', 8765)}/ws"
    async with websockets.connect(url, max_size=None) as ws:
        init = json.loads(await ws.recv())
        if init["cfg"].get("engine") != "bus":
            raise SystemExit("il lotto richiede il motore per aree (engine = bus)")
        if init["state"] != "idle" or init["projects"]["queue"] or init["projects"]["running"]:
            raise SystemExit("lo swarm sta gia' lavorando: aspetta o premi Stop")
        known = {p["name"]: p for p in init["projects"]["items"]}
        todo = []
        for n in names:
            p = known.get(n)
            if p is None or not p["has_brief"]:
                print(f"  {n}: non e' nella cartella condivisa o manca la consegna, saltato")
            elif p.get("last") and not redo:
                print(f"  {n}: ha gia' un esito ({p['last'].get('esito')}), saltato (usa --rifai per ripeterlo)")
            else:
                todo.append(n)
        if not todo:
            raise SystemExit("nessun progetto da avviare")
        print(f"Approvazione automatica dei comandi nel server: {init['cfg'].get('auto_approve_commands')} "
              "(il pilota approva solo comandi python semplici)", flush=True)
        await ws.send(json.dumps({"type": "new_session"}))
        await ws.send(json.dumps({"type": "queue_add", "names": todo}))
        print(f"In coda: {', '.join(todo)}", flush=True)
        started, current, finished = False, None, []
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=2400))
            t = m["type"]
            if t == "projects":
                run, queue = m.get("running"), m.get("queue") or []
                started = started or bool(run or queue)
                if run != current:
                    if current:
                        last = next((p.get("last") for p in m["items"] if p["name"] == current), None) or {}
                        finished.append(current)
                        print(f"[{time.time() - t0:5.0f}s] == fine {current}: esito {last.get('esito')}, "
                              f"verificato {last.get('verified')}, {last.get('secondi')} s "
                              f"({len(finished)}/{len(todo)})", flush=True)
                    if run:
                        print(f"[{time.time() - t0:5.0f}s] == inizio {run}", flush=True)
                    current = run
                if started and not run and not queue:
                    break
            elif t == "approval":
                ok, why = decide(m["agent"], m["command"], m.get("cwd") or "", m.get("risk"))
                approvals.append({"ts": time.time(), "agent": m["agent"], "command": m["command"], "cwd": m.get("cwd"),
                                  "ok": ok, "why": why, "amigdala": (m.get("risk") or {}).get("final")})
                await ws.send(json.dumps({"type": "approve", "id": m["id"], "ok": ok, "note": "" if ok else NOTE}))
                print(f"[{time.time() - t0:5.0f}s]    {'approvo' if ok else 'RIFIUTO'} {m['agent']}: "
                      f"{m['command'][:90]}" + ("" if ok else f"  ({why})"), flush=True)
            elif t == "entry":
                e = m["entry"]
                if e["kind"] == "agent":
                    print(f"[{time.time() - t0:5.0f}s]    {e['agent']}: {len(e.get('tools') or [])} strumenti, "
                          f"{(e.get('text') or '')[:90]!r}", flush=True)
                elif e["kind"] == "system" and e.get("level") in ("warn", "error"):
                    print(f"[{time.time() - t0:5.0f}s]    SISTEMA {e['text'][:160]}", flush=True)
            elif t == "busy":
                print(f"[{time.time() - t0:5.0f}s]    SERVER: {m.get('why')}", flush=True)
    await asyncio.sleep(1)
    evs = events_since(t0)
    outcomes = {}
    for line in OUTCOMES.read_text(encoding="utf-8").splitlines() if OUTCOMES.exists() else []:
        r = json.loads(line)
        if r.get("ts", 0) >= t0:
            outcomes[r["project"]] = r
    recs = [record(n, kinds[n], outcomes.get(n, {}), evs, approvals, hashes) for n in todo]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\n{'progetto':11s} {'tipo':13s} {'verificato':10s} {'turni':5s} {'s':>5s} {'respinti':8s} esito")
    for r in recs:
        print(f"{r['progetto']:11s} {r['tipo']:13s} {str(r['verificato']):10s} {r['n_turni']:<5d} "
              f"{str(r['secondi']):>5s} {r['revisore_fatto_respinto']:<8d} {r['esito']}"
              + ("" if r.get("test_forniti_intatti", True) else "  [TEST FORNITI MODIFICATI]")
              + (f"  [letture fuori workspace: {len(r['letture_fuori_workspace'])}]" if r["letture_fuori_workspace"] else ""))
    ok = sum(r["verificato"] is True for r in recs)
    print(f"\nVerificati dal controllo dei test: {ok} su {len(recs)}. Durata: {time.time() - t0:.0f} s. "
          f"Approvazioni: {sum(a['ok'] for a in approvals)} date, {sum(not a['ok'] for a in approvals)} rifiutate. "
          f"Record in {out_path.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("azione", choices=["semina", "avvia"])
    ap.add_argument("--lotto", default="l1")
    ap.add_argument("--progetti", default=None, help="nomi separati da virgola (predefinito: tutti i semi del lotto)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--rifai", action="store_true", help="ripete anche i progetti che hanno gia' un esito")
    a = ap.parse_args()
    seeds = ROOT / "bench" / "lotti" / a.lotto
    if a.azione == "semina":
        print(f"Semi da {seeds.relative_to(ROOT)} a {WS}")
        semina(seeds)
        return
    names = a.progetti.split(",") if a.progetti else sorted(p.name for p in seeds.iterdir() if p.is_dir())
    asyncio.run(avvia(seeds, names, ROOT / (a.out or f"bench/results/lotto_{a.lotto}.jsonl"), a.rifai))


if __name__ == "__main__":
    main()
