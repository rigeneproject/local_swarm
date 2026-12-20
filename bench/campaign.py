"""F2-12: campagna appaiata con protocollo registrato prima, ripresa per blocchi completi, test esatti.

Le unita' sono prove in differita (F2-09): lo stesso compito registrato viene rigiocato nell'area del protocollo
con ogni variante (modello), in una copia isolata del workspace, senza run_command per i modelli; il verdetto lo
da' il controllo dei test (per il Cervelletto: d'accordo con il verdetto reale). I turni reali e la memoria di
CPM01 non cambiano. Ogni riga registra secondi e joule lordi e netti (fondo misurato a ogni blocco).

F2-14: alla registrazione (protocolli con "schema": 2) si congelano i sorgenti elencati nel protocollo, che devono
comprendere tutto il codice del progetto caricato da questo banco, i registri di prova dei compiti, l'impronta dei
modelli in Ollama e la parte di configurazione usata dalle prove. Se il protocollo ha un controllo casuale, si
congelano anche una copia della memoria di CPM01, il parere di CPM01 (la politica da confrontare con il caso) e il
costo delle prove di apprendimento gia' fatte. La campagna si rifiuta di partire se qualcosa e' cambiato.

Uso (server avviato ma fermo):
  python bench\\campaign.py sorgenti                                  # elenco dei sorgenti da mettere nel protocollo
  python bench\\campaign.py registra bench\\protocols\\<nome>.json   # prima della campagna, una volta sola
  python bench\\campaign.py esegui   bench\\protocols\\<nome>.json [--blocchi N]
  python bench\\campaign.py analizza bench\\protocols\\<nome>.json
Risultati: bench/results/campagna_<nome>.jsonl (+ .incompleti.jsonl, + .analisi.json).
"""
import argparse
import asyncio
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import monitor  # noqa: E402
from core import campaign, energy  # noqa: E402
from core.advisor import Advisor  # noqa: E402

_spec = importlib.util.spec_from_file_location("replay_bench", ROOT / "bench" / "explore.py")
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

RESULTS = ROOT / "bench" / "results"
HOST = rb.CFG["ollama_host"]
CONFIG_KEYS = ("max_tool_steps", "command_timeout_s", "guard", "blocked_patterns", "ollama_host")
# parere di CPM01 a memoria libera: dipende solo da quanto ha appreso e dal modello che si suppone caricato
FIXED_STATS = {"ram_free_gb": 32.0, "vram_total_gb": 12.0, "vram_used_gb": 0.0}


def results_of(p):
    return RESULTS / f"campagna_{p['nome']}.jsonl"


def find_record(trace_id):
    """Registro di prova in memory/replay o, se gia' archiviato, in archive/replay."""
    for base in (ROOT / "memory" / "replay", ROOT / "archive" / "replay"):
        for d in sorted(base.iterdir()) if base.exists() else []:
            f = d / "record.json"
            if f.exists() and (d / "start").exists() and (d / "end").exists():
                r = json.loads(f.read_text(encoding="utf-8"))
                if r["trace_id"] == trace_id:
                    return d, r
    raise SystemExit(f"registro di prova {trace_id} non trovato")


# ------------------------------------------------------------------ F2-14: cosa si congela
def local_sources():
    """Codice del progetto caricato da questo banco (percorsi relativi alla radice)."""
    out = {"bench/campaign.py", "bench/explore.py", "swarm/vendor/cpm01/cpm.py"}   # caricati per percorso
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if not f:
            continue
        try:
            rel = Path(f).resolve().relative_to(ROOT)
        except ValueError:
            continue
        if rel.parts[0] in ("swarm", "bench") and rel.suffix == ".py":
            out.add(rel.as_posix())
    return sorted(out)


async def current_state(p):
    """Stato attuale delle sezioni congelate (compiti, modelli, config) e versione di Ollama."""
    models = sorted(set(p["varianti"].values()))
    try:
        async with httpx.AsyncClient(timeout=10) as http:
            ver = (await http.get(HOST + "/api/version")).json().get("version")
            tags = (await http.get(HOST + "/api/tags")).json().get("models", [])
    except httpx.HTTPError:
        raise SystemExit(f"Ollama non risponde su {HOST}: avvialo e riprova.")
    dig = {m["name"]: m["digest"] for m in tags}
    missing = [m for m in models if m not in dig]
    if missing:
        raise SystemExit(f"modelli non presenti in Ollama: {', '.join(missing)}")
    cfg = json.dumps({k: rb.CFG.get(k) for k in CONFIG_KEYS}, sort_keys=True, ensure_ascii=False)
    return {"compiti": {t: campaign.tree_digest(find_record(t)[0]) for t in p["compiti"]},
            "modelli": {m: dig[m] for m in models},
            "config": {"sha256": hashlib.sha256(cfg.encode("utf-8")).hexdigest()}}, ver


def cpm01_policies(p, path):
    """Parere di CPM01 per ogni politica dichiarata, su una copia della memoria fatta ora (prima delle misure)."""
    declared = (p.get("controllo_casuale") or {}).get("politiche") or {}
    if not declared:
        return {}
    snap = path.with_suffix(".cpm01.json")
    shutil.copy(rb.CPM_PATH, snap)
    labels = sorted(p["varianti"])
    models = [p["varianti"][x] for x in labels]
    adv = Advisor(snap, models, {})
    out = {}
    for name, d in declared.items():
        if d.get("tipo") != "cpm01":
            raise SystemExit(f"politica {name}: tipo non gestito ({d.get('tipo')})")
        r = adv.consult(p["area"], "?", d.get("caricato"), FIXED_STATS, time.time())
        if r.get("status") != "PROPOSAL" or r.get("candidate") not in models:
            raise SystemExit(f"politica {name}: CPM01 non propone un modello ({r.get('status')})")
        out[name] = {"scelta": labels[models.index(r["candidate"])], "modello": r["candidate"],
                     "caricato": d.get("caricato"), "punteggi": {x["model"]: x["score"] for x in r["ranking"]},
                     "memoria": snap.name, "memoria_sha256": campaign.sha256(snap)}
    return out


def learning_cost():
    """Costo delle prove di apprendimento gia' fatte (F2-09): entra nel punto di pareggio."""
    rows = [json.loads(x) for x in rb.TRIALS.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if rb.TRIALS.exists() else []
    return {"prove": len(rows), "secondi": round(sum(r.get("seconds") or 0 for r in rows)),
            "net_j": round(sum(r.get("net_j") or 0 for r in rows)), "fonte": "memory/explore_trials.jsonl"}


async def register(path):
    p = json.loads(path.read_text(encoding="utf-8"))
    campaign.validate(p)
    if int(p.get("schema", 1)) < 2:
        sys.exit('I protocolli nuovi devono avere "schema": 2 e l\'elenco dei sorgenti da congelare (F2-14).')
    if any(e["nome"] == p["nome"] for e in campaign._entries(campaign._registry(path))):
        sys.exit(f"Protocollo {p['nome']} gia' registrato: per cambiarlo serve un altro nome.")
    missing = [s for s in local_sources() if s not in p["sorgenti"]]
    if missing:
        sys.exit("Sorgenti caricati dal banco ma non elencati nel protocollo: " + ", ".join(missing))
    state, ver = await current_state(p)
    extra = dict(state, ollama=ver)
    pol = cpm01_policies(p, path)
    if pol:
        extra.update(politiche=pol, apprendimento=learning_cost())
    e = campaign.register(path, extra=extra)
    print(f"Registrato {e['nome']} il {e['data']}: sha256 {e['sha256']}")
    print(f"  congelati: {len(e['sorgenti'])} sorgenti, {len(e['compiti'])} compiti, {len(e['modelli'])} modelli, "
          f"configurazione; Ollama {ver}")
    for name, x in pol.items():
        print(f"  politica {name}: CPM01 con caricato={x['caricato']} sceglie {x['scelta']} ({x['modello']}), "
              f"punteggi {x['punteggi']}")
    if pol:
        print(f"  costo di apprendimento: {e['apprendimento']}")


async def run(path, max_blocks):
    p, reg = campaign.load(path)
    out = results_of(p)
    keep, todo = campaign.resume(out, p, reg["sha256"])
    print(f"Protocollo {p['nome']} (registrato {reg['data']}, sha {reg['sha256'][:12]}): "
          f"{int(p['blocchi']) - len(todo)} blocchi completi, da fare {todo}")
    recs = {t: find_record(t) for t in p["compiti"]}
    plan = {u[0]["blocco"]: u for u in campaign.plan(p)}
    frozen = any(k in reg for k in campaign.FROZEN_SECTIONS)
    async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as http:
        for b in todo[:max_blocks]:
            ver = None
            if frozen:   # F2-14: compiti, modelli e configurazione come alla registrazione
                state, ver = await current_state(p)
                campaign.verify(reg, state)
                if ver != reg.get("ollama"):
                    print(f"  nota: Ollama {ver}, alla registrazione era {reg.get('ollama')}", flush=True)
            base_w = await energy.baseline_w(monitor.energy_j, float(rb.CFG.get("energy_baseline_s", 5)))
            print(f"\n== blocco {b} (fondo GPU {base_w} W)", flush=True)
            for i, u in enumerate(plan[b], 1):
                idle, st = await rb.server_idle()
                if not idle:
                    sys.exit(f"Lo swarm sta lavorando (stato {st}): blocco {b} interrotto, si riprende da capo.")
                rd, r = recs[u["compito"]]
                model = p["varianti"][u["variante"]]
                e0, t0 = monitor.energy_j(), time.monotonic()
                run_id, outcome, turns, gate = await rb.replay(http, rd, r, model, p["area"])
                secs = time.monotonic() - t0
                e1 = monitor.energy_j()
                gross = round(e1 - e0, 1) if e0 is not None and e1 is not None and e1 >= e0 else None
                row = dict(u, protocollo=p["nome"], protocollo_sha256=reg["sha256"], ts=time.time(), modello=model,
                           area=p["area"], esito=bool(outcome), secondi=round(secs, 1), gross_j=gross,
                           net_j=energy.net(gross, base_w, secs), base_w=base_w, run_id=run_id,
                           turni=turns, controllo=gate)
                if ver:
                    row["ollama"] = ver
                campaign.append(out, row)
                print(f"  {i}/{len(plan[b])} {u['variante']} {model} su {u['compito']}: "
                      f"{'SUPERATA' if outcome else 'non superata'}, {secs:.0f} s, {row['net_j']} J netti", flush=True)
    analyse(path)


def analyse(path):
    p, reg = campaign.load(path)
    out = results_of(p)
    recs = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()] if out.exists() else []
    a = campaign.analyse(recs, p, reg["sha256"], reg)
    out.with_suffix(".analisi.json").write_text(json.dumps(a, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n" + json.dumps(a, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("azione", choices=["sorgenti", "registra", "esegui", "analizza"])
    ap.add_argument("protocollo", nargs="?")
    ap.add_argument("--blocchi", type=int, default=999, help="blocchi da eseguire in questa sessione")
    a = ap.parse_args()
    if a.azione == "sorgenti":
        print(json.dumps(local_sources(), indent=2))
        return
    if not a.protocollo:
        ap.error("serve il file del protocollo")
    path = Path(a.protocollo)
    try:
        if a.azione == "registra":
            asyncio.run(register(path))
        elif a.azione == "esegui":
            asyncio.run(run(path, a.blocchi))
        else:
            analyse(path)
    except campaign.ProtocolError as e:
        sys.exit(f"Protocollo: {e}")


if __name__ == "__main__":
    main()
