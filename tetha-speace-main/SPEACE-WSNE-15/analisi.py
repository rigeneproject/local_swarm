"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-15."""
import json
from pathlib import Path
import numpy as np

seeds = range(1801,1811)
policies = (51,52,53)
groups = "U5 B2 M2 F2 F1 T2 G2".split()
changes = [(5,1,1),(6,2,1),(10,2,0)]
values,first,details = {},{},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,g = trajectory = r["seed"],r["trial"],r["group"]
        assert trajectory not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1806 else -1))%5) for c in range(1,13) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        prefix = [a["after"] for a in rows[:5]]
        assert first.setdefault((s,t),prefix)==prefix
        index = {(a["c"],a["k"]):a for a in rows}
        last,memory,maps,streak = {},set(),{},[0]*5
        wait,theta,potential,prev = 0,.35,0.,0.
        cap,mature = int(g[-1]),[0]*5
        slots,archive = [0]*5,set()
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            scores = a["scores"]
            assert len(scores)==1+(k in archive)
            assert a["mature"]==mature[k]
            chosen = int(np.argmin(scores))
            denied = None
            if k in last and k not in archive and scores[0]>.08:
                if g not in ("U5","B2") and mature[k]<2:
                    denied = "immature"
                elif len(archive)==cap:
                    denied = "full"
                else:
                    chosen = 1
            assert denied==a["denied"]
            assert a["slot"]==chosen and a["changed"]==(chosen!=slots[k])
            assert a["created"]==(a["changed"] and k not in archive)
            if a["changed"]:
                mature[k] = 0
                slots[k] = chosen
                archive.add(k)
                memory.discard(k)
                maps.pop(k,None)
                last.pop(k,None)
                streak[k] = 0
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
            assert a["maps"]==sorted(maps)
            assert set(map(int,a["mass"]))==set(maps)
            assert all(abs(maps[int(j)]-v)<1e-4 for j,v in a["mass"].items())
            assert len(archive)==a["peak"]<=cap
            mature[k] = mature[k]+1 if last[k]<=.04 else 0
            f = a["fusion"]
            assert (f is not None)==(g in ("F1","F2","G2") and k in archive)
            if f:
                accepted = f["distance"]<=.02 and f["error"]<=.04 and f["error"]<=f["active"]+.003
                assert accepted==f["accept"]
                if accepted:
                    archive.remove(k)
                    slots[k] = 0
                    maps.pop(k,None)
                    streak[k] = 0
                    last[k] = a["merged_train"]
            assert len(archive)==a["used"]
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
                 finale=ids[-1].mean())
        for i,mse in enumerate(ids.mean(1)):
            x["ciclo"+str(i+1)]=mse

        assert sorted(archive)==r["archive"]
        x.update(ritorno=index[10,2]["before"][0],precedente=index[10,2]["old"][0],
                 dopo=index[10,2]["after"][0],scambi=sum(a["changed"] for a in rows),
                 extra=len(archive)*883,stabili=len(archive-{1,2}),
                 selettivo=int(index[10,2]["changed"] and not index[10,2]["created"]))
        for c,k,b in changes:
            x[f"prima{c}"] = index[c,k]["before"][b]
            x[f"dopo{c}"] = index[c,k]["after"][b]
        for c in range(1,13):
            x[f"stabili{c}"] = sum(a["created"] and a["k"] not in (1,2) and a["c"]==c for a in rows)
        exam = r["exam"]
        fused = [a for a in rows if a["fusion"] and a["fusion"]["accept"]]
        x.update(fusioni=len(fused),almeno=int(bool(fused)),somma_fusa=sum(a["k"]==0 for a in fused),
                 tentativi=sum(a["fusion"] is not None for a in rows),
                 picco=max(a["peak"] for a in rows),occupazione=np.mean([a["used"] for a in rows]),
                 aperture=sum(a["created"] for a in rows),
                 spurie=sum(a["created"] and a["k"] not in (1,2) for a in rows),
                 riusi=sum(a["changed"] and not a["created"] for a in rows),
                 precoci=sum(a["denied"]=="immature" for a in rows),
                 pieno=sum(a["denied"]=="full" for a in rows))
        assert x["aperture"]-len(fused)==len(archive)
        assignment = {}
        for k in (1,2):
            matrix = exam["matrices"][str(k)]
            cal = np.array(matrix["cal"])
            inside = np.array(matrix["inside"])
            assert cal.shape==inside.shape==(1+int(k in archive),2)
            assignment[k] = None
            if k in archive:
                flip = int(cal[0,1]+cal[1,0]<cal[0,0]+cal[1,1])
                assignment[k] = [flip,1-flip]
            x[f"dual{k}"] = int(k in archive and max(inside[assignment[k],[0,1]])<=.05)
        x["dual"] = x["dual1"]+x["dual2"]
        episodes = exam["choices"]
        order = [(k,b) for k,b,_,_ in episodes]
        assert details.setdefault((s,"order"),order)==order
        assert sorted(order)==[(k,b) for k in (1,2) for b in (0,1) for _ in range(16)]
        errors = []
        for k,b,j,scores in episodes:
            m = exam["matrices"][str(k)]
            assert len(scores)==1+int(k in archive) and j==np.argmin(scores)
            correct = int(assignment[k] is not None and j==assignment[k][b])
            errors.append((m["inside"][j][b],m["outside"][j][b],correct))
        x["bilanciata"],x["esterna"],x["accuratezza"] = np.mean(errors,axis=0)
        assert np.isfinite(list(x.values())).all() and s in seeds and t in policies and g in groups
        values[trajectory] = x
assert len(values)==210
print("210 traiettorie, 11340 visite e 13440 episodi verificati.")
boot=np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high=np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"


data = {g:{k:np.array([np.mean([values[s,t,g][k] for t in policies]) for s in seeds])
           for k in values[1801,51,g]} for g in groups}
report = {"gruppi":{g:{k:stats(a) for k,a in metrics.items()} for g,metrics in data.items()}}
lines = ["# WSNE-15 · Misure appaiate","",
         "Media delle tre politiche E2 entro ciascun seme, poi dei dieci semi. "
         "Intervalli descrittivi bootstrap al 95%. Le differenze sottraggono il secondo gruppo dal primo. "
         "Per la MSE è preferibile un valore basso, per la coesistenza un valore alto.",""]

def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(map(str,header))+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")

def mean(g,k):
    return data[g][k].mean()

def cells(g,keys):
    return [f"{mean(g,k):.5f}" for k in keys.split()]

def count(g,k,total):
    return round(total*mean(g,k))



table("Coesistenza ed esame a pesi congelati",
      ["Gruppo","Prodotto /30","Media /30","Totale /60","Scelte corrette /1920","MSE bilanciata","MSE esterna"],
      [[g,count(g,"dual1",30),count(g,"dual2",30),count(g,"dual",30),
        count(g,"accuratezza",1920),*cells(g,"bilanciata esterna")] for g in groups])
table("Riattivazione della media quadratica al ciclo 10",
      ["Gruppo","Prima della scelta","Dopo la scelta","Dopo 24 passi","Scambi verso archivio /30"],
      [[g,*cells(g,"precedente ritorno dopo"),count(g,"selettivo",30)] for g in groups])
table("MSE nel flusso di apprendimento",["Gruppo","Globale","Finale","Uscita","Rientro","Oblio","Recupero"],
      [[g,*cells(g,"score finale uscita rientro oblio recupero")] for g in groups])
table("MSE prima e dopo i 24 aggiornamenti per cambio",["Gruppo","5 prima","5 dopo","6 prima","6 dopo","10 prima","10 dopo"],
      [[g,*cells(g,"prima5 dopo5 prima6 dopo6 prima10 dopo10")] for g in groups])

table("Gestione delle versioni su 30 traiettorie",
      ["Gruppo","Creazioni","Su stabili","Riusi","Dinieghi maturità","Dinieghi spazio","Tentativi fusione","Fusioni","Sulla somma","Traiettorie con fusione"],
      [[g,*[count(g,k,30) for k in ("aperture","spurie","riusi","precoci","pieno","tentativi","fusioni","somma_fusa","almeno")]] for g in groups])
table("Budget dei pesi persistenti",
      ["Gruppo","Tetto","Picco osservato","Pesi finali medi","Posti medi a fine visita"],
      [[g,4735+883*int(g[-1]),4735+883*max(v["picco"] for (_,_,name),v in values.items() if name==g),
        f"{4735+mean(g,'extra'):.2f}",f"{mean(g,'occupazione'):.3f}"] for g in groups])
results = {}
for a,b in (("F2","U5"),("B2","U5"),("M2","B2"),("F2","M2"),("F1","F2"),("G2","T2")):
    d = {k:stats(data[a][k]-data[b][k]) for k in ("bilanciata","ritorno","score","accuratezza")}
    d["dual"] = stats((data[a]["dual"]-data[b]["dual"])/2)
    d["riduzione"] = 1-mean(a,"bilanciata")/mean(b,"bilanciata")
    d["vittorie"] = int(sum(data[a]["bilanciata"]<data[b]["bilanciata"]))
    results[a+" − "+b] = d
report["contrasti"] = results
table("Contrasti appaiati",["Coppia","Vittorie bilanciata /10","Δ quota coesistenza","Δ bilanciata","Δ ritorno","Δ globale"],
      [[name,d["vittorie"],*[ci(d[k]) for k in ("dual","bilanciata","ritorno","score")]] for name,d in results.items()])
d = results["F2 − U5"]
ordinary = (count("F2","dual",30)>=54 and mean("F2","accuratezza")>=.9 and
            max(d["bilanciata"]["mean"],d["ritorno"]["mean"])<=.005 and
            count("F2","spurie",30)*2<=count("U5","spurie",30))
d = results["G2 − T2"]
stress = (count("G2","almeno",30)>=24 and d["dual"]["mean"]>=.15-1e-10 and
          d["riduzione"]>=.25 and d["vittorie"]>=7 and d["score"]["mean"]<=.005)
report["criteri"] = {"ordinario":bool(ordinary),"stress":bool(stress)}
for k,v in report["criteri"].items():
    lines.append(f"Criterio {k} "+("superato." if v else "non superato.")+"\n")
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
