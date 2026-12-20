"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-10."""
import json
from pathlib import Path
import numpy as np

seeds = range(1301,1311)
policies = (51,52,53)
groups = ("S0","SG","I0","IL","F0","FG","FL","FR","U0","D0","DG","DL","DR")
changes = [(5,1,1),(6,2,1),(10,2,0)]
values,first,details = {},{},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,g = key = r["seed"],r["trial"],r["group"]
        assert key not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1306 else -1))%5) for c in range(1,13) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        prefix = [a["after"] for a in rows[:10]]
        assert first.setdefault((s,t,g[0]),prefix)==prefix
        index = {(a["c"],a["k"]):a for a in rows}
        last,memory,maps,shadow,streak = {},set(),{},{},[0]*5
        wait,theta,potential,prev = 0,.35,0.,0.
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            limit = max(.08,3*last[k]) if k in last else None
            alarm = limit is not None and a["train_before"]>limit
            assert a["threshold"]==limit and a["alarm"]==alarm
            check = g[1]=="R" and k in shadow
            assert (a["old_mse"] is not None)==check
            restore = check and a["old_mse"]<=.04 and a["old_mse"]+.02<=a["train_before"]
            assert a["restore"]==restore
            if k in shadow:
                old,age = shadow.pop(k)
                if restore:
                    maps[k] = old
                elif age<4:
                    shadow[k] = (old,age+1)
            release = alarm and not restore and k in maps
            assert a["release"]==release
            if release:
                mass = maps.pop(k)
                if g[1]=="R":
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
            streak[k] = (1 if (alarm or restore) else streak[k]+1) if last[k]<=.04 else 0
            assert a["streak"]==streak[k]
            save = g[1]!="0" and streak[k]>=3
            assert a["save"]==save
            if save:
                maps[k]=.8*maps.get(k,0)+1
                if g[1] in "LR":
                    assert 0<=a["selected"]<5 and 0<a["fraction"]<=1.00001
                    if g[0] in "IF":
                        assert a["selected"]==k
            assert a["maps"]==sorted(maps)
            assert all(abs(maps[int(j)]-v)<1e-4 for j,v in a["mass"].items())
        x = dict(salvataggi=sum(a["save"] for a in rows),rilasci=sum(a["release"] for a in rows),
                 ripristini=sum(a["restore"] for a in rows),previsto=int(index[10,2]["restore"]),
                 entrambe=int({3,4}<=set(rows[19]["maps"])),impulsi=sum(ev[1] for a in rows for ev in a["events"]))
        for name,cycle,stage in [("uscita",4,"after"),("rientro",8,"before"),("recupero",8,"after")]:
            x[name] = np.mean([index[cycle,k][stage][0] for k in (3,4)])
        x["oblio"] = x["rientro"]-x["uscita"]
        for k in (3,4):
            x[f"rientro{k}"] = index[8,k]["before"][0]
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
            x[f"passo24_{j}"] = after[nxt]
            x[f"persistente{j}"] = success(after)*success(later)
            x[f"successo{j}"] = success(after)
        for metric in ("iniziale","successo","persistente"):
            x[metric] = np.mean([x[metric+str(j)] for j in range(3)])
        for c in (4,12):
            probe = r["probes"][str(c)]
            if g[0]=="S":
                assert probe is None
                continue
            assert np.allclose(probe["base"],ids[c-1],atol=2e-6)
            a = np.array(probe["route"])
            assert a.shape==(5,5) and np.allclose(a.sum(1),1) and a.min()>=0
            dominant = np.array(probe["dominant"])
            damage = np.array(probe["damage"])
            main = damage[np.arange(5),dominant]
            other = (damage.sum(1)-main)/4
            if g[0] in "IF":
                assert np.array_equal(a,np.eye(5)) and abs(other).max()<2e-6
            if g=="U0":
                assert np.allclose(a,.2) and max(map(abs,probe["uniform"]))<2e-6
            x[f"distinct{c}"] = len(set(dominant.tolist()))
            x[f"mass{c}"] = a[np.arange(5),dominant].mean()
            x[f"spread{c}"] = np.mean(probe["spread"])
            x[f"distance{c}"] = np.mean([np.abs(a[i]-a[j]).sum()/2 for i in range(5) for j in range(i)])
            x[f"dominante{c}"] = main.mean()
            x[f"altri{c}"] = other.mean()
            x[f"gap{c}"] = (main-other).mean()
            x[f"uniforme{c}"] = np.mean(probe["uniform"])
            details[s,t,g,c] = dominant
        if g[0]=="D":
            x["stabili"] = np.mean(details[s,t,g,4]==details[s,t,g,12])
        assert np.isfinite(list(x.values())).all()
        values[key]=x
assert len(values)==390
print("390 traiettorie, 21060 visite, 62010 finestre verificate.")

boot=np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high=np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"

lines = ["# WSNE-10 · Confronti appaiati", "",
         "Medie sulle tre politiche entro seme e poi sui dieci semi. Intervalli bootstrap descrittivi al 95%. "
         "Il primo gruppo è il minuendo. Per la MSE valori inferiori sono migliori.", ""]
def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")

vectors = {g:{k:np.array([np.mean([values[s,t,g][k] for t in policies]) for s in seeds])
              for k in values[1301,51,g]} for g in groups}
metrics = {g:{k:stats(a) for k,a in vec.items()} for g,vec in vectors.items()}
def mean(g,k):
    return metrics[g][k]["mean"]
def show(title,fields,subset=groups,fmt=".5f"):
    table(title,["Gruppo"]+fields,[[g]+[format(mean(g,k),fmt) for k in fields] for g in subset])
comparisons={}
def contrast(a,b,metric,cost,cut=None):
    diffs = {k:stats(v-vectors[b][k]) for k,v in vectors[a].items() if k in vectors[b]}
    gain = 1-mean(a,metric)/mean(b,metric)
    wins = int(sum(z<0 for z in diffs[metric]["paired"]))
    delta = diffs[cost]["mean"]
    passed = None if cut is None else bool(gain>=cut and wins>=7 and delta<=.005)
    comparisons[a+"/"+b]=dict(diff=diffs,metric=metric,gain=gain,wins=wins,cost=delta,passed=passed)
    return [a+" / "+b,metric,f"{gain:.2%}",wins,ci(diffs[metric]),cost,f"{delta:+.5f}"]+([] if cut is None else ["sì" if passed else "no"])
head=["Contrasto","Misura","Riduzione","Vittorie /10","Δ e intervallo 95%","Costo su","Δ costo"]
table("Criteri primari",head+["Superato"],
      [contrast(a,"S0","rientro","score",.2) for a in ("I0","F0")]+
      [contrast("D0",b,"score","rientro",.05) for b in ("U0","F0")]+
      [contrast(a,b,"score","rientro",.1) for a,b in (("FL","FG"),("DL","DG"))])
show("Errori",["score","somma","attive","finale","OOD"])
show("Conservazione e recupero",["uscita","rientro","oblio","recupero","rientro3","rientro4"])
table("Sostituzione delle risposte",["Gruppo","Vecchia acquisita /90","Successi /90","Persistenti /90",
     "Prodotto /30","Inversione media /30","Ripristino media /30"],
     [[g]+[round(90*mean(g,k)) for k in ("iniziale","successo","persistente")]+
      [round(30*mean(g,"persistente"+str(j))) for j in range(3)] for g in groups])
show("Regolazione per traiettoria",["impulsi","salvataggi","rilasci","ripristini","previsto","entrambe"],fmt=".3f")
for c in ("4","12"):
    table("Specializzazione al ciclo "+c,["Gruppo","Distinti","Peso","Dispersione","Distanza","Δ dominante","Δ altri","Divario e intervallo","Δ uniforme"],
          [[g]+[f"{mean(g,k+c):.5f}" for k in ("distinct","mass","spread","distance","dominante","altri")]+
           [ci(metrics[g]["gap"+c]),ci(metrics[g]["uniforme"+c])] for g in groups if g[0]!="S" and g!="U0"])
table("Contrasti secondari",head,[contrast(a,b,"score","rientro") for a,b in
      [("D0","S0"),("F0","I0"),("SG","S0"),("IL","I0"),("FG","F0"),("FL","F0"),("DG","D0"),("DL","D0"),
       ("FR","FL"),("DR","DL"),("DL","SG"),("FL","SG")]])
show("Cambi di regola dopo 24 aggiornamenti",["passo24_0","passo24_1","passo24_2"])
show("MSE per ciclo",["ciclo"+str(i) for i in range(1,13)],fmt=".4f")
special = mean("D0","distinct12")>=3 and metrics["D0"]["gap12"]["low"]>0
absolute = {g:mean(g,"uscita")<=.05 and mean(g,"oblio")<=.01 for g in groups}
lines.append("Conservazione assoluta superata da "+(", ".join(g for g in groups if absolute[g]) or "nessun gruppo")+".\n")
lines.append("Criterio di specializzazione D0 "+("superato" if special else "non superato")+".\n")
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(dict(metrics=metrics,contrasts=comparisons,absolute=absolute,special=special),
    indent=2,allow_nan=False)+"\n",newline="\n")
