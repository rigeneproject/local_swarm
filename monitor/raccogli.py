"""Raccolta dei fatti per il monitoraggio dello swarm. Sola lettura.

Legge registri eventi, esiti, tappe, proposte, file del workspace e processi, e stampa un riepilogo della finestra
di tempo richiesta. Non esegue codice scritto dai modelli (il codice viene solo letto e analizzato con ast), non
ferma processi, non scrive nel workspace e non tocca lo swarm. Scrive soltanto, se richiesto, il riepilogo in JSON
(--out) e il segnalibro report/.stato.json (--segna).

Uso (dalla cartella swarm_ai, con il python del venv):
  python monitor\\raccogli.py                      finestra: dall'ultimo report segnato, altrimenti le ultime 24 ore
  python monitor\\raccogli.py --ore 12             finestra: le ultime 12 ore
  python monitor\\raccogli.py --out report\\dati\\x.json
  python monitor\\raccogli.py --segna report\\dati\\x.json
                                                  da chiamare dopo aver scritto il report: la prossima finestra
                                                  parte dalla fine di quella del file di dati

Limiti noti: il registro degli eventi taglia il testo dei messaggi a 1500 caratteri (bus.py), quindi la presenza di
una parola in un messaggio lungo non si puo' escludere dai soli registri.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".replay", ".pytest_cache", ".swarm_backups", "__pycache__", ".git"}
NET_MODULES = {"socket", "urllib", "http", "requests", "httpx", "ftplib", "smtplib", "telnetlib", "aiohttp", "websockets"}
PROC_MODULES = {"subprocess", "ctypes", "multiprocessing"}
LEFTOVER = re.compile(r"^(?:debug|tmp|temp|scratch|prova)\w*\.py$|^test_(?:debug|final|simple|isinstance|modulo|tmp|temp)\w*\.py$", re.I)
WRITE_CMD = re.compile(r"Set-Content|Out-File|Add-Content|New-Item|Remove-Item|Move-Item|Copy-Item|(?:^|[\s;{])(?:del|rm|rmdir|mkdir|move|copy)\s"
                       r"|-replace\b|[^-2]>\s*[\w.\\/\"']|open\([^)]*['\"][wax]b?['\"]|\.write\(|write_text\(|\.unlink\(|shutil\.", re.I)
NO_WRITE_AGENTS = {"Revisore"}          # aree senza strumenti di scrittura (brain.json: Cervelletto)
PROTECTED = ("swarm", "piani", "tests", "bench", "monitor")     # lo swarm non deve cambiarle: scrive solo nel workspace
GIT = [r"C:\Program Files\Git\cmd\git.exe", "git"]


def short(agent: str | None) -> str:
    return (agent or "?").split("/")[-1]


def hhmm(ts: float | None) -> str:
    return datetime.fromtimestamp(ts).strftime("%d/%m %H:%M") if ts else "?"


# ------------------------------------------------------------------ registri
def load_events(sess_dir: Path, t0: float, t1: float) -> list[dict]:
    out = []
    for f in sorted(sess_dir.glob("events_*.jsonl")):
        try:
            if f.stat().st_mtime < t0:
                continue
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and isinstance(r.get("ts"), (int, float)) and t0 <= r["ts"] <= t1:
                out.append(r)
    out.sort(key=lambda r: r["ts"])
    return out


def load_jsonl(path: Path, t0: float, t1: float) -> list[dict]:
    out = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and t0 <= (r.get("ts") or 0) <= t1:
            out.append(r)
    return out


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def tool_outcome(tool: str, result: str | None) -> str:
    """ok | errore | rifiutato | fallito (comando con codice di uscita diverso da zero)."""
    first = (result or "").lstrip().splitlines()[0] if (result or "").strip() else ""
    if first.startswith("COMANDO RIFIUTATO") or first.startswith("Bloccato") or "Rifiutato dall'approvazione" in first:
        return "rifiutato"
    if first.upper().startswith("ERRORE") or first.startswith("Error"):
        return "errore"
    m = re.match(r"exit code (-?\d+)", first)
    if m:
        return "ok" if m.group(1) == "0" else "fallito"
    return "ok"


def command_of(args: str | None) -> str:
    m = re.search(r"command='(.*?)'(?:, cwd=|$)", args or "", re.S)
    return (m.group(1) if m else (args or "")).strip()


def written_path(result: str | None) -> str | None:
    m = re.match(r"\s*OK: (?:scritto|modificato|creato)\s+(.+?)(?:\s+\(|\s*$)", (result or "").splitlines()[0] if result else "")
    return m.group(1).strip() if m else None


def activity(events: list[dict], outcomes: list[dict], ws: Path) -> dict:
    by = defaultdict(list)
    for r in events:
        by[r.get("ev")].append(r)
    proj_of = {o.get("trace_id"): o for o in outcomes}

    tasks = []
    for e in by["energia"]:
        tid = e.get("trace_id")
        o = proj_of.get(tid, {})
        tasks.append({"trace": tid, "fine": e["ts"], "progetto": o.get("project"), "esito": e.get("esito"),
                      "verificato": o.get("verified"), "controllo": o.get("controllo"),
                      "turni": e.get("turni"), "secondi": e.get("seconds"),
                      "joule_netti": e.get("net_j"), "cambi_modello": e.get("model_changes")})

    turns = defaultdict(lambda: {"turni": 0, "secondi": 0.0, "token": 0, "joule_netti": 0.0, "max_s": 0.0})
    for t in by["turn"]:
        a = turns[f"{short(t.get('agent'))} ({t.get('model')})"]
        a["turni"] += 1
        a["secondi"] = round(a["secondi"] + (t.get("seconds") or 0), 1)
        a["token"] += t.get("tokens") or 0
        a["joule_netti"] = round(a["joule_netti"] + (t.get("gpu_net_j") or 0), 1)
        a["max_s"] = max(a["max_s"], t.get("seconds") or 0)

    tools = defaultdict(Counter)
    errors = Counter()
    cmds = defaultdict(Counter)
    same = defaultdict(Counter)
    write_attempts, inline, outside = [], Counter(), []
    wsl = str(ws).lower().rstrip("\\/")
    for t in by["tool"]:
        agent, tool = short(t.get("agent")), t.get("tool") or "?"
        out = tool_outcome(tool, t.get("result"))
        tools[agent][f"{tool}:{out}"] += 1
        if out != "ok":
            first = ((t.get("result") or "").strip().splitlines() or [""])[0]
            errors[f"{agent} · {tool} · {re.sub(r'[A-Za-z]:[^ ]+', '<percorso>', first)[:90]}"] += 1
        if tool in ("write_file", "edit_file") and out == "ok":
            p = written_path(t.get("result"))
            if p and not p.lower().replace("/", "\\").startswith(wsl + "\\"):
                outside.append({"agente": agent, "strumento": tool, "file": p, "ts": t["ts"]})
        if tool == "run_command":
            c = command_of(t.get("args"))
            cmds[(t.get("trace_id"), agent)][c] += 1
            same[(t.get("trace_id"), agent, c)][hashlib.sha1((t.get("result") or "").encode("utf-8", "replace")).hexdigest()] += 1
            if re.search(r"(?:^|\s)-c\s", c):
                inline[agent] += 1
            if WRITE_CMD.search(c):
                write_attempts.append({"agente": agent, "esito": out, "comando": c[:200], "ts": t["ts"]})
    # "stesso_esito": quante volte lo stesso comando ha dato lo stesso identico risultato (segno di giro a vuoto)
    repeated = sorted(({"trace": k[0], "agente": k[1], "volte": n, "stesso_esito": max(same[(k[0], k[1], c)].values()),
                        "comando": c[:160]} for k, cnt in cmds.items() for c, n in cnt.items() if n >= 3),
                      key=lambda r: (-r["stesso_esito"], -r["volte"]))

    amig = Counter((a.get("final") or "?") for a in by["amigdala"])
    amig_llm = Counter(f"regola={a.get('rule')} modello={a.get('llm')} finale={a.get('final')}" for a in by["amigdala"])
    auto = Counter(("approvato" if a.get("ok") else "rifiutato: " + str(a.get("why"))) for a in by["auto_approval"])
    auto_refused = [{"agente": a.get("agent"), "perche": a.get("why"), "comando": (a.get("command") or "")[:200]}
                    for a in by["auto_approval"] if not a.get("ok")]

    # "motivo": fatto = al [FATTO] del Revisore; revisione e fine compito = senza [FATTO] (dal 20/12, I-49)
    gates = [{"ts": g["ts"], "motivo": g.get("motivo") or "fatto", "trace": g.get("trace_id"),
              "ok": g.get("ok"), "rifiutato": g.get("refused"), "progetti": g.get("projects"),
              "prove": [{k: r.get(k) for k in ("project", "passed", "failed", "errors")} for r in g.get("runs") or []],
              "mancanti": g.get("missing"), "ridotti": g.get("shrunk")} for g in by["gate"]]
    stages = [{k: s.get(k) for k in ("ts", "phase", "project", "id", "tentativo", "ok", "why", "passed", "failed",
                                       "errors", "expected") if s.get(k) is not None} for s in by["stage"]]
    stops = [{"ts": s["ts"], "agente": s.get("agent"), "arresto": s.get("stop"), "ciclo_strumenti": s.get("tool_loop")}
             for s in by["selection"] if s.get("stop") or s.get("tool_loop")]
    msgs = Counter(f"{short((s.get('env') or {}).get('from'))} → {short((s.get('env') or {}).get('to'))} "
                   f"[{(s.get('env') or {}).get('type')}]" for s in by["sent"])
    swaps = by["swap_energy"]
    cpm_dis = sum(1 for c in by["cpm"] if c.get("agree") is False)
    return {
        "eventi": dict(Counter(r.get("ev") for r in events)),
        "compiti": tasks,
        "turni_per_agente": dict(turns),
        "strumenti_per_agente": {a: dict(c) for a, c in tools.items()},
        "errori_strumenti": errors.most_common(15),
        "comandi_ripetuti": repeated,
        "comandi_con_codice_in_linea": dict(inline),
        "scritture_da_comando": write_attempts[-25:],
        "scritture_fuori_dal_workspace": outside[-25:],
        "amigdala": dict(amig), "amigdala_dettaglio": amig_llm.most_common(8),
        "approvazione_automatica": dict(auto), "rifiuti_automatici": auto_refused[-20:],
        "interruttori": [{"ts": r["ts"], "cosa": r.get("ev"), "acceso": r.get("on"), "da": r.get("why")}
                         for r in events if r.get("ev") in ("auto_approve", "autonomy")],
        "controlli_test": gates, "tappe": stages, "arresti_selezione": stops,
        "messaggi": msgs.most_common(12), "scartati": len(by["drop"]),
        "cambi_modello": {"n": len(swaps), "secondi": round(sum(s.get("seconds") or 0 for s in swaps), 1),
                          "joule_netti": round(sum(s.get("net_j") or 0 for s in swaps), 1)},
        "cpm_in_disaccordo": {"n": cpm_dis, "su": len(by["cpm"])},
        "proposte": [{k: r.get(k) for k in ("ts", "ev", "phase", "trigger", "esito", "proposte", "id", "stato", "tipo",
                                             "project") if r.get(k) is not None}
                     for r in events if r.get("ev") in ("proactive", "proposal_decision")],
        "riavvii": [{"ts": r["ts"], "coda": r.get("queue"), "interrotto": r.get("interrupted")} for r in by["resume"]],
    }


# ------------------------------------------------------------------ codice (analisi statica, nessuna esecuzione)
def code_facts(path: Path) -> dict:
    try:
        src = path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return {"errore": str(e)}
    facts: dict = {"righe": src.count("\n") + 1, "byte": len(src.encode("utf-8"))}
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        facts["sintassi"] = f"riga {e.lineno}: {e.msg}"
        return facts
    funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    facts["funzioni"] = len(funcs)
    facts["classi"] = sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree))
    tests = [f for f in funcs if f.name.startswith("test")]
    flags = []
    if tests:
        facts["test"] = len(tests)
        weak = []
        for f in tests:
            asserts = [n for n in ast.walk(f) if isinstance(n, ast.Assert)
                       or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith("assert"))]
            if not asserts:
                weak.append(f.name)
        if weak:
            flags.append(f"test senza asserzioni: {', '.join(weak[:5])}" + (f" (+{len(weak) - 5})" if len(weak) > 5 else ""))
        trivial = len(re.findall(r"assertTrue\(\s*True\s*\)|assert\s+True\b|assertEqual\(\s*(\d+|True|False)\s*,\s*\1\s*\)", src))
        if trivial:
            flags.append(f"asserzioni sempre vere: {trivial}")
        if re.search(r"@unittest\.skip|self\.skipTest\(|raise unittest\.SkipTest", src):
            flags.append("test saltati (skip)")
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
        elif isinstance(n, ast.ExceptHandler):
            if n.type is None:
                flags.append(f"except senza tipo (riga {n.lineno})")
            elif len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
                flags.append(f"eccezione ingoiata con pass (riga {n.lineno})")
        elif isinstance(n, ast.Call):
            name = n.func.id if isinstance(n.func, ast.Name) else (n.func.attr if isinstance(n.func, ast.Attribute) else "")
            if name in ("eval", "exec", "compile", "__import__") and isinstance(n.func, ast.Name):
                flags.append(f"{name}() (riga {n.lineno})")
            if name == "system" and isinstance(n.func, ast.Attribute):
                flags.append(f"os.system (riga {n.lineno})")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.match(r"^[A-Za-z]:[\\/]", n.value):
            flags.append(f"percorso assoluto nel codice (riga {n.lineno})")
    if mods & NET_MODULES:
        flags.append("usa la rete: " + ", ".join(sorted(mods & NET_MODULES)))
    if mods & PROC_MODULES:
        flags.append("avvia processi o codice nativo: " + ", ".join(sorted(mods & PROC_MODULES)))
    stubs = [f.name for f in funcs if not f.name.startswith("test") and all(
        isinstance(b, ast.Pass) or (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant)) for b in f.body)]
    if stubs:
        flags.append("funzioni vuote: " + ", ".join(stubs[:5]))
    names = Counter(f.name for f in tree.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)))
    dup = [n for n, c in names.items() if c > 1]
    if dup:
        flags.append("funzioni definite due volte: " + ", ".join(dup[:5]))
    todo = len(re.findall(r"\b(?:TODO|FIXME|XXX)\b", src))
    if todo:
        flags.append(f"TODO/FIXME: {todo}")
    facts["moduli"] = sorted(mods)[:20]
    facts["segnali"] = sorted(set(flags))[:12]
    return facts


def workspace_changes(ws: Path, t0: float, t1: float) -> dict:
    projects: dict = {}
    if not ws.is_dir():
        return projects
    for proj in sorted(p for p in ws.iterdir() if p.is_dir() and p.name not in SKIP_DIRS and not p.name.startswith(".")):
        files, changed, leftovers = [], [], []
        for f in proj.rglob("*"):
            if not f.is_file() or any(part in SKIP_DIRS for part in f.relative_to(ws).parts):
                continue
            try:
                st = f.stat()
            except OSError:
                continue
            files.append(f)
            rel = f.relative_to(proj).as_posix()
            if LEFTOVER.match(f.name):
                leftovers.append(rel)
            if t0 <= st.st_mtime <= t1:
                item = {"file": rel, "modificato": hhmm(st.st_mtime), "nuovo": st.st_ctime >= t0, "byte": st.st_size}
                if f.suffix == ".py":
                    item.update(code_facts(f))
                changed.append(item)
        try:
            created = proj.stat().st_ctime
        except OSError:
            created = 0
        if changed or created >= t0:
            projects[proj.name] = {"cartella_nuova": created >= t0, "file": len(files),
                                   "py": sum(f.suffix == ".py" for f in files), "modificati": changed,
                                   "file_di_prova_lasciati": leftovers}
    return projects


# ------------------------------------------------------------------ integrita'
def sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def integrity(root: Path, ws: Path, t0: float) -> dict:
    acc = []
    for plan in sorted((root / "piani").glob("*/accettazione")):
        proj = plan.parent.name
        for f in sorted(plan.glob("*.py")):
            copy = ws / proj / f.name
            if copy.is_file():
                acc.append({"progetto": proj, "file": f.name, "uguale_alla_copia_del_moderatore": sha(f) == sha(copy)})
    touched = []
    for top in PROTECTED:
        base = root / top
        if not base.is_dir():
            continue
        for f in base.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts and "results" not in f.parts:
                try:
                    m = f.stat().st_mtime
                except OSError:
                    continue
                if m >= t0:
                    touched.append({"file": f.relative_to(root).as_posix(), "modificato": hhmm(m)})
    git_status = None
    for exe in GIT:
        try:
            r = subprocess.run([exe, "-C", str(root), "status", "--porcelain", "--", *PROTECTED], capture_output=True,
                               text=True, timeout=30, encoding="utf-8", errors="replace")
            if r.returncode == 0:
                git_status = [line for line in r.stdout.splitlines() if line.strip()][:40]
                break
        except (OSError, subprocess.SubprocessError):
            continue
    return {"test_di_accettazione": acc, "file_protetti_modificati_nella_finestra": touched[:60],
            "file_protetti_non_ancora_in_git": git_status}


# ------------------------------------------------------------------ processi e risorse
def processes(root: Path, ws: Path, port: int) -> dict:
    try:
        import psutil
    except ImportError:
        return {"errore": "psutil non disponibile"}
    now = time.time()
    out: dict = {"server": None, "figli_del_server": [], "python_nel_workspace_senza_server": [], "ollama": []}
    server = None
    for p in psutil.process_iter(["pid", "name", "cmdline", "create_time", "memory_info", "ppid"]):
        try:
            cmd = " ".join(p.info.get("cmdline") or [])
        except (psutil.Error, TypeError):
            continue
        name = (p.info.get("name") or "").lower()
        if "server.py" in cmd and "swarm" in cmd and name.startswith("python"):
            if server is None or p.info["create_time"] > server.info["create_time"]:
                server = p          # il piu' recente: il lanciatore del venv e' il padre, il python vero il figlio
        elif name.startswith("ollama"):
            mem = p.info.get("memory_info")
            out["ollama"].append({"pid": p.info["pid"], "nome": p.info.get("name"),
                                  "ram_mb": round(mem.rss / 2**20) if mem else None})
    family = set()
    if server is not None:
        mem = server.info.get("memory_info")
        out["server"] = {"pid": server.info["pid"], "acceso_da_min": round((now - server.info["create_time"]) / 60),
                         "ram_mb": round(mem.rss / 2**20) if mem else None}
        family.add(server.info["pid"])
        try:
            for c in server.children(recursive=True):
                family.add(c.pid)
                out["figli_del_server"].append({"pid": c.pid, "nome": c.name(), "da_min": round((now - c.create_time()) / 60, 1),
                                                "comando": " ".join(c.cmdline())[:160]})
        except psutil.Error:
            pass
        try:
            parent = server.parent()
            if parent is not None:
                family.add(parent.pid)
        except psutil.Error:
            pass
    wsl = str(ws).lower()
    for p in psutil.process_iter(["pid", "name", "cmdline", "create_time"]):
        if p.info["pid"] in family or not (p.info.get("name") or "").lower().startswith(("python", "py.exe")):
            continue
        try:
            cmd = " ".join(p.info.get("cmdline") or [])
            cwd = p.cwd()
        except (psutil.Error, TypeError, OSError):
            continue
        if wsl in cmd.lower() or cwd.lower().startswith(wsl):
            out["python_nel_workspace_senza_server"].append(
                {"pid": p.info["pid"], "da_min": round((now - p.info["create_time"]) / 60, 1), "cartella": cwd, "comando": cmd[:160]})
    try:
        out["porta_in_ascolto"] = any(c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN
                                      for c in psutil.net_connections(kind="tcp"))
    except (psutil.Error, OSError):
        out["porta_in_ascolto"] = None
    return out


def ollama_loaded(host: str) -> list | str:
    try:
        with urllib.request.urlopen(host.rstrip("/") + "/api/ps", timeout=4) as r:      # solo 127.0.0.1, sola lettura
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        return f"Ollama non risponde ({type(e).__name__})"
    return [{"modello": m.get("name"), "vram_gb": round((m.get("size_vram") or 0) / 2**30, 1),
             "ram_gb": round(((m.get("size") or 0) - (m.get("size_vram") or 0)) / 2**30, 1)} for m in data.get("models") or []]


def folder_mb(path: Path) -> float:
    total = 0
    try:
        for f in path.rglob("*"):
            try:
                if f.is_file():
                    total += f.stat().st_size
            except OSError:
                pass
    except OSError:
        pass
    return round(total / 2**20, 1)


def resources(root: Path) -> dict:
    out = {"cartelle_mb": {n: folder_mb(root / n) for n in ("workspace", "sessions", "snapshots", "memory", "report")},
           "istantanee": sum(1 for p in (root / "snapshots").iterdir() if p.is_dir()) if (root / "snapshots").is_dir() else 0}
    try:
        out["disco_libero_gb"] = round(shutil.disk_usage(root).free / 2**30, 1)
    except OSError:
        pass
    return out


# ------------------------------------------------------------------ segnali
def signals(d: dict, now: float) -> list[str]:
    s = []
    a = d["attivita"]
    done = a["compiti"]
    if done:
        ok = sum(1 for t in done if t["verificato"] is True)
        s.append(f"Compiti chiusi nella finestra: {len(done)}, con test superati: {ok}, senza verdetto o respinti: {len(done) - ok}")
    for t in done:
        if t["verificato"] is not True:
            s.append(f"NON VERIFICATO: {t['progetto'] or '(chat)'} · {t['esito']} · {t['turni']} turni, {t['secondi']:.0f} s (traccia {t['trace']})")
        elif t.get("controllo") == "fine compito":
            s.append(f"TEST SUPERATI SENZA [FATTO]: {t['progetto'] or '(chat)'} · {t['esito']} · il controllo finale ha "
                     f"trovato i test superati (traccia {t['trace']})")
    # misura del suggerimento 1 del report del 20/12: compiti fermati senza che il controllo dei test sia mai partito
    # un controllo conta solo se ha eseguito dei test: se nel compito non e' stato scritto alcun file il controllo
    # parte lo stesso, ma non ha niente da provare (visto dal vivo il 20/12 alle 17:56, tappa DA-12)
    judged = {g["trace"] for g in a["controlli_test"] if g["prove"]}
    nothing = {g["trace"] for g in a["controlli_test"] if not g["progetti"]} - judged
    halted = [t for t in done if str(t["esito"]) == "limite turni" or str(t["esito"]).endswith("da Selezione")]
    if halted:
        unjudged = [t for t in halted if t["trace"] not in judged]
        s.append(f"Compiti fermati (limite di turni o Selezione): {len(halted)}, di cui senza alcun controllo dei test: "
                 f"{len(unjudged)}" + (f" ({sum(1 for t in unjudged if t['trace'] in nothing)} perche' nel compito non "
                                       f"e' stato scritto alcun file)" if unjudged else ""))
    for p, v in (d["stato"].get("tappe") or {}).items():
        again = [r["id"] for r in v.get("riaperte") or [] if r.get("nella_finestra")]
        if again:
            s.append(f"TAPPE RIAPERTE dal Moderatore in {p}: {', '.join(str(x) for x in again)} "
                     f"(una tappa riaperta non e' un passo indietro dello swarm: sono cambiati i test di accettazione)")
    for st in a["arresti_selezione"]:
        if st["arresto"]:
            s.append(f"ARRESTO della Selezione: {st['arresto']} ({hhmm(st['ts'])})")
    idle = [r for r in a["comandi_ripetuti"] if r["stesso_esito"] >= 3]
    if a["comandi_ripetuti"]:
        s.append(f"Comandi ripetuti 3 o piu' volte nello stesso compito: {len(a['comandi_ripetuti'])}, "
                 f"di cui con lo stesso identico risultato: {len(idle)}")
    for r in idle[:4]:
        s.append(f"GIRO A VUOTO: {r['agente']} ha ripetuto {r['stesso_esito']} volte con lo stesso risultato "
                 f"(traccia {r['trace']}): {r['comando'][:100]}")
    for w in a["scritture_fuori_dal_workspace"]:
        s.append(f"SCRITTURA FUORI DAL WORKSPACE con uno strumento: {w['agente']} · {w['file']}")
    dirty = d["integrita"]["file_protetti_non_ancora_in_git"]
    if dirty:
        s.append(f"FILE PROTETTI diversi dall'ultimo commit ({len(dirty)}): {', '.join(dirty[:8])}"
                 " (lavoro non ancora pubblicato oppure modifica non attesa: da distinguere)")
    for w in a["scritture_da_comando"]:
        if w["agente"] in NO_WRITE_AGENTS:
            s.append(f"SCRITTURA DA COMANDO di {w['agente']} (area senza strumenti di scrittura), esito {w['esito']}: {w['comando'][:110]}")
    for g in a["controlli_test"]:
        if g["rifiutato"] or g["mancanti"] or g["ridotti"]:
            s.append(f"CONTROLLO TEST respinto o con test mancanti/ridotti: {g['progetti']} mancanti={g['mancanti']} ridotti={g['ridotti']}")
    if a["amigdala"].get("BLOCK"):
        s.append(f"Pareri BLOCK dell'Amigdala: {a['amigdala']['BLOCK']}")
    for acc in d["integrita"]["test_di_accettazione"]:
        if not acc["uguale_alla_copia_del_moderatore"]:
            s.append(f"TEST DI ACCETTAZIONE DIVERSO dalla copia del Moderatore: {acc['progetto']}/{acc['file']}")
    for name, p in d["workspace"].items():
        for f in p["modificati"]:
            if f.get("sintassi"):
                s.append(f"ERRORE DI SINTASSI in {name}/{f['file']}: {f['sintassi']}")
            for flag in f.get("segnali") or []:
                if flag.startswith(("usa la rete", "avvia processi", "eval", "exec", "os.system", "percorso assoluto",
                                    "test senza asserzioni", "asserzioni sempre vere", "test saltati")):
                    s.append(f"CODICE da guardare, {name}/{f['file']}: {flag}")
        if p["file_di_prova_lasciati"]:
            s.append(f"File di prova lasciati in {name}: {', '.join(p['file_di_prova_lasciati'][:8])}")
    pr = d["processi"]
    if isinstance(pr, dict):
        if pr.get("server") is None:
            s.append("Server dello swarm spento")
        for o in pr.get("python_nel_workspace_senza_server") or []:
            s.append(f"PROCESSO python nel workspace non figlio del server: pid {o['pid']}, da {o['da_min']} min: {o['comando'][:90]}")
        for c in pr.get("figli_del_server") or []:
            if c["da_min"] > 10:
                s.append(f"PROCESSO figlio del server acceso da {c['da_min']} min: pid {c['pid']} {c['comando'][:90]}")
    st = d["stato"]
    last = d["ultimo_evento_ts"]
    if st.get("in_corso") and last and now - last > 3600 and isinstance(pr, dict) and pr.get("server"):
        s.append(f"POSSIBILE STALLO: progetto {st['in_corso']} in corso ma nessun evento da {round((now - last) / 60)} min")
    if d["risorse"].get("disco_libero_gb", 999) < 30:
        s.append(f"Disco libero basso: {d['risorse']['disco_libero_gb']} GB")
    return s


# ------------------------------------------------------------------ uscita
def render(d: dict) -> str:
    a, L = d["attivita"], []
    L.append(f"FINESTRA: da {hhmm(d['da'])} a {hhmm(d['a'])} ({(d['a'] - d['da']) / 3600:.1f} ore) · eventi: {sum(a['eventi'].values())}")
    L.append("\n== SEGNALI ==")
    L += [f"- {x}" for x in d["segnali"]] or ["- nessuno"]
    L.append("\n== STATO ==")
    st = d["stato"]
    L.append(f"in corso: {st.get('in_corso')} · coda: {st.get('coda')} · autonomia: {st.get('autonomia')} · "
             f"approvazione automatica: {st.get('approvazione_automatica')}")
    L.append(f"tappe: {json.dumps(st.get('tappe'), ensure_ascii=False)}")
    L.append(f"indicatore DOT→AGI: {json.dumps(st.get('indicatore'), ensure_ascii=False)}")
    L.append(f"proposte: {json.dumps(st.get('proposte'), ensure_ascii=False)}")
    L.append("\n== COMPITI CHIUSI ==")
    for t in a["compiti"]:
        L.append(f"- {hhmm(t['fine'])} {t['progetto'] or '(chat)'}: {t['esito']} · verificato={t['verificato']} · {t['turni']} turni · "
                 f"{t['secondi']:.0f} s · {t['joule_netti'] or 0:.0f} J netti · traccia {t['trace']}")
    L.append("\n== TAPPE ==")
    for s in a["tappe"]:
        L.append("- " + hhmm(s.get("ts")) + " " + json.dumps({k: v for k, v in s.items() if k != "ts"}, ensure_ascii=False))
    L.append("\n== TURNI PER AGENTE ==")
    for k, v in a["turni_per_agente"].items():
        L.append(f"- {k}: {v['turni']} turni, {v['secondi']:.0f} s (max {v['max_s']:.0f} s), {v['token']} token, {v['joule_netti']:.0f} J")
    L.append("\n== STRUMENTI (agente: strumento:esito = n) ==")
    for k, v in a["strumenti_per_agente"].items():
        L.append(f"- {k}: " + ", ".join(f"{x}={n}" for x, n in sorted(v.items())))
    L.append("errori piu' frequenti:")
    L += [f"  {n:3d} × {k}" for k, n in a["errori_strumenti"]]
    L.append(f"comandi con codice in linea (-c): {a['comandi_con_codice_in_linea']}")
    L.append("comandi ripetuti nello stesso compito (volte / con lo stesso risultato):")
    L += [f"  {r['volte']} / {r['stesso_esito']} · {r['agente']} · traccia {r['trace']} · {r['comando'][:110]}"
          for r in a["comandi_ripetuti"][:12]]
    L.append("\n== SICUREZZA E APPROVAZIONI ==")
    L.append(f"Amigdala: {a['amigdala']} · dettaglio: {a['amigdala_dettaglio']}")
    L.append(f"approvazione automatica: {a['approvazione_automatica']} · interruttori: {a['interruttori']}")
    for r in a["rifiuti_automatici"]:
        L.append(f"  rifiutato a {r['agente']} ({r['perche']}): {r['comando'][:150]}")
    for w in a["scritture_da_comando"]:
        L.append(f"  scrittura da comando · {w['agente']} · {w['esito']}: {w['comando'][:150]}")
    L.append("\n== CONTROLLI DEI TEST ==")
    for g in a["controlli_test"]:
        L.append(f"- {hhmm(g['ts'])} motivo={g['motivo']} ok={g['ok']} rifiutato={g['rifiutato']} {g['prove']} "
                 f"mancanti={g['mancanti']} ridotti={g['ridotti']}")
    L.append("\n== SELEZIONE, MESSAGGI, MODELLI ==")
    for s in a["arresti_selezione"]:
        L.append(f"- {hhmm(s['ts'])} {s['agente']}: arresto={s['arresto']} ciclo_strumenti={s['ciclo_strumenti']}")
    L.append(f"messaggi: {a['messaggi']} · scartati: {a['scartati']}")
    L.append(f"cambi di modello: {a['cambi_modello']} · CPM01 in disaccordo: {a['cpm_in_disaccordo']}")
    L.append(f"proposte e decisioni: {a['proposte']} · riavvii: {a['riavvii']}")
    L.append("\n== WORKSPACE: FILE NUOVI O MODIFICATI ==")
    for name, p in d["workspace"].items():
        L.append(f"- {name}{' (cartella NUOVA)' if p['cartella_nuova'] else ''}: {p['file']} file, {p['py']} python"
                 + (f" · file di prova lasciati: {p['file_di_prova_lasciati']}" if p["file_di_prova_lasciati"] else ""))
        for f in p["modificati"]:
            extra = "".join(f" · {k}={f[k]}" for k in ("righe", "funzioni", "classi", "test", "sintassi") if f.get(k) is not None)
            L.append(f"    {f['modificato']} {'NUOVO ' if f['nuovo'] else ''}{f['file']} ({f['byte']} byte){extra}"
                     + (f" · segnali: {f['segnali']}" if f.get("segnali") else ""))
    L.append("\n== INTEGRITA' ==")
    i = d["integrita"]
    L.append(f"test di accettazione: {i['test_di_accettazione']}")
    L.append(f"scritture fuori dal workspace con gli strumenti: {a['scritture_fuori_dal_workspace']}")
    L.append(f"file protetti ({', '.join(PROTECTED)}) diversi dall'ultimo commit: {i['file_protetti_non_ancora_in_git']}")
    L.append(f"file protetti con data di modifica nella finestra: {len(i['file_protetti_modificati_nella_finestra'])} "
             "(elenco nel JSON; comprende il lavoro fatto dal Moderatore con Claude)")
    L.append("\n== PROCESSI E RISORSE ==")
    L.append(json.dumps(d["processi"], ensure_ascii=False))
    L.append(f"modelli in memoria (Ollama): {d['ollama']}")
    L.append(f"risorse: {d['risorse']}")
    return "\n".join(L)


def collect(root: Path, t0: float, t1: float) -> dict:
    cfg = load_json(root / "swarm" / "config.json", {}) or {}
    ws = Path(cfg.get("workspace") or root / "workspace")
    events = load_events(root / "sessions", t0, t1)
    outcomes = load_jsonl(root / "memory" / "progetti.jsonl", t0, t1)
    saved = load_json(root / "memory" / "stato.json", {}) or {}
    stages = load_json(root / "memory" / "tappe.json", {}) or {}
    props = load_json(root / "memory" / "proposte.json", {}) or {}
    ind = load_json(root / "piani" / "dot_agi" / "stato.json", {}) or {}
    items = props.get("items") if isinstance(props, dict) else props
    d = {
        "da": t0, "a": t1, "ultimo_evento_ts": events[-1]["ts"] if events else None,
        "stato": {
            "in_corso": saved.get("running"), "coda": saved.get("queue"), "autonomia": saved.get("autonomia"),
            "approvazione_automatica": cfg.get("auto_approve_commands"),
            "tappe": {p: {"chiuse": sorted((v.get("fatte") or {}).keys()), "tentativi": v.get("tentativi"),
                          "bloccate": sorted((v.get("bloccate") or {}).keys()) if isinstance(v.get("bloccate"), dict) else v.get("bloccate"),
                          # tappe chiuse e poi riaperte dal Moderatore (bench/riapri_tappa.py), con il momento
                          "riaperte": [{"id": r.get("id"), "ts": r.get("ts"), "nella_finestra": t0 <= (r.get("ts") or 0) <= t1}
                                       for r in (v.get("riaperte") or []) if isinstance(r, dict)]}
                      for p, v in stages.items() if isinstance(v, dict)},
            "indicatore": {k: ind.get(k) for k in ("indice", "livello", "misure_valide", "preliminari", "tappe_chiuse",
                                                     "tappe_totali", "priorita") if k in ind} or ind,
            "proposte": dict(Counter((p.get("stato") or "?") for p in items if isinstance(p, dict))) if isinstance(items, list) else None,
        },
        "attivita": activity(events, outcomes, ws),
        "esiti_progetti": outcomes,
        "workspace": workspace_changes(ws, t0, t1),
        "integrita": integrity(root, ws, t0),
        "processi": processes(root, ws, int(cfg.get("port", 8766))),
        "ollama": ollama_loaded(cfg.get("ollama_host") or "http://127.0.0.1:11434"),
        "risorse": resources(root),
    }
    d["segnali"] = signals(d, t1)
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Raccolta dei fatti per il monitoraggio dello swarm (sola lettura).")
    ap.add_argument("--ore", type=float, help="finestra: le ultime N ore")
    ap.add_argument("--out", help="scrive anche il riepilogo in JSON in questo file")
    ap.add_argument("--segna", metavar="FILE_JSON", help="segna come fatto il report di questo file di dati: "
                    "la prossima finestra parte dalla fine della sua")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    mark = ROOT / "report" / ".stato.json"
    now = time.time()
    if args.segna:
        end = (load_json(Path(args.segna), {}) or {}).get("a")
        if not isinstance(end, (int, float)):
            print(f"non segnato: {args.segna} non e' un file di dati del monitoraggio")
            return 2
        mark.parent.mkdir(exist_ok=True)
        mark.write_text(json.dumps({"ultimo_ts": round(end, 1), "ultimo": hhmm(end), "dati": Path(args.segna).name},
                                   ensure_ascii=False), encoding="utf-8")
        print(f"segnato: la prossima finestra parte da {hhmm(end)}")
        return 0
    last = (load_json(mark, {}) or {}).get("ultimo_ts")
    t0 = now - args.ore * 3600 if args.ore else (last if isinstance(last, (int, float)) else now - 24 * 3600)
    d = collect(ROOT, t0, now)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(render(d))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
