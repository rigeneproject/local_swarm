"""Audit dei calendari e analisi appaiata WSNE-06."""
import json
from pathlib import Path
import numpy as np

seeds = range(801,811)
groups = ("F","L","I","E0","E2","E5","P","L+","I+","E2+")
conditions = ("libera","esclusa")
trials = (51,52,53)
values = {}
schedules = {}
prefixes = {}
with open("conferma.jsonl",encoding="utf-8") as source:
    for line in source:
        r = json.loads(line)
        s,c,g,t = key = r["seed"],r["cond"],r["g"],r["trial"]
        assert key not in values
        mode = g.rstrip("+")
        rows = r["blocks"]
        assert [(b["c"],b["k"]) for b in rows]==[(i,(s-1+j*(1 if s<806 else -1))%5)
            for i in range(1,11) for j in range(5) if not (5<=i<=7 and (s-1+j*(1 if s<806 else -1))%5==4)]
        u = next(i for i,b in enumerate(rows) if b["c"]==4 and b["k"]==4)
        v = next(i for i,b in enumerate(rows) if b["c"]==8 and b["k"]==4)
        prefix = [b["after"] for b in rows[:u+1]]
        # P permuta il calendario completo della propria condizione, verificato sotto.
        if g!="P":
            assert prefix==prefixes.setdefault((s,g,t),prefix)
        assert prefix[0]==prefixes.setdefault(s,prefix[0])
        last,forget,windows = {},[],[]
        for i,b in enumerate(rows):
            k = b["k"]
            eligible = set(last)-{k}
            if c=="esclusa" and u<i<v:
                eligible.discard(4)
                assert b["sine_replays"]==0
            assert b["active"]==sorted(eligible)
            if 4 not in eligible:
                assert b["sine_replays"]==0
            if k in last:
                forget.append(b["before"]-last[k])
            last[k] = b["after"]
            assert b["stored"]==20*len(last)<=100
            assert len(b["windows"])==(3 if i else 0)
            assert 0<=b["consolidated"]<=768 and (g.endswith("+") or b["consolidated"]==0)
            windows.extend(b["windows"])
        assert len(windows)==138 and len(forget)==42
        fires = [w[1] for w in windows]
        schedules[key] = fires
        potential,theta,prev,until = 0.,.35,0.,-1
        for j,(d,f,blocked,event,p,h,*q) in enumerate(windows):
            assert sum(q)==32 and min(q)>=0 and 0<=d<=1
            if mode.startswith("E"):
                potential = .6*potential+.4*d
                assert abs(potential-p)<1e-10 and abs(theta-h)<1e-10
                assert event==(min(prev,d)>=.2 and p>=h)
                assert blocked==(j<=until) and f==(event and j>until)
                if f:
                    until = j+int(mode[1])
                    potential = 0.
                theta = max(.15,min(.75,theta+(.03 if f else -.01)))
                prev = d
            elif mode!="P":
                assert f==(mode=="L" or (mode=="I" and j%4==3))
        cycles = np.array(r["cycles"])
        assert cycles.shape==(10,5)
        x = dict(score=cycles[3:].mean(),finale=cycles[-1].mean(),OOD=np.mean(r["OOD"]),
                 oblio=np.mean(forget),uscita=rows[u]["after"],rientro=rows[v]["before"],
                 pausa=rows[v]["before"]-rows[u]["after"],passo8=rows[v]["early"],
                 passo24=rows[v]["after"],impulsi=sum(fires),bloccate=sum(w[2] for w in windows),
                 impediti=sum(w[2]*w[3] for w in windows),ripassi=sum(b["sine_replays"] for b in rows[u+1:v]),
                 consolidati=sum(b["consolidated"] for b in rows)/(46*768))
        for i,a in enumerate(cycles):
            x[f"c{i+1}"] = a.mean()
        values[key] = x
assert len(values)==600
for s in seeds:
    for c in conditions:
        for t in trials:
            assert np.array_equal(schedules[s,c,"P",t],
                np.random.default_rng(s*100+t).permutation(schedules[s,c,"E2",t]))
keys = values[801,"libera","L",51].keys()
boot = np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    assert np.isfinite(a).all()
    lo,hi = np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(lo),high=float(hi),paired=a.tolist())
def ci(a):
    z = stats(a)
    return f"{z['mean']:.6f} [{z['low']:.6f}, {z['high']:.6f}]"
def vec(c,g,k,t=None):
    return np.array([np.mean([values[s,c,g,j][k] for j in (trials if t is None else [t])]) for s in seeds])
v = {(c,g):{k:vec(c,g,k) for k in keys} for c in conditions for g in groups}
report = {c:{g:{k:stats(a) for k,a in v[c,g].items()} for g in groups} for c in conditions}
lines = ["# WSNE-06 · Dieci semi di conferma", "",
         "Medie su tre politiche entro ciascun seme. Intervalli bootstrap appaiati al 95%. "
         "Score indica la MSE globale media dei cicli 4–10. Per tutti gli errori sono preferibili valori bassi.", ""]
def table(title,head,rows):
    lines.extend(["## "+title,"","| "+" | ".join(head)+" |","|"+"---|"*len(head)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")
pairs = [("E2",g) for g in ("L","I","P","F","E0","E5")]+[("I","L")]+[(g+"+",g) for g in ("L","I","E2")]
for c in conditions:
    def show(title,fields,fmt=".5f"):
        table(c.capitalize()+" · "+title,["Gruppo"]+fields,[[g]+[format(v[c,g][k].mean(),fmt) for k in fields] for g in groups])
    show("prestazioni",["score","finale","OOD","oblio"])
    show("calendari e memoria",["impulsi","bloccate","impediti","consolidati","ripassi"],".4f")
    show("seno",["uscita","rientro","pausa","passo8","passo24"])
    show("MSE per ciclo",[f"c{i}" for i in range(1,11)])
    contrasts,rows = {},[]
    for a,b in pairs:
        va,vb = v[c,a],v[c,b]
        diff = va["score"]-vb["score"]
        gain = 1-va["score"].mean()/vb["score"].mean()
        wins = int((diff<0).sum())
        contrasts[a+"-"+b] = dict(gain=gain,wins=wins,score=stats(diff),
                                   rientro=stats(va["rientro"]-vb["rientro"]))
        rows.append([a+"−"+b,f"{gain:.2%}",wins,ci(diff),f'{(va["rientro"]-vb["rientro"]).mean():.5f}'])
    consolidation = np.mean([v[c,g+"+"]["score"]-v[c,g]["score"] for g in ("L","I","E2")],axis=0)
    report[c]["contrasts"] = contrasts
    report[c]["consolidamento"] = stats(consolidation)
    table(c.capitalize()+" · confronti",["Gruppi","Riduzione","Vittorie","Δ score","Δ rientro"],rows)
    lines.extend(["Variazione media dello score con consolidamento "+ci(consolidation)+".",""])
p = report["libera"]["contrasts"]
report["primario"] = bool(all(p[k]["gain"]>=.05 and p[k]["wins"]>=7 for k in ("E2-L","E2-I","E2-P"))
                           and p["E2-L"]["rientro"]["mean"]<=.01)
report["esclusione"] = {g:{k:stats(v["esclusa",g][k]-v["libera",g][k]) for k in ("score","rientro","passo24")} for g in groups}
table("Effetto dell’esclusione del seno",["Gruppo","Δ score","Δ rientro","Δ dopo 24"],
      [[g]+[ci(v["esclusa",g][k]-v["libera",g][k]) for k in ("score","rientro","passo24")] for g in groups])
table("Score per politica",["Gruppo"]+[c+" "+str(t) for c in conditions for t in trials],
      [[g]+[f'{vec(c,g,"score",t).mean():.6f}' for c in conditions for t in trials] for g in groups])
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",newline="\n")
print("Verificate 600 traiettorie. Criterio primario:",report["primario"])
