"""FA-16: fa lavorare il Collaudatore su una tappa, fuori dal server.

Serve a provare l'agente con il modello vero senza toccare lo swarm in esecuzione. Per default lavora su una COPIA
del piano (cartella temporanea): il piano vero non cambia. Con --scrivi il criterio accettato entra nel piano vero,
come farebbe il server.

Uso:  .venv\\Scripts\\python.exe -X utf8 bench\\collauda.py dot_agi            (prossima tappa senza criterio)
      .venv\\Scripts\\python.exe -X utf8 bench\\collauda.py dot_agi --tappa DA-16 --modello qwen3-coder:30b
      .venv\\Scripts\\python.exe -X utf8 bench\\collauda.py dot_agi --scrivi
"""
from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import collaudo, projects, providers, stages  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Collaudatore fuori dal server")
    ap.add_argument("progetto")
    ap.add_argument("--tappa", help="id della tappa (default: la prima senza criterio)")
    ap.add_argument("--modello", help="modello da usare (default: il profilo dell'area in brain.json)")
    ap.add_argument("--scrivi", action="store_true", help="mette il criterio accettato nel piano vero")
    ap.add_argument("--tieni", help="cartella dove lasciare le tre parti scritte, anche se non accettate")
    args = ap.parse_args()

    cfg = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
    brain = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
    area = next(a for a in brain["areas"] if a["kind"] == "acceptance")
    ps = collaudo.settings(area.get("params"))
    prof = next(a for a in cfg["agents"] if a["name"] == ps["profile"])
    model = args.modello or (cfg.get("area_models") or {}).get(area["name"]) or prof["model"]
    ws = Path(cfg["workspace"]) if Path(cfg["workspace"]).is_absolute() else ROOT / cfg["workspace"]
    plans = ROOT / "piani"
    name = args.progetto

    plan = stages.load_plan(plans, name)
    stage = next((t for t in plan["tappe"] if (t["id"] == args.tappa if args.tappa else not t["pronta"])), None)
    if stage is None or not collaudo.can_write(stage):
        print(f"nessuna tappa da preparare ({'gia pronta o non scrivibile' if stage else 'tutte pronte'})")
        return 1
    sid = stage["id"]
    module, test_name = collaudo.names(stage)
    raw = json.loads((plans / name / stages.PLAN).read_text(encoding="utf-8"))
    facts = collaudo.context(raw, sid, ws / name, plans / name / stages.ACC_DIR, projects.brief(ws, name) or "")
    system = collaudo.system_prompt(facts, module, test_name, ps)
    print(f"tappa {sid} - {stage['titolo']}\nmodello {model}; istruzioni di {len(system)} caratteri\n")

    used = {"prompt": 0, "gen": 0, "chiamate": 0}

    async def chat(msgs):
        used["chiamate"] += 1
        if providers.is_cloud(model):
            r = await asyncio.to_thread(providers.chat, model, msgs, collaudo.SPECS, ps["num_predict"],
                                        ps["temperature"])
            used["prompt"] += r["stats"]["prompt_tokens"]
            used["gen"] += r["stats"]["gen_tokens"]
            return r["content"], r["calls"], r["stats"]["done_reason"] == "length"
        body = {"model": model, "messages": msgs, "stream": False, "keep_alive": "15m", "tools": collaudo.SPECS,
                "options": {"num_ctx": prof["num_ctx"], "num_predict": ps["num_predict"],
                            "temperature": ps["temperature"]}}
        async with httpx.AsyncClient(timeout=900) as http:
            r = (await http.post(cfg["ollama_host"] + "/api/chat", json=body)).json()
        if "error" in r:
            raise RuntimeError(r["error"])
        used["prompt"] += r.get("prompt_eval_count", 0)
        used["gen"] += r.get("eval_count", 0)
        m = r.get("message", {})
        return m.get("content", ""), m.get("tool_calls") or [], r.get("done_reason") == "length"

    async def prove(draft):
        return await asyncio.to_thread(collaudo.trial, draft, stage, ws / name, ps)

    async def on_tool(tname, a, result):
        what = a.get("parte", "")
        size = len(a.get("testo") or a.get("nuovo") or "")
        print(f"  {time.strftime('%H:%M:%S')} {tname:9s} {what:12s} {size or '':>6} -> {result.splitlines()[0][:150]}")
        if tname == collaudo.T_TRY:
            for line in result.splitlines()[1:6]:
                print("      " + line[:230])

    t0 = time.time()
    out = asyncio.run(collaudo.run(chat, prove, system, ps, on_tool=on_tool,
                                   over_budget=lambda: "budget di tempo superato" if time.time() - t0 > ps["budget_s"]
                                   else None, shrink=not providers.is_cloud(model)))
    last = out["ultima"] or {}
    print(f"\nesito: {'ACCETTATO' if out['ok'] else 'NON ACCETTATO'} - {out['perche']}")
    print(f"passi {out['passi']}, prove {out['prove']}, {time.time() - t0:.0f} s, chiamate {used['chiamate']}, "
          f"token letti {used['prompt']}, scritti {used['gen']}")
    if last:
        print(f"test {last.get('test')}, superati dal riferimento {last.get('superati')}, varianti scoperte "
              f"{last.get('scoperte')} su {last.get('varianti')}")
    if args.tieni:
        keep = Path(args.tieni)
        keep.mkdir(parents=True, exist_ok=True)
        for part, fname in (("consegna", "consegna.txt"), ("test", test_name), ("riferimento", module)):
            (keep / fname).write_text(out["draft"].get(part, ""), encoding="utf-8")
        print(f"parti scritte in {keep}")
    if not out["ok"]:
        return 2
    meta = {"modello": model, "test": last["test"], "varianti": last["varianti"], "scoperte": last["scoperte"],
            "passi": out["passi"], "prove": out["prove"]}
    if args.scrivi:
        collaudo.promote(plans, name, sid, out["draft"], meta)
        print(f"criterio scritto nel piano vero: piani/{name}/{stages.ACC_DIR}/{test_name}")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="collauda_"))
    try:                                                # prova generale della promozione, su una copia
        shutil.copytree(plans / name, tmp / name)
        collaudo.promote(tmp, name, sid, out["draft"], meta)
        copy = stages.load_plan(tmp, name)
        st = next(t for t in copy["tappe"] if t["id"] == sid)
        print(f"promozione provata su una copia del piano: tappa pronta = {st['pronta']}, origine = {st['origine']}. "
              "Il piano vero non e' cambiato (usa --scrivi per cambiarlo).")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
