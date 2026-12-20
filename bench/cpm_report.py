"""F2-07: confronto fra i pareri di CPM01 e le scelte reali, dai registri eventi delle sessioni.

Per ogni area: quanti pareri, quante volte CPM01 era d'accordo con il modello usato, cosa proponeva quando no.
Per ogni compito con verdetto: esito del controllo dei test e cosa avrebbe scelto CPM01.
In fondo la memoria appresa (memory/cpm01.json): qualita', secondi e joule medi per modello e area.
Uso: python bench\\cpm_report.py [--since AAAA-MM-GG]
"""
import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def events(since: float):
    for p in sorted((ROOT / "sessions").glob("events_*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                if e.get("ts", 0) >= since:
                    yield e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-18")
    a = ap.parse_args()
    since = time.mktime(time.strptime(a.since, "%Y-%m-%d"))
    pareri = defaultdict(list)
    compiti = []
    for e in events(since):
        if e["ev"] == "cpm" and e.get("status") == "PROPOSAL":
            pareri[e["area"]].append(e)
        elif e["ev"] == "cpm_learn":
            compiti.append(e)
    print("Pareri per area")
    for area, ps in pareri.items():
        agree = sum(p["agree"] for p in ps)
        alt = Counter(p["candidate"] for p in ps if not p["agree"])
        print(f"  {area}: {len(ps)} pareri, d'accordo {agree} ({100 * agree / len(ps):.0f}%), "
              f"altrimenti proponeva {dict(alt) or '-'}")
    con = [c for c in compiti if c.get("verified") is not None]
    print(f"\nCompiti con verdetto: {len(con)} (superati {sum(c['verified'] for c in con)}), "
          f"senza verdetto: {len(compiti) - len(con)}")
    mem = json.loads((ROOT / "memory" / "cpm01.json").read_text(encoding="utf-8")) \
        if (ROOT / "memory" / "cpm01.json").exists() else {"memory": {}}
    for title, table in (("Memoria appresa dai compiti reali (media mobile CPM01)", mem["memory"]),
                         ("Prove in differita (tabella a parte: contano solo come limite prudente)", mem.get("replay", {}))):
        print(f"\n{title}")
        for k, row in table.items():
            node, model, area = json.loads(k)
            j = f"{row['joules']:.0f} J" if "joules" in row else "- J"
            print(f"  {area:12} {model:24} qualita' {row['quality']:.2f}  {row['seconds']:.0f} s  {j}  ({row['count']} esiti)")
        if not table:
            print("  nessun esito")


main()
