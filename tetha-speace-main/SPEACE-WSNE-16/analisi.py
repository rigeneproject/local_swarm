"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-16."""
import json
from pathlib import Path
import numpy as np

seeds = range(1901,1911)
policies = (51,52,53)
groups = "KEEP LRU LFU COST UTIL MIX".split()
flows = ("PM","MP")
values,first,details = {},{},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,flow,g = trajectory = r["seed"],r["trial"],r["flow"],r["group"]
        assert trajectory not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1906 else -1))%5) for c in range(1,17) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        prefix = [a["after"] for a in rows[:5]]
        assert first.setdefault((s,t),prefix)==prefix
        index = {(a["c"],a["k"]):a for a in rows}
        last,memory,maps,streak = {},set(),{},[0]*5
        wait,theta,potential,prev = 0,.35,0.,0.
        cap,mature = 2,[0]*5
        slots,archive = [0]*5,set()
        # Ricostruzione delle statistiche senza chiamare il controllore.
        current,cached = [(-1,0)]*5,{}
        costs,utility = {},[0.]*5
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            scores = a["scores"]
            assert len(scores)==1+(k in archive)
            assert a["mature"]==mature[k]
            chosen = int(np.argmin(scores))
            signal = scores[slots[k]]
            assert signal==a["signal"]
            contest = a["contest"]
            denied = None
            expected = k in last and k not in archive and scores[0]>.08 and mature[k]>=2 and len(archive)==cap
            assert expected==(contest is not None)
            if k in last and k not in archive and scores[0]>.08:
                if mature[k]<2:
                    denied = "immature"
                elif len(archive)==cap:
                    pool = dict(cached)
                    pool[k] = current[k]
                    p = np.mean([b["signal"]>.08 for b in rows[max(0,i-10):i]])
                    assert contest["p"]==p and len(pool)==3
                    assert set(map(int,contest["bids"]))==set(pool)
                    computed = {}
                    for j,(when,hits) in pool.items():
                        assert contest["cost"][str(j)]==costs[j]
                        combined = .75/(5+i-when)+.15*hits/(hits+3)
                        combined += .5*costs[j]+.2*utility[j]+.25*p*(utility[j]-costs[j])
                        computed[j] = dict(KEEP=0,LFU=hits,LRU=when,COST=costs[j],
                                           UTIL=utility[j],MIX=combined)[g]
                        assert abs(computed[j]-contest["bids"][str(j)])<1e-10
                    victim = k if g=="KEEP" else min(pool,key=lambda j:(computed[j],pool[j][0],j))
                    assert victim==contest["loser"]
                    if victim==k:
                        denied = "full"
                    else:
                        chosen = 1
                        slots[victim] = 0
                        archive.remove(victim)
                        del cached[victim]
                else:
                    chosen = 1
            assert denied==a["denied"]
            assert a["slot"]==chosen and a["changed"]==(chosen!=slots[k])
            assert a["created"]==(a["changed"] and k not in archive)
            if a["changed"]:
                current[k],cached[k] = cached.get(k,(-1,0)),current[k]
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
            assert (f is not None)==(k in archive)
            if f:
                accepted = f["distance"]<=.02 and f["error"]<=.04 and f["error"]<=f["active"]+.003
                assert accepted==f["accept"]
                if accepted:
                    archive.remove(k)
                    slots[k] = 0
                    maps.pop(k,None)
                    streak[k] = 0
                    last[k] = a["merged_train"]
            if k not in archive:
                cached.pop(k,None)
            assert set(cached)==archive and len(archive)==a["used"]
            if k in costs:
                reward = min(signal/.25,1)*max(0,1-a["train_after"]/.08)
                utility[k] = .65*utility[k]+.35*reward
            if k not in costs or (signal>.08 and (not a["changed"] or a["created"])):
                v8 = a["train8"]/(a["train8"]+.02)
                costs[k] = (costs.get(k,v8)+v8)/2
            current[k] = i,current[k][1]+1
        x = dict(salvataggi=sum(a["save"] for a in rows),rilasci=sum(a["release"] for a in rows),
                 entrambe=int({3,4}<=set(rows[19]["maps"])),impulsi=sum(ev[1] for a in rows for ev in a["events"]))
        for name,cycle,stage in [("uscita",4,"after"),("rientro",8,"before"),("recupero",8,"after")]:
            x[name] = np.mean([index[cycle,k][stage][0] for k in (3,4)])
        x["oblio"] = x["rientro"]-x["uscita"]
        for k in (3,4):
            x[f"rientro{k}"] = index[8,k]["before"][0]

        calendar = {0:[7,12,15],1:[5,8,11,14],2:[6,10,13,16]}
        if flow=="MP":
            calendar[1],calendar[2] = calendar[2],calendar[1]
        truth = np.zeros((16,5),dtype=int)
        returns = []
        for k,events in calendar.items():
            for n,c in enumerate(events):
                truth[c-1:,k] ^= 1
                if n>0:
                    returns.append((index[c,k],(n+1)%2))
        assert len(returns)==8
        test = np.array(r["cycles"])
        assert test.shape==(16,5,2)
        ids = np.take_along_axis(test,truth[:,:,None],axis=2).squeeze(2)
        for c in range(1,17):
            end = [a for a in rows if a["c"]==c][-1]
            np.testing.assert_allclose(end["after"],test[c-1,end["k"]],atol=2e-6)
        for metric in ("old","before","early","after"):
            x[metric] = np.mean([a[metric][b] for a,b in returns])
        for k in calendar:
            x[f"ritorno{k}"] = np.mean([a["before"][b] for a,b in returns if a["k"]==k])
        assert r["archive"]==sorted(archive)
        x.update(score=ids[4:].mean(),ok=sum(a["before"][b]<=.05 for a,b in returns),
                 aperture=sum(a["created"] for a in rows),
                 rifiuti=sum(a["denied"]=="full" for a in rows),
                 espulsioni=sum(a["contest"] is not None and a["created"] for a in rows),
                 fusioni=sum(bool(a["fusion"] and a["fusion"]["accept"]) for a in rows),
                 riusi=sum(a["changed"] and not a["created"] for a in rows),
                 contese=sum(a["contest"] is not None for a in rows))
        assert x["contese"]==x["rifiuti"]+x["espulsioni"]
        assert x["aperture"]-x["espulsioni"]-x["fusioni"]==len(archive)
        exam = r["exam"]
        assignment = {}
        for k in (0,1,2):
            matrix = exam["matrices"][str(k)]
            cal = np.array(matrix["cal"])
            inside = np.array(matrix["inside"])
            assert cal.shape==inside.shape==(1+int(k in archive),2)
            assignment[k] = None
            if k in archive:
                flip = int(cal[0,1]+cal[1,0]<cal[0,0]+cal[1,1])
                assignment[k] = [flip,1-flip]
            x[f"dual{k}"] = int(k in archive and max(inside[assignment[k],[0,1]])<=.05)
        x["dual"] = x["dual0"]+x["dual1"]+x["dual2"]
        episodes = exam["choices"]
        order = [(k,b) for k,b,_,_ in episodes]
        assert details.setdefault((s,"order"),order)==order
        assert sorted(order)==[(k,b) for k in (0,1,2) for b in (0,1) for _ in range(16)]
        errors = []
        for k,b,j,scores in episodes:
            m = exam["matrices"][str(k)]
            assert len(scores)==1+int(k in archive) and j==np.argmin(scores)
            correct = int(assignment[k] is not None and j==assignment[k][b])
            errors.append((m["inside"][j][b],m["outside"][j][b],correct))
        x["bilanciata"],x["esterna"],x["accuratezza"] = np.mean(errors,axis=0)
        assert np.isfinite(list(x.values())).all() and s in seeds and t in policies and g in groups and flow in flows
        values[trajectory] = x

assert len(values)==360, f"Registro parziale {len(values)}/360"
print("360 traiettorie, 26640 visite, 2880 ritorni, 34560 episodi verificati.")
boot = np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high = np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())


def ci(d):
    return f"{d['mean']:.5f} [{d['low']:.5f}, {d['high']:.5f}]"


data = {}
for g in groups:
    byseed = {}
    for key in values[1901,51,"PM",g]:
        for flow in flows:
            byseed[key+flow] = np.array([np.mean([values[s,t,flow,g][key] for t in policies]) for s in seeds])
        byseed[key] = (byseed[key+"PM"]+byseed[key+"MP"])/2
    data[g] = byseed
report = {"gruppi":{g:{k:stats(a) for k,a in metrics.items()} for g,metrics in data.items()}}
lines = ["# WSNE-16 · Confronti appaiati","",
         "Media entro seme su tre politiche E2 e due ordini, poi sui dieci semi. Gli intervalli bootstrap al 95% sono descrittivi. "
         "La MSE al ritorno valuta soltanto contesti già osservati, prima dei passi di ottimizzazione.",""]


def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")


def mean(g,k):
    return data[g][k].mean()


def cells(g,keys):
    return [f"{mean(g,k):.5f}" for k in keys.split()]


def totals(g,keys):
    return [round(60*mean(g,k)) for k in keys.split()]


table("Ritorni e costo di riapprendimento",
      ["Gruppo","Prima della scelta","Dopo la scelta","MSE ≤ 0,05 /480","A 8 passi","A 24 passi","MSE globale","Oblio sospese"],
      [[g,*cells(g,"old before"),*totals(g,"ok"),*cells(g,"early after score oblio")] for g in groups])
table("MSE al ritorno per ordine e funzione",
      ["Gruppo","Prodotto prima","Media prima","Somma","Prodotto","Media quadratica"],
      [[g,*cells(g,"beforePM beforeMP ritorno0 ritorno1 ritorno2")] for g in groups])
table("Decisioni su 60 traiettorie",
      ["Gruppo","Contese","Rifiuti","Espulsioni","Aperture","Riusi","Fusioni"],
      [[g,*totals(g,"contese rifiuti espulsioni aperture riusi fusioni")] for g in groups])
table("Esame finale congelato",
      ["Gruppo","Somma /60","Prodotto /60","Media /60","Coppie /180","Scelte /5760","MSE bilanciata","MSE esterna"],
      [[g,*totals(g,"dual0 dual1 dual2 dual"),round(5760*mean(g,"accuratezza")),*cells(g,"bilanciata esterna")]
       for g in groups])
contrasts = {}
for g in groups:
    for ref in groups:
        if g==ref:
            continue
        d = {k:stats(data[g][k]-data[ref][k]) for k in ("before","early","score","bilanciata")}
        d["riduzione"] = 1-mean(g,"before")/mean(ref,"before")
        d["vittorie"] = int(sum(data[g]["before"]<data[ref]["before"]))
        contrasts[g+" − "+ref] = d
table("Contrasti di ritorno e costo sul flusso",
      ["Coppia","Riduzione","Vittorie /10","Δ MSE al ritorno","Δ MSE globale"],
      [[name,f"{d['riduzione']:.2%}",d["vittorie"],ci(d["before"]),ci(d["score"])]
       for name,d in contrasts.items() if name.endswith("LRU") or name.startswith("MIX") or name=="UTIL − KEEP"])
d = contrasts["MIX − LRU"]
passed = bool(d["riduzione"]>=.1 and d["vittorie"]>=7 and d["score"]["mean"]<=.005)
report.update(contrasti=contrasts,primario=passed)
lines.append("Criterio primario MIX rispetto a LRU "+("superato." if passed else "non superato.")+"\n")
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
