"""Audit dei dati e confronto entro seme WSNE-07. Richiede solo NumPy."""
import json
from pathlib import Path
import numpy as np

seeds = range(1001,1011)
targets = (3,4)
trials = (51,52,53)
groups = ("B","EWC","EWC-P","SI","SI-P","LOC","LOC-P","LOC-U")
params = json.loads(Path("intensita.json").read_text())
dev = [json.loads(x) for x in Path("sviluppo.jsonl").read_text().splitlines()]
assert len(dev)==162
grid = {}
for g in params:
    grid[g] = {}
    for rate in ([.1,1.,10.] if g=="LOC" else [.001,.01,.1]):
        records = [r for r in dev if r["strength"]==rate and r["g"]==g]
        assert {(r["seed"],r["target"],r["trial"]) for r in records}=={
            (s,k,t) for s in range(901,904) for k in targets for t in trials}
        grid[g][rate] = np.mean([r["return_mse"]+r["other"] for r in records])
    assert min(grid[g],key=grid[g].get)==params[g]

v,starts = {},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,k,t,g = key = r["seed"],r["target"],r["trial"],r["g"]
        assert key not in v and r["strength"]==params.get(g.split("-")[0],0.)
        rows = r["blocks"]
        u = next(i for i,b in enumerate(rows) if b["c"]==4 and b["k"]==k)
        back = u+17
        assert rows[back]["c"]==8 and rows[back]["k"]==k
        assert rows[:u+1]==starts.setdefault((s,k,t),rows[:u+1])
        assert len(rows)==47 and len(r["cycles"])==10
        active = set()
        events = []
        for i,b in enumerate(rows):
            assert b["active"]==sorted(active-{b["k"]})
            if i==u:
                active.remove(k)
            else:
                active.add(b["k"])
            assert b["stored"]==20*len(active)<=100
            if u<i<back:
                assert b["k"]!=k and k not in b["active"] and b["replay"]==0 and b["stored"]==80
            events.extend(b["events"])
        assert len(events)==138
        until = -1
        pot,theta,prev = 0.,.35,0.
        for j,(d,f,blocked,eligible,p,h,*q) in enumerate(events):
            assert min(q)>=0 and sum(q)==32 and 0<=d<=1
            pot = .6*pot+.4*d
            assert np.isclose(pot,p) and np.isclose(theta,h)
            assert eligible==(min(prev,d)>=.2 and p>=h) and blocked==(j<=until)
            assert f==(eligible and not blocked)
            if f:
                until = j+2
                pot = 0.
            theta = max(.15,min(.75,theta+(.03 if f else -.01)))
            prev = d
        def other(name):
            return np.delete([c[name] for c in r["cycles"][4:7]],k,axis=1).mean()
        assert np.isclose(r["other"],other("ID"))
        x = dict(uscita=rows[u]["after"],rientro=r["return_mse"],altre=other("ID"),
                 locale=other("local"),oblio=r["return_mse"]-rows[u]["after"],
                 passo8=rows[back]["early"],passo24=rows[back]["after"],
                 finale=np.mean(r["cycles"][-1]["ID"]),OOD=np.mean(r["OOD"]),
                 spostamento=r["displacement"],impulsi=sum(e[1] for b in rows[u+1:back] for e in b["events"]))
        assert np.isfinite(list(x.values())).all()
        v[key] = x
assert len(v)==480
boot = np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    lo,hi = np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(lo),high=float(hi),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"

lines = ["# WSNE-07 · Risultati sui dieci semi", "",
         "Errori quadratici medi. Le differenze sottraggono il secondo gruppo dal primo. "
         "Intervalli descrittivi al 95% da bootstrap appaiato. I gruppi P usano importanze permutate.", ""]
def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")

table("Sviluppo",["Metodo","Intensità","J medio","Scelta"],
      [[g,str(rate),f"{val:.6f}","sì" if params[g]==rate else ""] for g in grid for rate,val in grid[g].items()])
report = {}
for name,ks in [("Media",targets),("Differenza assoluta",[3]),("Seno del prodotto",[4])]:
    vectors = {g:{field:np.array([np.mean([v[s,k,t,g][field] for k in ks for t in trials])
                         for s in seeds]) for field in next(iter(v.values()))} for g in groups}
    metrics = {g:{field:stats(a) for field,a in vals.items()} for g,vals in vectors.items()}
    contrast = {}
    def show(title,fields):
        table(name+" · "+title,["Gruppo"]+fields,[[g]+[f"{vectors[g][k].mean():.6f}" for k in fields] for g in groups])
    show("conservazione e recupero",["uscita","rientro","oblio","passo8","passo24"])
    show("altre competenze e rete",["altre","locale","finale","OOD","spostamento","impulsi"])
    rows = []
    for g,b in [(g,b) for g in params for b in ("B",g+"-P")]+[("LOC","LOC-U"),("EWC","SI"),("LOC","EWC")]:
        d = {k:stats(vec-vectors[b][k]) for k,vec in vectors[g].items()}
        gain = 1-vectors[g]["rientro"].mean()/vectors[b]["rientro"].mean()
        wins = int(sum(a<0 for a in d["rientro"]["paired"]))
        contrast[g+"/"+b] = dict(diff=d,gain=gain,wins=wins)
        rows.append([g+" / "+b,f"{gain:.2%}",wins,ci(d["rientro"]),ci(d["altre"])])
    table(name+" · contrasti",["Gruppi","Riduzione","Vittorie","Δ rientro","Δ altre"],rows)
    passed = {}
    for g in params:
        a,p = contrast[g+"/B"],contrast[g+"/"+g+"-P"]
        passed[g] = bool(a["gain"]>=.1 and p["gain"]>=.05 and min(a["wins"],p["wins"])>=7
                         and a["diff"]["altre"]["mean"]<=.005)
    absolute = {g:metrics[g]["uscita"]["mean"]<=.05 and metrics[g]["oblio"]["mean"]<=.01 for g in groups}
    report[name] = dict(metrics=metrics,contrasts=contrast,primary=passed,absolute=absolute)
    print(name,passed,absolute)
    if name=="Media":
        table("Rientro per seme",["Gruppo"]+list(map(str,seeds)),
              [[g]+[f"{x:.5f}" for x in vectors[g]["rientro"]] for g in groups])
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",newline="\n")
