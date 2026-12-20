"""F2-09: prove in differita per valore dell'informazione. I turni reali non cambiano.

Senza opzioni mostra solo la decisione: per ogni coppia area-modello esiti misurati, qualita' stimata (ridge),
VOI per prova e costo di una prova. Fra gli esiti contano anche le prove delle campagne registrate (bench/results/
campagna_<nome>.jsonl, I-38), per non richiedere prove gia' fatte. Con --run esegue fino a --max prove (predefinito 6), una alla volta, solo a swarm fermo:
  Esecuzione  -> il Coder alternativo implementa il piano registrato in una copia del workspace iniziale;
  Esecutivo   -> l'Architetto alternativo scrive il piano, poi il Coder registrato lo implementa;
  Cervelletto -> il Revisore alternativo giudica il lavoro finale registrato (esito = d'accordo con i test reali).
Le copie stanno in workspace/.replay/<prova> (dentro il workspace, come vuole la sicurezza) e a fine prova vanno in
archive/replay_runs/. I modelli non hanno run_command: i test li esegue solo il controllo automatico (TestGate),
come nel banco F1 dove si approvano solo i comandi python di test. Gli esiti vanno in memory/explore_trials.jsonl
e nella memoria di CPM01 (energia netta, F2-10). Ogni prova registra secondi e joule lordi e netti.
Uso (server avviato ma fermo): python bench\\explore.py [--run] [--max N]
"""
import argparse
import asyncio
import json
import shutil
import sys
import time
import uuid
from pathlib import Path

import httpx
import websockets

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import monitor  # noqa: E402
from core import energy, explore, homeostasis  # noqa: E402
from core.advisor import Advisor  # noqa: E402
from core.snapshot import EXCLUDE_DIRS  # noqa: E402
from core.testgate import TestGate  # noqa: E402
from tools import TOOL_SPECS, Tools  # noqa: E402

CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
REPLAY_DIR = ROOT / "memory" / "replay"
TRIALS = ROOT / "memory" / "explore_trials.jsonl"
RUNS_ARCHIVE = ROOT / "archive" / "replay_runs"
CPM_PATH = ROOT / "memory" / "cpm01.json"
RESULTS = ROOT / "bench" / "results"                       # campagne: campagna_<nome>.jsonl
REGISTRY = ROOT / "bench" / "protocols" / "registro.jsonl"
WS_ROOT = Path(CFG["workspace"])
AREAS = ["Esecutivo", "Esecuzione", "Cervelletto"]
READ_ONLY = ["list_dir", "read_file", "search_files"]
SWAP_S = float((CFG.get("cpm01") or {}).get("swap_s", 20))


# ------------------------------------------------------------------ dati e decisione
def all_events():
    for p in sorted((ROOT / "sessions").glob("events_*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                yield json.loads(line)


def records():
    out = []
    for d in sorted(REPLAY_DIR.iterdir()) if REPLAY_DIR.exists() else []:
        f = d / "record.json"
        if f.exists() and (d / "start").exists() and (d / "end").exists():
            out.append((d, json.loads(f.read_text(encoding="utf-8"))))
    return out


def models_of(recs):
    ms = set((CFG.get("cpm01") or {}).get("candidates") or [])
    for _, r in recs:
        ms |= {a["model"] for a in r["agents"] if a.get("model")}
    return sorted(ms)


def decisions(recs):
    models = models_of(recs)
    real = explore.rows_from_events(list(all_events()))
    # prove in differita: quelle di F2-09 e quelle delle campagne registrate (I-38), per i modelli candidati
    campaigns = [r for r in explore.rows_from_campaigns(RESULTS, REGISTRY) if r[0] in models and r[1] in AREAS]
    trials = explore.rows_from_trials(TRIALS)
    rows = real + trials + campaigns
    adv = Advisor(CPM_PATH, models, {})
    ref = {a: adv.reference(a)["seconds"] for a in AREAS}
    trial = {"Esecuzione": ref["Esecuzione"] + SWAP_S, "Cervelletto": ref["Cervelletto"] + SWAP_S,
             "Esecutivo": ref["Esecutivo"] + ref["Esecuzione"] + 2 * SWAP_S}
    current = {}
    for _, r in sorted(recs, key=lambda x: x[1]["ts"]):   # modello usato davvero, dal registro piu' recente
        current.update({a["area"]: a["model"] for a in r["agents"] if a["area"] in AREAS})
    dec = explore.decide(rows, models, AREAS, ref, trial, CFG.get("explore"), current)
    for d in dec:   # per la tabella: quanti esiti della coppia vengono da compiti reali
        d["reali"] = sum(1 for m, a, _ in real if (m, a) == (d["model"], d["area"]))
    return dec, {"reali": len(real), "prove": len(trials), "campagne": len(campaigns)}


def show(dec, origini):
    print(f"Esiti misurati: {sum(origini.values())} ({origini['reali']} da compiti reali, {origini['prove']} da prove "
          f"F2-09, {origini['campagne']} da campagne registrate)\n")
    print("  VOI e costo sono per una prova; lotto = quante prove insieme danno quel valore (I-37)")
    print("  reali / prove = esiti da compiti reali / da prove in differita, campagne comprese (I-38)")
    print(f"  {'area':12} {'modello':24} {'reali':>5} {'prove':>5} {'qualita':>8} {'incert.':>8} {'VOI':>7} {'lotto':>5} "
          f"{'costo':>6}  decisione")
    for d in dec:
        what = "PROVA" if d["explore"] else f"esclusa: {d['excluded']}" if d.get("excluded") else "-"
        print(f"  {d['area']:12} {d['model']:24} {d['reali']:>5} {d['n'] - d['reali']:>5} {d['mu']:>8.2f} {d['sd']:>8.2f} "
              f"{d['voi']:>7.3f} {d['batch'] or '-':>5} {d['cost']:>6.3f}  {what}")
    listed = {(d["model"], d["area"]) for d in dec}
    for e in (CFG.get("explore") or {}).get("exclude") or []:   # un nome scritto male non escluderebbe nulla
        if (e.get("model"), e.get("area")) not in listed:
            print(f"  ATTENZIONE: esclusione senza coppia corrispondente: {e.get('area')} / {e.get('model')}")


# ------------------------------------------------------------------ esecuzione di un turno isolato
async def ensure_model(http, model):
    ps = (await http.get(CFG["ollama_host"] + "/api/ps")).json().get("models", [])
    if [m["name"] for m in ps] == [model]:
        return
    for m in ps:
        if m["name"] != model:
            await http.post(CFG["ollama_host"] + "/api/generate", json={"model": m["name"], "keep_alive": 0})
    g = CFG["guard"]
    for _ in range(20):
        if monitor.snapshot()["ram_free_gb"] >= g["min_free_ram_gb"] + 6:
            break
        await asyncio.sleep(0.5)
    ok, why = homeostasis.admit(monitor.snapshot(), g)
    if not ok:
        raise RuntimeError(why)


def system_prompt(prof, sandbox, tools, nxt, can_finish):
    done = ("- Scrivi [FATTO] solo quando l'intero compito e' completato e verificato." if can_finish
            else "- Non scrivere [FATTO]: il compito lo chiude solo il Revisore, dopo i test.")
    return f"""{prof['role']}

Fai parte di un team di agenti AI che lavora su questo PC. Il Moderatore umano supervisiona.
Workspace (cartella di default, i percorsi relativi partono da qui): {sandbox}
Puoi LEGGERE e SCRIVERE solo in: {sandbox}
Sistema: Windows 11, Python disponibile come `python`.

Regole:
- I tuoi strumenti sono: {', '.join(tools)}. Usali davvero; non limitarti a mostrare codice in chat.
- write_file crea da solo le cartelle mancanti.
- In questa prova non puoi eseguire comandi: i test li esegue il controllo automatico quando hai finito.
- In chat scrivi messaggi brevi, in italiano. Non incollare in chat file interi gia' salvati su disco.
- Per terminare il tuo turno rispondi SENZA chiamare strumenti: il messaggio passa a {nxt}.
- NON chiedere al Moderatore il permesso di procedere: il compito e' gia' autorizzato.
{done}"""


async def agent_turn(http, prof, model, sandbox, msgs, tool_names, nxt, can_finish):
    """Un turno con strumenti nella copia isolata. Niente run_command. Restituisce testo e misure."""
    cfg = dict(CFG, workspace=str(sandbox), read_roots=[str(sandbox)], write_roots=[str(sandbox)])

    async def deny(*_a, **_k):
        return False, "comandi non disponibili nelle prove in differita"
    tools = Tools(cfg, deny)
    names = [t for t in tool_names if t != "run_command"]
    specs = [s for s in TOOL_SPECS if s["function"]["name"] in names]
    await ensure_model(http, model)
    convo = [{"role": "system", "content": system_prompt(prof, sandbox, names, nxt, can_finish)}] + msgs
    t0, load_s, tokens, used = time.monotonic(), 0.0, 0, []
    text = ""
    steps = int(CFG.get("max_tool_steps", 15))
    for step in range(steps + 1):
        body = {"model": model, "messages": convo, "stream": False, "keep_alive": "15m",
                "options": {"num_ctx": prof.get("num_ctx") or 32768, "num_predict": prof.get("num_predict") or 4096,
                            "temperature": prof.get("temperature") if prof.get("temperature") is not None else 0.3}}
        if step < steps:
            body["tools"] = specs
        else:
            convo.append({"role": "user", "content": "[Sistema]: limite di passi raggiunto. Rispondi ora con un "
                                                     "riepilogo per il team, senza strumenti."})
        if prof.get("think") is not None and prof.get("think") != "first":
            body["think"] = bool(prof["think"])
        r = await http.post(CFG["ollama_host"] + "/api/chat", json=body)
        if r.status_code != 200:
            raise RuntimeError(f"Ollama {r.status_code}: {r.text[:200]}")
        data = r.json()
        load_s += data.get("load_duration", 0) / 1e9
        tokens += data.get("eval_count", 0)
        msg = data.get("message", {})
        calls = msg.get("tool_calls") or []
        if not calls:
            text = (msg.get("content") or "").strip()
            break
        convo.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for c in calls:
            fn = c["function"]
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            out = (await tools.call(prof["name"], fn["name"], args) if fn["name"] in names
                   else f"ERRORE: strumento {fn['name']} non disponibile in questa prova")
            used.append(fn["name"])
            convo.append({"role": "tool", "content": out, "tool_name": fn["name"]})
    return text, {"seconds": round(time.monotonic() - t0, 1), "load_s": round(load_s, 1), "tokens": tokens,
                  "tools": used}


def gate_verdict(gate):
    plan = gate.plan()
    if plan["missing"] or plan["shrunk"] or not plan["projects"]:
        return False, {"projects": plan["projects"], "missing": plan["missing"], "shrunk": plan["shrunk"], "runs": []}
    runs = [gate.run(pr, plan["tests"][pr]) for pr in plan["projects"] if plan["tests"][pr]]
    v = gate.verdict(plan, runs)
    return v["ok"], {"projects": v["projects"], "runs": v["runs"], "missing": v["missing"], "shrunk": v["shrunk"]}


def prof_of(rec, area, model=None):
    p = dict(next(a for a in rec["agents"] if a["area"] == area))
    if model:
        p["model"] = model
    return p


def first_text(rec, area, last=False):
    ts = [t["text"] for t in rec["turns"] if t["area"] == area and t["text"]]
    return (ts[-1] if last else ts[0]) if ts else ""


async def replay(http, rec_dir, rec, model, area):
    run_id = f"{time.strftime('%Y%m%d_%H%M%S')}_{area}_{uuid.uuid4().hex[:4]}"
    sandbox = WS_ROOT / explore.REPLAY_DIRNAME / run_id
    src = rec_dir / ("end" if area == "Cervelletto" else "start")
    sandbox.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, sandbox)
    gate = TestGate(sandbox, timeout=CFG.get("command_timeout_s", 120))
    gate.begin()
    task = rec["task"]
    turns, outcome, gate_info = [], None, None
    names = {a["area"]: a["name"] for a in rec["agents"]}
    try:
        if area == "Esecuzione":
            p = prof_of(rec, "Esecuzione", model)
            msgs = [{"role": "user", "content": f"[Moderatore]: {task}\n\n[{names['Esecutivo']}]: "
                                                f"{first_text(rec, 'Esecutivo')}"}]
            text, st = await agent_turn(http, p, model, sandbox, msgs, p.get("tools") or [s["function"]["name"]
                                        for s in TOOL_SPECS], names["Cervelletto"], False)
            turns.append(dict(st, agent=p["name"], model=model, text=text[:400]))
            outcome, gate_info = await asyncio.to_thread(gate_verdict, gate)
        elif area == "Esecutivo":
            pa = prof_of(rec, "Esecutivo", model)
            plan, st = await agent_turn(http, pa, model, sandbox, [{"role": "user", "content": f"[Moderatore]: {task}"}],
                                        pa.get("tools") or READ_ONLY, names["Esecuzione"], False)
            turns.append(dict(st, agent=pa["name"], model=model, text=plan[:400]))
            pc = prof_of(rec, "Esecuzione")
            msgs = [{"role": "user", "content": f"[Moderatore]: {task}\n\n[{pa['name']}]: {plan}"}]
            text, st = await agent_turn(http, pc, pc["model"], sandbox, msgs, pc.get("tools") or [s["function"]["name"]
                                        for s in TOOL_SPECS], names["Cervelletto"], False)
            turns.append(dict(st, agent=pc["name"], model=pc["model"], text=text[:400]))
            outcome, gate_info = await asyncio.to_thread(gate_verdict, gate)
        else:  # Cervelletto: giudica il lavoro finale; esito = d'accordo con il controllo dei test reale
            p = prof_of(rec, "Cervelletto", model)
            msgs = [{"role": "user", "content": f"[Moderatore]: {task}\n\n[{names['Esecutivo']}]: "
                                                f"{first_text(rec, 'Esecutivo')}\n\n[{names['Esecuzione']}]: "
                                                f"{first_text(rec, 'Esecuzione', last=True)}"}]
            text, st = await agent_turn(http, p, model, sandbox, msgs, READ_ONLY, "Moderatore", True)
            turns.append(dict(st, agent=p["name"], model=model, text=text[:400]))
            said_done = "[FATTO]" in text.upper()
            outcome = said_done == bool(rec["verified"])
            gate_info = {"revisore_fatto": said_done, "verdetto_reale": rec["verified"]}
    finally:
        RUNS_ARCHIVE.mkdir(parents=True, exist_ok=True)
        shutil.move(str(sandbox), str(RUNS_ARCHIVE / run_id))
    return run_id, outcome, turns, gate_info


async def server_idle():
    port = CFG.get("port", 8765)
    try:
        async with websockets.connect(f"ws://127.0.0.1:{port}/ws", max_size=None) as ws:
            first = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            st = first.get("state") or (first.get("status") or {}).get("state")
            return st in (None, "idle"), st
    except OSError:
        return True, "server spento"


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--max", type=int, default=int((CFG.get("explore") or {}).get("max_runs", 6)))
    a = ap.parse_args()
    recs = records()
    print(f"Registri di prova: {len(recs)}")
    dec, origini = decisions(recs)
    show(dec, origini)
    if not a.run:
        return
    idle, st = await server_idle()
    if not idle:
        sys.exit(f"Lo swarm sta lavorando (stato {st}): riprova quando e' fermo.")
    if not recs:
        sys.exit("Nessun registro di prova: serve almeno un compito di codice con verdetto dei test.")
    used = {}
    for line in TRIALS.read_text(encoding="utf-8").splitlines() if TRIALS.exists() else []:
        if line.strip():
            t = json.loads(line)
            used[(t["model"], t["area"], t["trace_id"])] = used.get((t["model"], t["area"], t["trace_id"]), 0) + 1
    base_w = await energy.baseline_w(monitor.energy_j, float(CFG.get("energy_baseline_s", 5)))
    print(f"\nFondo GPU: {base_w} W")
    adv = Advisor(CPM_PATH, models_of(recs), {})
    done = 0
    async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as http:
        while done < a.max:
            todo = [d for d in dec if d["explore"]
                    and any(d["model"] != ag["model"] for _, r in recs for ag in r["agents"] if ag["area"] == d["area"])]
            todo = [d for d in todo if any(prof_of(r, d["area"])["model"] != d["model"] for _, r in recs)]
            if not todo:
                print("Nessuna coppia da provare: il valore dell'informazione non supera il costo.")
                break
            d = min(todo, key=lambda x: (x["n"], -x["voi"]))
            cands = [(rd, r) for rd, r in recs if prof_of(r, d["area"])["model"] != d["model"]]
            rd, r = min(cands, key=lambda x: (used.get((d["model"], d["area"], x[1]["trace_id"]), 0), -x[1]["ts"]))
            print(f"\nProva {done + 1}: {d['area']} con {d['model']} sul compito {r['trace_id']} "
                  f"(n={d['n']}, VOI {d['voi']:.2f}, costo {d['cost']:.2f})", flush=True)
            e0, t0 = monitor.energy_j(), time.monotonic()
            run_id, outcome, turns, gate_info = await replay(http, rd, r, d["model"], d["area"])
            secs = time.monotonic() - t0
            e1 = monitor.energy_j()
            gross = round(e1 - e0, 1) if e0 is not None and e1 is not None and e1 >= e0 else None
            net = energy.net(gross, base_w, secs)
            trial = {"ts": time.time(), "run_id": run_id, "trace_id": r["trace_id"], "model": d["model"],
                     "area": d["area"], "outcome": outcome, "seconds": round(secs, 1), "gross_j": gross, "net_j": net,
                     "base_w": base_w, "voi": d["voi"], "cost": d["cost"], "n_before": d["n"], "turns": turns,
                     "gate": gate_info}
            TRIALS.parent.mkdir(parents=True, exist_ok=True)
            with TRIALS.open("a", encoding="utf-8") as f:
                f.write(json.dumps(trial, ensure_ascii=False) + "\n")
            # CPM01 tiene la prova nella tabella delle prove in differita, separata dai compiti reali (I-36):
            # secondi e energia netta della coppia provata
            own = turns[0]
            adv.begin()
            adv.turn(d["area"], d["model"], own["seconds"], own["tokens"],
                     energy.net(gross, base_w, secs) * own["seconds"] / max(secs, 1e-6) if gross is not None else None)
            adv.finish(bool(outcome), origin="replay")
            used[(d["model"], d["area"], r["trace_id"])] = used.get((d["model"], d["area"], r["trace_id"]), 0) + 1
            print(f"  esito {'SUPERATA' if outcome else 'non superata'}; {secs:.0f} s, {gross} J lordi, {net} J netti; "
                  f"{gate_info}", flush=True)
            done += 1
            dec, origini = decisions(recs)
    print()
    show(dec, origini)


if __name__ == "__main__":   # bench/campaign.py riusa replay() e server_idle()
    asyncio.run(main())
