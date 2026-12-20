"""Audit indipendente degli stati e confronti appaiati. Richiede solo NumPy."""
import json
from pathlib import Path
import numpy as np

seeds = range(1201,1211)
policies = (51,52,53)
profiles = {"M1":(1,.04),"M2":(2,.04),"M3":(3,.04),"T":(2,.02),"W":(2,.06)}
groups = ["B"]+[p+"-"+m for p in profiles for m in "KDPR"]
changes = [(5,1,1),(6,2,1),(10,2,0)]
values,first = {},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,g = key = r["seed"],r["trial"],r["group"]
        assert key not in values
        profile,rule = g.split("-") if g!="B" else ("M1","B")
        n,tau = profiles[profile]
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1206 else -1))%5) for c in range(1,13) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        assert first.setdefault(s,rows[0]["after"])==rows[0]["after"]
        index = {(a["c"],a["k"]):a for a in rows}
        last,memory,maps,shadow,streak = {},set(),{},{},[0]*5
        wait,theta,potential,prev = 0,.35,0.,0.
        peak = 0
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            limit = max(.08,3*last[k]) if k in last else None
            alarm = limit is not None and a["train_before"]>limit
            assert a["threshold"]==limit and a["alarm"]==alarm
            check = rule=="R" and k in shadow
            assert (a["old_mse"] is not None)==check
            restore = check and a["old_mse"]<=tau and a["old_mse"]+.02<=a["train_before"]
            assert a["restore"]==restore
            if k in shadow:
                old,age = shadow.pop(k)
                if restore:
                    maps[k] = old
                elif age<4:
                    shadow[k] = (old,age+1)
            release = alarm and not restore and k in maps and rule in ("D","P","R")
            assert a["release"]==release
            if release:
                mass = maps.pop(k)
                if rule!="D":
                    shadow[k] = (mass,1)
            assert a["residual"]=={str(j):age for j,(_,age) in shadow.items()}
            assert a["protected"]==sorted(maps) and a["active"]==sorted(memory-{k})
            memory.add(k)
            if c==4 and k>=3:
                memory.remove(k)
            assert a["stored"]==20*len(memory)<=100
            if 5<=c<=7:
                assert a["stored"]==60 and set(a["active"])<={0,1,2}
            assert len(a["events"])==(3 if i else 0)
            for d,fire,blocked,eligible,v,h,*q in a["events"]:
                assert min(q)>=0 and sum(q)==32 and 0<=d<=1
                potential=.6*potential+.4*d
                assert abs(v-potential)<1e-10 and abs(theta-h)<1e-10
                assert blocked==(wait>0) and eligible==(min(prev,d)>=.2 and v>=h)
                assert fire==(eligible and not blocked)
                wait = 2 if fire else max(0,wait-1)
                theta = min(.75,max(.15,theta+(.03 if fire else -.01)))
                if fire:
                    potential=0
                prev=d
            last[k] = a["train_after"]
            streak[k] = (1 if (alarm or restore) else streak[k]+1) if last[k]<=tau else 0
            assert a["streak"]==streak[k]
            save = rule!="B" and streak[k]>=n
            assert a["save"]==save
            if save:
                maps[k]=.8*maps.get(k,0)+1
            assert a["maps"]==sorted(maps)
            assert all(abs(maps[int(j)]-v)<1e-4 for j,v in a["mass"].items())
            peak = max(peak,len(maps)+len(shadow))
        x = dict(salvataggi=sum(a["save"] for a in rows),rilasci=sum(a["release"] for a in rows),
                 ripristini=sum(a["restore"] for a in rows),previsto=int(index[10,2]["restore"]),
                 disponibile=int(index[10,2]["old_mse"] is not None),picco=peak,
                 altre_riattivazioni=sum(a["restore"] for a in rows if (a["c"],a["k"])!=(10,2)),
                 entrambe=int({3,4}<=set(rows[19]["maps"])),
                 mappe4=len(rows[19]["maps"]),prima=np.mean([a["after"][0] for a in rows[:5]]))
        for name,cycle,stage in [("uscita",4,"after"),("rientro",8,"before"),("recupero",8,"after")]:
            x[name] = np.mean([index[cycle,k][stage][0] for k in (3,4)])
        x["oblio"] = x["rientro"]-x["uscita"]
        for k in (3,4):
            x[f"rientro{k}"] = index[8,k]["before"][0]
            x[f"mappa{k}"] = int(k in rows[19]["maps"])
        test = np.array(r["cycles"])
        assert test.shape==(12,5,2)
        truth = np.zeros((12,5),dtype=int)
        truth[4:,1]=1
        truth[5:9,2]=1
        ids = np.take_along_axis(test,truth[:,:,None],axis=2).squeeze(2)
        x.update(score=ids[4:].mean(),somma=ids[4:,0].mean(),attive=ids[4:7,:3].mean(),
                 finale=ids[-1].mean(),OOD=np.array(r["external"])[np.arange(5),truth[-1]].mean())
        for i,mse in enumerate(ids.mean(1)):
            x["ciclo"+str(i+1)]=mse
        for j,(c,k,nxt) in enumerate(changes):
            a = index[c,k]
            later = index[c+1,k]["before"]
            before = a["before"]
            after = a["after"]
            def success(pair):
                return int(before[1-nxt]<=.05 and pair[nxt]<=min(.05,.25*before[nxt])
                           and pair[1-nxt]-before[1-nxt]>=.10)
            x[f"iniziale{j}"] = int(before[1-nxt]<=.05)
            x[f"nuova{j}"] = before[nxt]
            x[f"passo8_{j}"] = a["early"][nxt]
            x[f"passo24_{j}"] = after[nxt]
            x[f"successiva{j}"] = later[nxt]
            x[f"persistente{j}"] = success(after)*success(later)
            x[f"successo{j}"] = success(after)
        x["modifica"] = (x["passo24_0"]+x["passo24_1"])/2
        x["ritorno"] = x["passo24_2"]
        for metric in ("iniziale","successo","persistente"):
            x[metric] = np.mean([x[metric+str(j)] for j in range(3)])
        assert np.isfinite(list(x.values())).all()
        values[key]=x
assert len(values)==630
print("Controllate 630 traiettorie, 34020 visite, 100170 finestre.")

boot=np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high=np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"

lines = ["# WSNE-09 · Misure appaiate", "",
         "Errori quadratici medi sulle tre politiche entro seme e poi sui dieci semi. "
         "Intervalli descrittivi al 95% da bootstrap appaiato. Per le differenze il primo gruppo è il minuendo.", ""]
def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")

vectors = {g:{k:np.array([np.mean([values[s,t,g][k] for t in policies]) for s in seeds])
              for k in values[1201,51,g]} for g in groups}
for a,subset in [(p,[p+"-"+m for m in "KDPR"]) for p in profiles]+[(m,[p+"-"+m for p in profiles]) for m in "KDPR"]:
    vectors[a]={k:np.mean([vectors[g][k] for g in subset],axis=0) for k in vectors["B"]}
metrics = {g:{k:stats(a) for k,a in vec.items()} for g,vec in vectors.items()}
def mean(g,k):
    return metrics[g][k]["mean"]
def show(title,fields,subset=groups,fmt=".5f"):
    table(title,["Gruppo"]+fields,[[g]+[format(mean(g,k),fmt) for k in fields] for g in subset])
comparisons={}
def contrast(a,b,metric,cost):
    diffs = {k:stats(v-vectors[b][k]) for k,v in vectors[a].items()}
    gain = 1-mean(a,metric)/mean(b,metric)
    wins = int(sum(z<0 for z in diffs[metric]["paired"]))
    delta = diffs[cost]["mean"]
    comparisons[a+"/"+b]=dict(diff=diffs,metric=metric,gain=gain,wins=wins,cost=delta)
    return [a+" / "+b,metric,f"{gain:.2%}",wins,ci(diffs[metric]),cost,f"{delta:+.5f}"]
rows=[]
for a,b,metric,cost,cut in [("M2-D","M1-D","score","rientro",.1),
                             ("M3-D","M1-D","score","rientro",.1),
                             ("M2-P","M2-D","rientro","modifica",.05),
                             ("M2-R","M2-P","ritorno","score",.1)]:
    result=contrast(a,b,metric,cost)
    z=comparisons[a+"/"+b]
    z["passed"]=bool(z["gain"]>=cut and z["wins"]>=7 and z["cost"]<=.005)
    rows.append(result+["sì" if z["passed"] else "no"])
head=["Contrasto","Misura","Riduzione","Vittorie /10","Δ e intervallo 95%","Costo su","Δ costo"]
table("Criteri primari",head+["Superato"],rows)
show("Medie marginali",["score","prima","uscita","rientro","oblio","modifica","ritorno","persistente"],list(profiles)+list("KDPR"))
show("Prestazioni complessive",["score","prima","somma","attive","finale","OOD"])
show("Conservazione",["uscita","rientro","oblio","recupero","rientro3","rientro4"])
table("Maturazione e riattivazioni",["Gruppo","Mappe al 4°","Diff. /30","Seno /30","Entrambe /30",
      "Rilasci medi","Copie idonee al test /30","Ripristini previsti /30","Altri ripristini totali","Picco coppie SI"],
      [[g,f'{mean(g,"mappe4"):.2f}']+[round(30*mean(g,k)) for k in ("mappa3","mappa4","entrambe")]+
       [f'{mean(g,"rilasci"):.2f}']+[round(30*mean(g,k)) for k in ("disponibile","previsto","altre_riattivazioni")]+
       [max(values[s,t,g]["picco"] for s in seeds for t in policies)] for g in groups])
show("Errori dopo 24 passi sui cambi",["passo24_0","passo24_1","modifica","ritorno","successiva2"])
table("Sostituzione delle risposte",["Gruppo","Vecchia acquisita /90","Successi /90","Persistenti /90",
     "Prodotto /30","Inversione media /30","Ripristino media /30"],
     [[g]+[round(90*mean(g,k)) for k in ("iniziale","successo","persistente")]+
      [round(30*mean(g,"persistente"+str(j))) for j in range(3)] for g in groups])
table("Contrasti secondari",head,[contrast(a,b,k,"rientro") for a,b,k in
      [("T","M2","score"),("W","M2","score"),("M2","M1","score"),("M3","M1","score"),
       ("P","D","score"),("R","P","ritorno"),("D","K","score")]+
       [(p+"-R",p+"-P","ritorno") for p in profiles if p!="M2"]]+
       [contrast(g,"B","score","rientro") for g in groups[1:]])
show("MSE per ciclo",["ciclo"+str(i) for i in range(1,13)],fmt=".4f")
absolute = {g:mean(g,"uscita")<=.05 and mean(g,"oblio")<=.01 for g in groups}
lines.append("Conservazione assoluta superata da "+(", ".join(g for g in groups if absolute[g]) or "nessun gruppo")+".\n")
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(dict(metrics=metrics,contrasts=comparisons,absolute=absolute),
    indent=2,allow_nan=False)+"\n",newline="\n")
