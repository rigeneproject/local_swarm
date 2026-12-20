"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-19."""
import json, random
from pathlib import Path
import numpy as np

seeds = range(2201,2211)
policies = (51,52,53)
groups = "REG24 CAL24 AUTO".split()
flows = ("STR","IID")
values,first,details = {},{},{}
methods = ("2","5","12","mean","EWMA","REG","CAL")

def detect(h):
    if len(h)>=3 and h[-3:]==[h[-1]]*3 and h[-1]!=None:
        return 1
    for p in (2,3,4,5):
        seq = h[-2*p:]
        if len(seq)==2*p and None not in seq and len(set(seq))>1 and seq==seq[:p]*2:
            return p
    return 0

def predictions(h,rates,log):
    table = {}
    for n in (2,5,12):
        counts = np.array([h[-n:].count(j)+1 for j in range(3)])
        table[str(n)] = counts/counts.sum()
    table["mean"] = np.mean(list(table.values()),axis=0)
    table["EWMA"] = rates[:3]
    period = detect(h)
    table["REG"] = (.85*np.eye(3)[h[-period]]+.05 if period else (table["mean"]+1/3)/2)
    table["CAL"] = np.full(3,1/3)
    if period:
        motif = h[-period:]
        def reliability(items):
            return (1+sum(a==b for a,b in items))/(3+len(items))
        local = [(a[0],b) for a,b in log if a==motif]
        same = [(a[0],b) for a,b in log if len(a)==period]
        recent = []
        for a,b in reversed(log):
            if len(a)!=period:
                break
            recent.append((a[0],b))
        p = max(1/3,(reliability(local)+reliability(same)+2*reliability(recent))/4)
        table["CAL"][:] = (1-p)/2
        table["CAL"][motif[0]] = p
    return period,table


from verifica_energia import audit
bins = {(f,m):[] for f in flows for m in ("REG","CAL")}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,flow,g = trajectory = r["seed"],r["trial"],r["flow"],r["group"]
        assert trajectory not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<2206 else -1))%5) for c in range(1,38) for i in range(5)]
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
        history,rates,damages = [],[1/3]*5,[.25]*5
        log = []
        pred = r['predictions']
        assert len(pred)==37
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            if not i or rows[i-1]["c"]!=c:
                p0,fc = predictions(history,rates,log)
                assert p0==pred[c-1]["period"]
                np.testing.assert_allclose([pred[c-1]["fc"][m] for m in methods],
                                           [fc[m] for m in methods],atol=1e-10)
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
                    assert len(pool)==3
                    assert set(map(int,contest["bids"]))==set(pool)
                    lag = detect(history+[k]) if k<3 else 0
                    assert lag==contest["lag"]
                    predicted = (history+[k])[-lag] if lag else None
                    computed,base = {},{}
                    for j,(when,hits) in pool.items():

                        combined = .75/(5+i-when)+.15*hits/(hits+3)
                        combined += .5*costs[j]+.2*utility[j]+.25*p*(utility[j]-costs[j])
                        base[j] = combined
                        computed[j] = combined
                        if lag:
                            dist = predictions(history+[k],rates,log)[1]["REG" if g=="REG24" else "CAL"]
                            if max(dist)>=.5:
                                computed[j] = .4*combined+.6*(dist[j] if j<3 else 0.)
                    assert contest["mix"]==min(base,key=lambda j:(base[j],pool[j][0],j))
                    for j in pool:
                        assert abs(computed[j]-contest["bids"][str(j)])<1e-10
                    victim = min(pool,key=lambda j:(computed[j],pool[j][0],j))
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
            assert a["eligible"]==(k in costs and (signal>.08 or a["changed"] and not a["created"]))
            audit(a,g)
            assert len(a["events"])==(a["steps"]//8 if i else 0)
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
            save = streak[k]>=3 and a["steps"]>0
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
                rates[k] = .65*rates[k]+.35*(signal>.08)
                if signal>.08:
                    damages[k] = .5*(damages[k]+min(signal,1.))
                reward = min(signal/.25,1)*max(0,1-a["train_after"]/.08)
                utility[k] = .65*utility[k]+.35*reward
            if k not in costs or (signal>.08 and (not a["changed"] or a["created"])):
                v8 = a["train8"]/(a["train8"]+.02)
                costs[k] = (costs.get(k,v8)+v8)/2
            current[k] = i,current[k][1]+1
            if i==len(rows)-1 or rows[i+1]["c"]!=c:
                signals = {b["k"]:b["signal"] for b in rows[max(0,i-4):i+1] if b["c"]==c and b["k"]<3}
                top = max(signals,key=signals.get)
                obs = top if c>1 and signals[top]>.08 else None
                assert obs==pred[c-1]["obs"]
                log.append((history[-p0:] if p0 else [],obs))
                history.append(obs)
        x = dict(salvataggi=sum(a["save"] for a in rows),rilasci=sum(a["release"] for a in rows),
                 entrambe=int({3,4}<=set(rows[19]["maps"])),impulsi=sum(ev[1] for a in rows for ev in a["events"]))
        for name,cycle,stage in [("uscita",4,"after"),("rientro",8,"before"),("recupero",8,"after")]:
            x[name] = np.mean([index[cycle,k][stage][0] for k in (3,4)])
        x["oblio"] = x["rientro"]-x["uscita"]
        for k in (3,4):
            x[f"rientro{k}"] = index[8,k]["before"][0]

        rng = random.Random(30000+s)
        first3 = rng.sample(range(3),3)
        seq = rng.sample(range(3),3)
        fixed = rng.choice(sorted(set(range(3))-{seq[0]}))
        repeat = [seq[i%3] for i in range(10)]
        demand = repeat+[fixed]*10+repeat if flow=="STR" else rng.choices(range(3),k=30)
        truth = np.zeros((37,5),dtype=int)
        returns = []
        for c,k in enumerate(first3+demand,5):
            truth[c-1:,k] ^= 1
            if c>=8:
                returns.append((index[c,k],truth[c-1,k]))
        assert details.setdefault((s,t,g,"common"),pred[:7])==pred[:7]
        selected = pred[7:]
        lags = np.array([a["period"] for a in selected])
        targets = np.eye(3)[demand]
        assert len(selected)==30
        for m in methods:
            probs = np.array([a["fc"][m] for a in selected])
            loss = ((probs-targets)**2).mean(1)
            x[m] = loss.mean()
            if m in ("REG","CAL"):
                conf = probs.max(1)
                hit = probs.argmax(1)==demand
                assert np.allclose(probs.sum(1),1) and probs.min()>=0
                x[m+"coverage"] = (conf>=.5).mean()
                x[m+"wrong"] = ((conf>=.5)&~hit).mean()
                if g=="REG24":
                    bins[flow,m].extend(zip(conf,hit))
            x[m+"switch"] = loss[[10,20]].mean()
            for h in range(3):
                x[m+"phase"+str(h)] = loss[10*h:10*h+10].mean()
        for u,target in enumerate((3,1,3)):
            matched = lags[u*10:u*10+10]==target
            x[f"hit{u}"] = matched.mean()
            x[f"delay{u}"] = next((i for i,v in enumerate(matched) if v),10)
            x[f"miss{u}"] = float(not matched.any())
        x["recognized"] = (lags!=0).mean()
        x["observed"] = np.mean([a["obs"]==k for a,k in zip(selected,demand)])
        x["top"] = np.mean([np.argmax(a["fc"]["REG"])==k for a,k in zip(selected,demand)])
        for i,(a,k) in enumerate(zip(selected,demand)):
            x[f"lag{i}"] = int(a["period"])
            x[f"prob{i}"] = a["fc"]["REG"][k]
            x[f"brier{i}"] = np.mean((np.array(a["fc"]["REG"])-targets[i])**2)
        x["switches"] = sum(bool(a["contest"] and a["contest"]["mix"]!=a["contest"]["loser"]) for a in rows)
        x["active"] = sum(bool(a["contest"] and a["contest"]["lag"]) for a in rows)
        test = np.array(r["cycles"])
        assert test.shape==(37,5,2)
        ids = np.take_along_axis(test,truth[:,:,None],axis=2).squeeze(2)
        for c in range(1,38):
            end = [a for a in rows if a["c"]==c][-1]
            np.testing.assert_allclose(end["after"],test[c-1,end["k"]],atol=2e-6)
        for metric in ("old","before","after"):
            x[metric] = np.mean([a[metric][b] for a,b in returns])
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
        x.update(steps=sum(a["steps"] for a in rows),eligible=sum(a["eligible"] for a in rows),
                 samples=sum(len(a["checks"])*64 for a in rows),
                 success=np.mean([a["after"][b]<=.05 for a,b in returns]))
        for n in range(0,25,8):
            x["count"+str(n)] = sum(a["steps"]==n for a in rows)
        values[trajectory] = x

assert len(values)==180, f"Registro parziale {len(values)}/180"
print("180 traiettorie, 32220 visite, 5400 ritorni, 17280 episodi verificati.")
boot = np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high = np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())


def ci(d):
    return f"{d['mean']:.5f} [{d['low']:.5f}, {d['high']:.5f}]"


data = {}
for g in groups:
    byseed = {}
    for key in values[2201,51,"STR",g]:
        for flow in flows:
            byseed[key+flow] = np.array([np.mean([values[s,t,flow,g][key] for t in policies]) for s in seeds])
        byseed[key] = (byseed[key+"STR"]+byseed[key+"IID"])/2
    data[g] = byseed


report = {"gruppi":{g:{k:stats(a) for k,a in metrics.items()} for g,metrics in data.items()}}
dist = report["confidenza"] = {}
for (flow,m),rows in bins.items():
    conf,hit = np.array(rows).T
    assert len(rows)==900
    table = []
    for lo,hi in zip([0,.5,.7,.9],[.5,.7,.9,1.01]):
        take = (conf>=lo)&(conf<hi)
        if take.any():
            table.append(dict(lower=lo,n=int(take.sum()),mean=conf[take].mean(),accuracy=hit[take].mean()))
    dist[flow+m] = dict(bins=table,wrong=int(((conf>=.5)&(hit==0)).sum()),
                        ece=sum(a["n"]*abs(a["mean"]-a["accuracy"]) for a in table)/len(rows))
    print(flow,m,dist[flow+m])
reg,cal,auto = (data[g] for g in groups)
delta = report["differenze"] = {}
for flow in flows:
    a,b = reg["REG"+flow],reg["CAL"+flow]
    delta[flow] = dict(brier=stats(b-a),wins=int((b<a).sum()),saving=1-b.mean()/a.mean())
    print(flow,a.mean(),b.mean(),ci(stats(b-a)),delta[flow]["wins"],delta[flow]["saving"],
          reg["REGswitch"+flow].mean(),reg["CALswitch"+flow].mean())
for g,d in data.items():
    for key in ("score","before","after","ok","rientro","oblio","dual","bilanciata","esterna",
                "steps","eligible","samples","count0","count8","count16","count24","success","switches"):
        print(g,key,*[round(d[key+f].mean(),7) for f in ("","STR","IID")])
for name,a,b in [("allocazione",cal,reg),("arresto",auto,cal)]:
    delta[name] = {k:stats(a[k]-b[k]) for k in a}
    for key in ("score","before","after","rientro","dual","bilanciata","steps"):
        print(name,key,ci(delta[name][key]))
delta["risparmio_passi"] = stats(1-auto["steps"]/cal["steps"])
print("Risparmio",ci(delta["risparmio_passi"]))
verdict = report["criteri"] = {}
verdict["previsione"] = bool(delta["IID"]["saving"]>=.05 and delta["IID"]["wins"]>=7
                             and delta["STR"]["brier"]["mean"]<=.02)
verdict["sforzo"] = bool(delta["risparmio_passi"]["mean"]>=.10
                        and delta["arresto"]["score"]["mean"]<=.002
                        and delta["arresto"]["before"]["mean"]<=.005)
print(verdict)
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",newline="\n")
