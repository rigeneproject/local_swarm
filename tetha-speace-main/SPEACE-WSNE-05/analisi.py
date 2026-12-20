"""Verifica e riepilogo delle traiettorie WSNE-05."""
import json
from pathlib import Path
import numpy as np
from esperimento import TEST, SEARCH, REGIMES, regulate

def load(name):
    return [json.loads(row) for row in Path(name+".jsonl").read_text().splitlines()]

policies = json.loads(Path("politiche.json").read_text())
dev = load("sviluppo")
assert len(dev)==24
for trial in SEARCH:
    rows = [r for r in dev if r["trial"]==trial]
    assert [r["i"] for r in rows]==list(range(8))
    assert all(len(r["scores"])==3 and np.mean(r["scores"])==r["score"] for r in rows)
    best = min(rows,key=lambda r:r["score"])
    assert all(best[k]==v for k,v in policies[str(trial)].items())

raw = load("conferma")
runs = {(r["seed"],r["env"],r["group"],r["search"]):r for r in raw}
assert len(raw)==len(runs)==160
values = {}
for (s,e,g,t),r in runs.items():
    rows = r["blocks"]
    assert len(rows)==47 and len(r["cycles"])==10
    assert rows[0]["after"]==runs[s,e,"A",None]["blocks"][0]["after"]
    assert r["cycles"][:3]==runs[s,"uniform",g,t]["cycles"][:3]
    assert [(b["cycle"],b["task"]) for b in rows]==[(c,(s-1+i*(1 if s<706 else -1))%5)
        for c in range(1,11) for i in range(5) if not (5<=c<=7 and (s-1+i*(1 if s<706 else -1))%5==4)]
    last,losses,quotas = {},[],[]
    offset = np.zeros(3)
    for i,b in enumerate(rows):
        k = b["task"]
        if k in last:
            losses.append(b["before"]-last[k])
        last[k] = b["after"]
        assert b["stored"]==(0 if g=="A" else 20*len(last))
        assert len(b["windows"])==(3 if i and g!="A" else 0)
        for w in b["windows"]:
            assert sum(w["q"])==32 and min(w["q"])>=0 and 0<=w["d"]<=1
            if g in ("L","F"):
                cos = np.array(w["cos"]) if g=="L" else None
                if g=="L":
                    assert np.abs(cos).max()<=1.00001
                q,offset = regulate(np.array(policies[str(t)]["genome"]),offset,w["d"],cos)
                assert q==w["q"] and np.allclose(offset,w["offset"])
            else:
                assert w["q"]==[11,10,11]
            quotas.append(w["q"])
    assert len(losses)==42
    sine = {b["cycle"]:b for b in rows if b["task"]==4}
    ids = np.array([a["ID"] for a in r["cycles"]])
    local = np.array([a["local"] for a in r["cycles"]])
    assert ids.shape==local.shape==(10,5) and np.isclose(ids[3:].mean(),r["score"])
    x = dict(score=r["score"], finale=ids[-1].mean(), OOD=np.mean(r["OOD"]), oblio=np.mean(losses),
             uscita=sine[4]["after"], rientro=sine[8]["before"], passo8=sine[8]["early"],
             passo24=sine[8]["after"], pausa=sine[8]["before"]-sine[4]["after"],
             locale=local[3:7].mean())
    for i in range(10):
        x[f"ID{i+1}"] = ids[i].mean()
        x[f"locale{i+1}"] = local[i].mean()
    for j,key in enumerate("RCH"):
        x[key] = np.mean(quotas,axis=0)[j] if quotas else 0.
    values[s,e,g,t] = x

boot = np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    assert np.isfinite(a).all()
    lo,hi = np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(lo),high=float(hi),paired=a.tolist())

def fmt(a):
    v = stats(a)
    return f"{v['mean']:.5f} [{v['low']:.5f}, {v['high']:.5f}]"

def vector(e,g,t,key):
    return np.array([values[s,e,g,t][key] for s in TEST])

groups = "AUFL"
keys = next(iter(values.values())).keys()
v = {(e,g):{k:np.mean([vector(e,g,t,k) for t in (SEARCH if g in "FL" else [None])],axis=0)
            for k in keys} for e in REGIMES for g in groups}
report = {e:{g:{k:stats(a) for k,a in v[e,g].items()} for g in groups} for e in REGIMES}
lines = ["# WSNE-05 · Risultati sui dieci semi", "",
         "A senza ripasso, U miscela fissa, F regolatore congelato, L adattamento continuo. "
         "Media delle tre ricerche entro ciascun seme per F e L. Errori quadratici medi, minori sono migliori.", ""]

def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")

for e,label in zip(REGIMES,("Distribuzione variabile","Distribuzione uniforme")):
    def show(title,fields):
        table(label+" · "+title,["Gruppo"]+fields,
              [[g]+[f"{v[e,g][k].mean():.5f}" for k in fields] for g in groups])
    show("riepilogo",["score","finale","OOD","oblio","locale","R","C","H"])
    show("seno del prodotto",["uscita","rientro","pausa","passo8","passo24"])
    show("intero dominio",["ID"+str(i) for i in range(1,11)])
    show("dominio corrente",["locale"+str(i) for i in range(1,11)])
    report[e]["L-F"] = {k:stats(v[e,"L"][k]-v[e,"F"][k]) for k in keys}

def contrast(e,t=None):
    f,l = [vector(e,g,t,"score") if t else v[e,g]["score"] for g in "FL"]
    return [e,t or "media",f"{f.mean():.5f}",f"{l.mean():.5f}",f"{1-l.mean()/f.mean():.2%}",
            int((l<f).sum()),fmt(l-f)]

table("Confronti appaiati",["Ambiente","Ricerca","F","L","Riduzione","Vittorie L","Δ L−F e intervallo 95%"],
      [contrast(e,t) for e in REGIMES for t in (*SEARCH,None)])
delta = {e:v[e,"L"]["score"]-v[e,"F"]["score"] for e in REGIMES}
effect = delta["shift"]-delta["uniform"]
report["interaction"] = stats(effect)
gain = 1-v["shift","L"]["score"].mean()/v["shift","F"]["score"].mean()
wins = int((delta["shift"]<0).sum())
cost = v["shift","L"]["rientro"]-v["shift","F"]["rientro"]
passed = bool(gain>=.05 and wins>=7 and cost.mean()<=.01)
lines += ["Differenza dei contrasti fra ambiente variabile e uniforme "+fmt(effect)+".","",
          "Differenza L−F sul seno al rientro in ambiente variabile "+fmt(cost)+".","",
          "Criterio primario "+("superato" if passed else "non superato")+".",""]
table("Risultati primari per seme",["Seme","F","L","L−F"],
      [[s]+[f"{a[i]:.5f}" for a in (v["shift","F"]["score"],v["shift","L"]["score"],delta["shift"])]
       for i,s in enumerate(TEST)])
report["primary"] = dict(gain=gain,wins=wins,cost=cost.mean(),passed=passed)
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",newline="\n")
print(report["primary"])
