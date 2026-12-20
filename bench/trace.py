"""Ricostruisce un compito dal registro eventi (RF-03).

Uso: python bench\\trace.py sessions\\events_<data>.jsonl [trace_id]
Senza trace_id elenca i compiti del file. Stampa la catena dei messaggi, i turni e gli strumenti in ordine,
e segnala i buchi (messaggi con parent_id mancante).
"""
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from core.events import chain_problems, load, trace  # noqa: E402


def hhmmss(ts):
    return datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def main():
    evs = load(Path(sys.argv[1]))
    if len(sys.argv) < 3:
        seen = {}
        for e in evs:
            if e.get("trace_id") and e["trace_id"] not in seen:
                seen[e["trace_id"]] = e
        for tid, e in seen.items():
            first = next((x for x in evs if x.get("trace_id") == tid and x["ev"] == "sent"), None)
            txt = (first["env"]["content"] if first else "")[:80].replace("\n", " ")
            print(tid, hhmmss(e["ts"]), txt)
        return
    tid = sys.argv[2]
    tr = trace(evs, tid)
    for e in tr:
        if e["ev"] in ("sent", "dropped", "invalid", "undelivered"):
            env = e["env"]
            c = env.get("content")
            c = (c if isinstance(c, str) else str(c))[:90].replace("\n", " ")
            extra = f" [{e.get('reason') or e.get('edge') or ''}]"
            print(f"{hhmmss(e['ts'])} {e['ev']:11} {env.get('type', '?'):8} {env.get('from')} -> {env.get('to')}{extra} | {c}")
        elif e["ev"] == "turn":
            print(f"{hhmmss(e['ts'])} turn        {e['agent']} ({e['model']}) {e['seconds']} s, {e['chars']} caratteri")
        elif e["ev"] == "tool":
            print(f"{hhmmss(e['ts'])}   tool      {e['tool']}({e['args'][:60]}) -> {e['result'][:60]!r}")
        else:
            print(f"{hhmmss(e['ts'])} {e['ev']:11} {e.get('text', '')} {e.get('esito', '')}")
    probs = chain_problems(tr)
    print("catena integra" if not probs else "PROBLEMI: " + "; ".join(probs))


if __name__ == "__main__":
    main()
