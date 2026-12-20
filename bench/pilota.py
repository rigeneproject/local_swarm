"""Pilota del Moderatore per le prove dal vivo.

Si collega al server e risponde alle richieste di approvazione con la regola di bench/lotto.py: approva solo un
comando python semplice dentro il workspace (niente concatenazioni, redirezioni, -c; mai un BLOCK dell'Amigdala).
Non mette in coda nulla e non scrive messaggi: guarda e decide le approvazioni. Esce quando lo swarm e' fermo e
la coda e' vuota da 25 secondi, oppure dopo --minuti.

Uso: .venv\\Scripts\\python.exe bench\\pilota.py --minuti 30
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lotto import CFG, NOTE, decide  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


async def pilota(minuti: float) -> int:
    import websockets
    t0, n_ok, n_no = time.time(), 0, 0
    url = f"ws://127.0.0.1:{CFG.get('port', 8765)}/ws"

    def log(text: str):
        print(f"[{time.time() - t0:5.0f}s] {text}", flush=True)

    async with websockets.connect(url, max_size=None) as ws:
        init = json.loads(await ws.recv())
        busy = init["state"] != "idle" or bool(init["projects"]["queue"] or init["projects"]["running"])
        idle_since = None if busy else time.time()

        async def answer(m: dict):
            nonlocal n_ok, n_no
            ok, why = decide(m["agent"], m["command"], m.get("cwd") or "", m.get("risk"))
            n_ok, n_no = n_ok + ok, n_no + (not ok)
            await ws.send(json.dumps({"type": "approve", "id": m["id"], "ok": ok, "note": "" if ok else NOTE}))
            log(f"{'approvo' if ok else 'RIFIUTO'} {m['agent']}: {m['command'][:110]}" + ("" if ok else f"  ({why})"))

        for m in init.get("approvals") or []:
            await answer(m)
        state, run, queue = init["state"], init["projects"]["running"], init["projects"]["queue"]
        while time.time() - t0 < minuti * 60:
            try:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
            except asyncio.TimeoutError:
                m = {"type": ""}
            t = m["type"]
            if t == "approval":
                await answer(m)
            elif t == "state":
                state = m.get("state", state)
            elif t == "projects":
                if m.get("running") != run:
                    log(f"progetto in corso: {m.get('running')}  coda: {m.get('queue')}")
                run, queue = m.get("running"), m.get("queue") or []
            elif t == "entry" and m["entry"].get("kind") == "system":
                log("nota: " + str(m["entry"].get("text"))[:230])
            if state == "idle" and not run and not queue:
                idle_since = idle_since or time.time()
                if time.time() - idle_since > 25:
                    break
            else:
                idle_since = None
    log(f"fine: {n_ok} approvati, {n_no} rifiutati")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pilota del Moderatore: approva solo comandi python semplici nel workspace")
    ap.add_argument("--minuti", type=float, default=30)
    raise SystemExit(asyncio.run(pilota(ap.parse_args().minuti)))
