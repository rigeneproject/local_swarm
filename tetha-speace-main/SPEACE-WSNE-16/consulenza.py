"""Consultazione offline di CPM01 sui soli dati disponibili alla contesa."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
digest = hashlib.sha256((root/"cpm.py").read_bytes()).hexdigest()
if digest!="f4b531cb4856ea28e54816b6a334fe87389547f8e509fd019c0417a5ac856238":
    raise ValueError("Versione CPM01 diversa da quella verificata")
sys.dont_write_bytecode = True
sys.path.insert(0,str(root))
import cpm

job = dict(role="riapprendimento",extra_mib=256,private=True,max_eta_s=30)
profiles = (("nodo-A",8,.86,1440),("nodo-B",13,.75,1040))
allowed = {(name,"FG",job["role"]) for name,*_ in profiles}


def consult(seed,trial,visit,cost):
    nodes = []
    for pos,(name,seconds,quality,energy) in enumerate(profiles):
        # Profili e code simulati. Stesso scenario per tutte le strategie.
        wait = (seed*7+trial*3+visit*11+pos*13)%41
        profile = dict(seconds=seconds*(1+cost),quality=quality,joules=energy*(1+cost))
        nodes.append(dict(id=name,model="FG",timestamp=visit,free_mib=512,wait_s=wait,
                          local=True,veto=False,profiles={job["role"]:profile}))
    advice = cpm.propose(job,nodes,allowed,{},now=visit,mode="bounded")
    assert all(r["expected_s"]<=job["max_eta_s"] for r in advice["ranking"])
    assert advice["candidate"] in ("nodo-A","nodo-B",None)
    return advice


totals = {}
audit = []
seen = set()
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        trial = json.loads(line)
        g,s,t,f = [trial[k] for k in ("group","seed","trial","flow")]
        assert (g,s,t,f) not in seen
        seen.add((g,s,t,f))
        out = totals.setdefault(g,Counter())
        for i,row in enumerate(trial["rows"]):
            contest = row["contest"]
            if contest is None:
                continue
            out["contese"] += 1
            proposals = {}
            for k,cost in contest["cost"].items():
                a = consult(s,t,i,cost)
                out[a["candidate"] or "DEFER"] += 1
                proposals[k] = dict(costo=cost,candidato=a["candidate"],
                                    eta=a["ranking"][0]["expected_s"] if a["ranking"] else None,
                                    esclusi=a["excluded"])
            victim = str(contest["loser"])
            if proposals[victim]["candidato"] is None:
                out["scarto_defer"] += 1
                if any(p["candidato"] is not None for p in proposals.values()):
                    out["alternativa"] += 1
            audit.append(dict(group=g,seed=s,trial=t,flow=f,visit=i,scarto=victim,pareri=proposals))
assert len(seen)==360
lines = ["# CPM01 · Simulazione consultiva", "",
         "Ogni contesa genera tre richieste ipotetiche indipendenti. Scarto include anche il rifiuto della nuova copia. "
         "L’ultima colonna conta gli scarti con rinvio per cui almeno una delle altre due funzioni avrebbe avuto un nodo disponibile.","",
         "| Gruppo | Contese | Nodo A | Nodo B | Rinvii | Scarti con rinvio | Con alternativa |",
         "|---|---:|---:|---:|---:|---:|---:|"]
for g,out in totals.items():
    assert out["contese"]*3==out["nodo-A"]+out["nodo-B"]+out["DEFER"]
    cells = [out[k] for k in ("contese","nodo-A","nodo-B","DEFER","scarto_defer","alternativa")]
    lines.append("| "+g+" | "+" | ".join(map(str,cells))+" |")
lines.extend(["","Il modello di costo C appartiene a [0,1]. I nodi simulati usano i profili illustrativi di CPM01. "
              "Il nodo A parte da 8 secondi, qualità 0,86 e 1440 joule. B parte da 13 secondi, qualità 0,75 e 1040 joule. "
              "Tempi ed energia sono moltiplicati per 1+C. Entrambi hanno 512 MiB disponibili per una richiesta di 256 MiB. "
              "Le attese sintetiche da 0 a 40 secondi dipendono solo da seme, politica, visita e nodo. "
              "CPM applica un limite di 30 secondi con memoria storica vuota. Nessuna esecuzione o prenotazione.",
              "", "SHA-256 del modulo CPM01 verificato in questa prova", "",digest,""])
Path("cpm.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("pareri.jsonl").write_text("".join(json.dumps(a,allow_nan=False)+"\n" for a in audit),encoding="utf-8",newline="\n")
