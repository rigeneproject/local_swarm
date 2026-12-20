"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-18."""
import json, random
from pathlib import Path
import numpy as np

seeds = range(2101,2111)
policies = (51,52,53)
groups = "MIX PRED REG".split()
flows = ("STR","IID")
values,first,details = {},{},{}
methods = ("2","5","12","mean","EWMA","REG")

def detect(h):
    if len(h)>=3 and h[-3:]==[h[-1]]*3 and h[-1]!=None:
        return 1
    for p in (2,3,4,5):
        seq = h[-2*p:]
        if len(seq)==2*p and None not in seq and len(set(seq))>1 and seq==seq[:p]*2:
            return p
    return 0

def predictions(h,rates):
    table = {}
    for n in (2,5,12):
        counts = np.array([h[-n:].count(j)+1 for j in range(3)])
        table[str(n)] = counts/counts.sum()
    table["mean"] = np.mean(list(table.values()),axis=0)
    table["EWMA"] = rates[:3]
    period = detect(h)
    table["REG"] = (.85*np.eye(3)[h[-period]]+.05 if period else (table["mean"]+1/3)/2)
    return period,table
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,flow,g = trajectory = r["seed"],r["trial"],r["flow"],r["group"]
        assert trajectory not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<2106 else -1))%5) for c in range(1,38) for i in range(5)]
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
        pred = r["predictions"]
        assert len(pred)==37
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            if not i or rows[i-1]["c"]!=c:
                p0,fc = predictions(history,rates)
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
                        if g=="PRED":
                            computed[j] = rates[j]*damages[j]
                        if g=="REG" and lag:
                            computed[j] = .4*combined+.6*(.9 if j==predicted else .05 if j<3 else 0.)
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
        for metric in ("old","before","early","after"):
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
    for key in values[2101,51,"STR",g]:
        for flow in flows:
            byseed[key+flow] = np.array([np.mean([values[s,t,flow,g][key] for t in policies]) for s in seeds])
        byseed[key] = (byseed[key+"STR"]+byseed[key+"IID"])/2
    data[g] = byseed
report = {"gruppi":{g:{k:stats(a) for k,a in metrics.items()} for g,metrics in data.items()}}
lines = ["# WSNE-18 · Confronti appaiati","",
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



lines[2] = "Medie su tre politiche E2 entro seme e poi sui dieci semi. Intervalli bootstrap appaiati al 95%. Valori più bassi sono preferibili per MSE e Brier."
labels = dict(zip(methods,["Breve (2)","Media (5)","Lunga (12)","Tre scale","EWMA","REG"]))
table("Previsione prima del ciclo sulla stessa traiettoria MIX",
      ["Modello","Brier STR","Periodico I","Persistente","Periodico II","Transizioni 18 e 28","Brier IID"],
      [[labels[m],*cells("MIX",f"{m}STR {m}phase0STR {m}phase1STR {m}phase2STR {m}switchSTR {m}IID")] for m in methods])
lines.append("Il riferimento uniforme ha Brier 0,22222. Il ritardo è il numero di osservazioni della nuova fase già acquisite quando il regime corretto viene previsto per la prima volta. Vale 10 se il riconoscimento manca.\n")
table("Identificazione del regime e del periodo sulla traiettoria MIX",
      ["Fase","Quota etichette corrette","Ritardo medio","Mancati /30"],
      [[name,*cells("MIX",f"hit{i}STR delay{i}STR"),round(30*mean("MIX",f"miss{i}STR"))]
       for i,name in enumerate(("Periodo 3 iniziale","Persistenza","Periodo 3 di ritorno"))])
lines.append(f"In IID la quota di riconoscimenti spuri di struttura è {mean('MIX','recognizedIID'):.2%}. "
             f"A ciclo concluso, la funzione cambiata viene individuata nel {mean('MIX','observedSTR'):.2%} dei casi STR e nel {mean('MIX','observedIID'):.2%} dei casi IID.\n")
table("MSE al ritorno e controllo delle altre competenze",
      ["Politica","Flusso","Dopo scelta","Dopo 8 passi","Dopo 24 passi","MSE globale","Oblio sospese","Coppie finali /90"],
      [[g,f,*cells(g," ".join(k+f for k in ("before","early","after","score","oblio"))),round(30*mean(g,"dual"+f))]
       for f in flows for g in groups])
table("Decisioni per flusso",
      ["Politica","Flusso","Contese","Scarto diverso da MIX¹","Rifiuti","Espulsioni","Riusi","Successi /900"],
      [[g,f,*[round(30*mean(g,k+f)) for k in ("contese","switches","rifiuti","espulsioni","riusi","ok")]]
       for f in flows for g in groups])
lines.append("¹ Scelta alternativa ricalcolata nello stesso stato locale. Il successo indica MSE ≤ 0,05 prima del riaddestramento.\n")

def contrast(a,b):
    return dict(delta=stats(a-b),reduction=1-a.mean()/b.mean(),wins=int((a<b).sum()))

contrasts = {}
for f in flows:
    for m in ("EWMA","mean"):
        contrasts[f+" Brier REG − "+m] = contrast(data["MIX"]["REG"+f],data["MIX"][m+f])
    for g in ("MIX","PRED"):
        contrasts[f+" MSE REG − "+g] = contrast(data["REG"]["before"+f],data[g]["before"+f])
table("Contrasti appaiati",["Coppia","Riduzione","Vittorie /10","Differenza e intervallo"],
      [[k,f"{c['reduction']:.2%}",c["wins"],ci(c["delta"])] for k,c in contrasts.items()])
predict = all(v["reduction"]>=.10 and v["wins"]>=7 for k,v in contrasts.items() if k.startswith("STR Brier"))
main = contrasts["STR MSE REG − MIX"]
cost = stats(data["REG"]["scoreSTR"]-data["MIX"]["scoreSTR"])
allocation = (main["reduction"]>=.05 and main["wins"]>=7 and cost["mean"]<=.005
              and contrasts["IID MSE REG − MIX"]["delta"]["mean"]<=.005)
report.update(contrasti=contrasts,previsione=bool(predict),allocazione=bool(allocation),costo=cost)
lines.append("Differenza globale REG meno MIX in STR pari a "+ci(cost)+".\n")
for label,status in (("Previsione",predict),("Allocazione",allocation)):
    lines.append(label+(" supera" if status else " non supera")+" il criterio primario.\n")
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
