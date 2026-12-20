"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-11."""
import json
from pathlib import Path
import numpy as np

seeds = range(1401,1411)
policies = (51,52,53)
groups = "D000 D001 D010 D011 D100 D101 D110 D111 D1w1 D1ww Dw1w Dwww DL FG FL F1w".split()
changes = [(5,1,1),(6,2,1),(10,2,0)]
values,first,details = {},{},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,g = key = r["seed"],r["trial"],r["group"]
        assert key not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1406 else -1))%5) for c in range(1,13) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        prefix = [a["after"] for a in rows[:10]]
        assert first.setdefault((s,t,g[0]),prefix)==prefix
        index = {(a["c"],a["k"]):a for a in rows}
        last,memory,maps,streak = {},set(),{},[0]*5
        wait,theta,potential,prev = 0,.35,0.,0.
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            limit = max(.08,3*last[k]) if k in last else None
            alarm = limit is not None and a["train_before"]>limit
            assert a["threshold"]==limit and a["alarm"]==alarm
            assert not a["restore"] and not a["residual"] and a["old_mse"] is None
            release = alarm and k in maps
            assert a["release"]==release
            if release:
                del maps[k]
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
            streak[k] = (1 if alarm else streak[k]+1) if last[k]<=.04 else 0
            assert a["streak"]==streak[k]
            save = streak[k]>=3
            assert a["save"]==save
            if save:
                maps[k]=.8*maps.get(k,0)+1
                if g[1]=="L":
                    assert 0<=a["selected"]<5 and 0<a["fraction"]<=1.00001
                    if g[0]=="F":
                        assert a["selected"]==k
            assert a["maps"]==sorted(maps)
            assert set(map(int,a["mass"]))==set(maps)
            assert all(abs(maps[int(j)]-v)<1e-4 for j,v in a["mass"].items())
        x = dict(salvataggi=sum(a["save"] for a in rows),rilasci=sum(a["release"] for a in rows),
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
        # Controllo del test della funzione visitata per ultima nel ciclo.
        for c in range(1,13):
            end = [a for a in rows if a["c"]==c][-1]
            np.testing.assert_allclose(end["after"],test[c-1,end["k"]],atol=2e-6)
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
            assert np.allclose(probe["base"],ids[c-1],atol=2e-6)
            a = np.array(probe["route"])
            assert a.shape==(5,5) and np.allclose(a.sum(1),1) and a.min()>=0
            dominant = np.array(probe["dominant"])
            damage = np.array(probe["damage"])
            main = damage[np.arange(5),dominant]
            other = (damage.sum(1)-main)/4
            if g[0]=="F":
                assert np.array_equal(a,np.eye(5)) and abs(other).max()<2e-6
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
        assert (s in seeds and t in policies and g in groups)
        strengths = np.array([a["si"] for a in rows])
        assert strengths.shape==(54,3) and np.all(strengths>=0)
        code = {"FG":"110","DL":"010","FL":"010"}.get(g,g[1:].ljust(3,"0"))
        gains = np.array([.1 if v=="w" else float(v) for v in code])
        assert (strengths[:,gains==0]==0).all()
        enabled = np.array([bool(a["protected"]) for a in rows])
        assert (strengths[~enabled]==0).all()
        restored = strengths[:,gains>0] / gains[gains>0]
        assert (restored.sum(1)<=.10001).all()
        if "0" not in code or g in ("FG","FL","DL","F1w"):
            np.testing.assert_allclose(restored.sum(1),.1*enabled,atol=.00001)
        for i in range(3):
            x[f"si{i}"] = strengths[:,i].mean()
        assert np.isfinite(list(x.values())).all()
        values[key]=x
assert len(values)==480, f"Registro incompleto ({len(values)}/480)"
print("480 traiettorie, 25920 visite, 76320 finestre verificate.")

boot=np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high=np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"


data = {g:{k:np.array([np.mean([values[s,t,g][k] for t in policies]) for s in seeds])
           for k in values[1401,51,g]} for g in groups}
report = {"gruppi":{g:{k:stats(a) for k,a in metrics.items()} for g,metrics in data.items()}}
lines = ["# WSNE-11 · Misure appaiate","",
         "Media delle tre politiche E2 entro ciascun seme, poi dei dieci semi. "
         "Intervalli descrittivi bootstrap al 95%. Le differenze sottraggono il secondo gruppo dal primo. "
         "Per la MSE è preferibile un valore basso, per la persistenza un valore alto.",""]

def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")

def mean(g,k):
    return data[g][k].mean()

def cells(g,keys):
    return [f"{mean(g,k):.5f}" for k in keys.split()]

def count(g,k,total):
    return round(total*mean(g,k))

table("Prestazioni",["Gruppo","Globale","Uscita","Rientro","Oblio","Recupero","Finale","OOD","Persistenti /90"],
      [[g,*cells(g,"score uscita rientro oblio recupero finale OOD"),count(g,"persistente",90)] for g in groups])
primary = ["score","rientro","persistente"]
def contrast(a,b):
    return {k:data[a][k]-data[b][k] for k in primary}

def summarize(d):
    return {k:stats(v) for k,v in d.items()}

def intervals(d):
    return [ci(d[k]) for k in primary]

conditional,average = {},{}
for i,label in enumerate(("Nucleo","Moduli","Instradatore"),1):
    pairs = [(g,g[:i]+"0"+g[i+1:]) for g in groups[:8] if g[i]=="1"]
    effects = [contrast(a,b) for a,b in pairs]
    for (a,b),d in zip(pairs,effects):
        conditional[label+" "+a+" − "+b] = summarize(d)
    average[label] = summarize({k:np.mean([d[k] for d in effects],axis=0) for k in primary})
for title,results in [("Attivazione media sui quattro contesti",average),
                      ("Attivazione nei singoli contesti",conditional)]:
    report[title] = results
    table(title,["Blocco","Δ globale","Δ rientro","Δ quota persistente"],
          [[name,*intervals(d)] for name,d in results.items()])

comparisons = {}
rows = []
targets = ["D1w1","D1ww","Dw1w"]
for a,b in ([(g,b) for b in ("D111","Dwww") for g in targets]
            + [("F1w","FG"),("F1w","FL"),("D111","DL"),("Dwww","D111"),("D111","FG")]):
    d = contrast(a,b)
    delta = summarize(d)
    reduction = -d["score"].mean()/mean(b,"score")
    wins = int(sum(d["score"]<0))
    passed = None
    if a in targets and b=="D111":
        passed = bool(reduction>=.1 and wins>=7 and d["rientro"].mean()<=.005
                      and count(a,"persistente",90)>=81)
    name = a+" − "+b
    comparisons[name] = dict(delta=delta,riduzione=reduction,vittorie=wins,criterio=passed)
    rows.append([name,f"{reduction:.2%}",wins,*intervals(delta),{None:"—",True:"sì",False:"no"}[passed]])
report["confronti"] = comparisons
table("Contrasti",["Coppia","Riduzione globale","Vittorie /10","Δ globale","Δ rientro","Δ quota persistente","Criterio"],rows)
table("Cambi persistenti e MSE dopo 24 passi",
      ["Gruppo","Prodotto /30","Inversione media /30","Ripristino /30","MSE prodotto","MSE inversione","MSE ripristino"],
      [[g,*[count(g,f"persistente{i}",30) for i in range(3)],*cells(g,"passo24_0 passo24_1 passo24_2")] for g in groups])
lines.append("La massa SI è la somma dei coefficienti di richiamo del blocco divisa per il numero totale di parametri, "
             "mediata sulle 54 visite incluse quelle prive di mappe. Stabilità indica la quota di funzioni con dominante invariato fra cicli 4 e 12. "
             "Il divario misura l’aumento di MSE disattivando il dominante rispetto alla media degli altri al ciclo 12.\n")
table("Massa SI e specializzazione",["Gruppo","Nucleo","Moduli","Instradatore","Dominanti al 12","Stabilità","Divario"],
      [[g,*cells(g,"si0 si1 si2 distinct12"),*(cells(g,"stabili") if g.startswith("D") else ["fissa"]),*cells(g,"gap12")] for g in groups])
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
