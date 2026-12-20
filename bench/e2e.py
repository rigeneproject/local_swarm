"""Test end-to-end headless: invia un compito, approva i comandi 'python ...', registra eventi e picchi risorse."""
import asyncio, json, sys, time
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parent.parent

TASK = sys.argv[1] if len(sys.argv) > 1 else (
    "Create a small Python CLI in folder 'todo_cli': todo.py that stores tasks in todo.json with commands "
    "add/list/done, plus test_todo.py with a few unittest tests. Run the tests and make sure they pass.")


async def main():
    peak = {"ram_used_gb": 0, "vram_used_gb": 0, "swap_pct": 0}
    min_free = 99
    t0 = time.time()
    async with websockets.connect("ws://127.0.0.1:" + str(json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8")).get("port", 8765)) + "/ws", max_size=None) as ws:
        await ws.recv()  # init
        await ws.send(json.dumps({"type": "message", "text": TASK, "target": "auto"}))
        started = False
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), timeout=1800))
            t = m["type"]
            el = f"[{time.time() - t0:6.0f}s]"
            if t == "stats":
                s = m["stats"]
                for k in peak:
                    peak[k] = max(peak[k], s.get(k, 0))
                min_free = min(min_free, s["ram_free_gb"])
            elif t == "state":
                if m["state"] == "running":
                    started = True
                if m["detail"]:
                    print(el, "STATE", m["state"], m["detail"], flush=True)
                if started and m["state"] == "idle":
                    break
            elif t == "tool_call":
                a = {k: (v if len(str(v)) < 80 else str(v)[:80] + "...") for k, v in m["args"].items()}
                print(el, "TOOL", m["name"], a, flush=True)
            elif t == "tool_result":
                print(el, "  ->", m["result"][:200].replace("\n", " | "), flush=True)
            elif t == "approval":
                ok = m["command"].strip().lower().startswith(("python", "py ", "pytest", "cd ", "dir", "ls", "type", "get-"))
                print(el, "APPROVAL", ok, m["command"], flush=True)
                await ws.send(json.dumps({"type": "approve", "id": m["id"], "ok": ok,
                                          "note": "" if ok else "Usa solo comandi python per i test."}))
            elif t == "llm_stats":
                print(el, "LLM", m["stats"], flush=True)
            elif t == "entry":
                e = m["entry"]
                if e["kind"] == "agent":
                    print(el, f"=== {e['agent']}: {e['text'][:600]}", flush=True)
                elif e["kind"] == "system":
                    print(el, "SYS", e["text"], flush=True)
    print("PEAK", peak, "MIN_FREE_RAM_GB", min_free, "TOTAL_S", round(time.time() - t0))


asyncio.run(main())
