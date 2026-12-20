"""Audit dei segnali, delle mappe, dei campioni richiamabili e delle metriche."""
import json
from pathlib import Path
import numpy as np

seeds = range(1101,1111)
policies = (51,52,53)
envs = ("stabile","variabile")
groups = ("FB","FS","FG","FA","E2B","E2S","E2G","E2A")
changes = [(5,1,1),(6,2,1),(10,2,0)]
values,first = {},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,e,mode,st = (r[field] for field in ("seed","trial","env","mode","strategy"))
        g = mode+st
        key = s,t,e,g
        assert key not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1106 else -1))%5) for c in range(1,13) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        prefix = [a for a in rows if a["c"]<=4]
        assert first.setdefault((s,t,g),prefix)==prefix
        assert first.setdefault(s,rows[0]["after"])==rows[0]["after"]
        index = {(a["c"],a["k"]):a for a in rows}
        actual = {(c,k) for c,k,f in changes} if e=="variabile" else set()
        last,memory,maps = {},set(),{}
        hits,fp,reset,fpreset,saves,events,activity,exposed = 0,0,0,0,0,0,0,0
        wait,theta,potential,prev = 0,.35,0.,0.
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            change = (c,k) in actual
            limit = max(.08,3*last[k]) if k in last else None
            alarm = limit is not None and a["train_before"]>limit
            assert a["threshold"]==limit and a["alarm"]==alarm
            release = alarm and st=="A" and k in maps
            assert a["release"]==release
            hits += int(change and alarm)
            fp += int(not change and alarm)
            reset += int(change and release)
            fpreset += int(not change and release)
            if release:
                del maps[k]
            assert a["protected"]==sorted(maps) and a["active"]==sorted(memory-{k})
            if c in (5,6,7):
                assert set(a["active"])<={0,1,2}
                exposed += int({3,4}<=set(maps))
            memory.add(k)
            if c==4 and k>=3:
                memory.remove(k)
            assert a["stored"]==20*len(memory)<=100
            assert len(a["events"])==(3 if i else 0)
            for d,fire,blocked,eligible,v,h,*q in a["events"]:
                assert min(q)>=0 and sum(q)==32 and 0<=d<=1
                potential=.6*potential+.4*d
                assert abs(v-potential)<1e-10 and abs(theta-h)<1e-10
                assert blocked==(wait>0) and eligible==(min(prev,d)>=.2 and v>=h)
                assert fire==(mode=="E2" and eligible and not blocked)
                if mode=="E2":
                    wait = 2 if fire else max(0,wait-1)
                    theta = min(.75,max(.15,theta+(.03 if fire else -.01)))
                    if fire:
                        potential=0
                prev=d
                events+=fire
            last[k] = a["train_after"]
            save = st=="S" or (st in ("G","A") and last[k]<=.04)
            assert a["save"]==save
            if save:
                maps[k]=.8*maps.get(k,0)+1
                saves+=1
            assert a["maps"]==sorted(maps)
            assert all(abs(maps[int(j)]-v)<1e-4 for j,v in a["mass"].items())
            activity += len(maps)
        x = dict(allarmi=hits,falsi=fp,rilasci=reset,falsi_rilasci=fpreset,salvataggi=saves,
                 mappe=activity/54,entrambe=exposed/9,impulsi=events)
        for k in (3,4):
            x[f"mappa{k}"] = int(k in index[4,k]["maps"])
            x[f"mai_salvata{k}"] = int(not any(b["save"] for b in rows if b["c"]<=4 and b["k"]==k))
            x[f"errore_train{k}"] = index[4,k]["train_after"]
            out = index[4,k]["after"][0]
            back = index[8,k]["before"][0]
            x.update({f"uscita{k}":out,f"rientro{k}":back,f"oblio{k}":back-out,
                      f"recupero{k}":index[8,k]["after"][0]})
        for name in ("uscita","rientro","oblio","recupero"):
            x[name] = (x[name+"3"]+x[name+"4"])/2
        test = np.array(r["cycles"])
        assert test.shape==(12,5,2)
        truth = np.zeros((12,5),dtype=int)
        if e=="variabile":
            truth[4:,1]=1
            truth[5:9,2]=1
        ids = np.take_along_axis(test,truth[:,:,None],axis=2).squeeze(2)
        x.update(score=ids[4:].mean(),somma=ids[4:,0].mean(),attive=ids[4:7,:3].mean(),
                 finale=ids[-1].mean(),OOD=np.array(r["external"])[np.arange(5),truth[-1]].mean())
        for i,mse in enumerate(ids.mean(1)):
            x["ciclo"+str(i+1)]=mse
        if e=="variabile":
            metrics = []
            for c,k,n in changes:
                a = index[c,k]
                later = index[c+1,k]["before"]
                before = a["before"]
                after = a["after"]
                def success(pair):
                    return int(before[1-n]<=.05 and pair[n]<=min(.05,.25*before[n])
                               and pair[1-n]-before[1-n]>=.10)
                metrics.append(dict(vecchia=before[1-n],nuova=before[n],passo8=a["early"][n],
                                    passo24=after[n],superata=after[1-n],successiva=later[n],
                                    successo=success(after),persistente=success(after)*success(later),
                                    acquisita=int(before[1-n]<=.05),rilevato=int(a["alarm"]),
                                    rilasciato=int(a["release"])))
            for name in metrics[0]:
                x[name]=np.mean([m[name] for m in metrics])
                for i,m in enumerate(metrics):
                    x[name+str(i)]=m[name]
        assert np.isfinite(list(x.values())).all()
        values[key]=x
assert len(values)==480

boot=np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high=np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"

lines = ["# WSNE-08 · Misure appaiate", "",
         "F mantiene fissi i parametri del regolatore. E2 li aggiorna a eventi. "
         "B senza SI, S sempre, G solo sotto soglia, A sotto soglia con rilascio. "
         "Le medie sono calcolate prima sulle tre politiche, poi sui dieci semi.", ""]
def table(title,header,rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")
report={}
for e in reversed(envs):
    vectors = {g:{k:np.array([np.mean([values[s,t,e,g][k] for t in policies]) for s in seeds])
                  for k in values[1101,51,e,g]} for g in groups}
    metrics = {g:{k:stats(a) for k,a in vec.items()} for g,vec in vectors.items()}
    def mean(g,k):
        return metrics[g][k]["mean"]
    def show(title,fields,fmt=".5f"):
        table(e.capitalize()+" · "+title,["Gruppo"]+fields,
              [[g]+[format(mean(g,k),fmt) for k in fields] for g in groups])
    show("prestazioni",["score","somma","attive","finale","OOD"])
    show("pausa di due funzioni",["uscita","rientro","oblio","recupero","oblio3","oblio4"])
    show("regolazione per traiettoria",["allarmi","falsi","rilasci","falsi_rilasci","salvataggi","mappe","entrambe","impulsi"],".3f")
    table(e.capitalize()+" · Diagnostica aggiuntiva alla sospensione",
          ["Gruppo","Mappe diff. /30","Mai salvata diff. /30","Train diff.","Mappe seno /30","Mai salvato seno /30","Train seno"],
          [[g]+[val for k in ("3","4") for val in (round(30*mean(g,"mappa"+k)),round(30*mean(g,"mai_salvata"+k)),f"{mean(g,'errore_train'+k):.5f}")] for g in groups])
    if e=="variabile":
        show("cambi di regola",["vecchia","nuova","passo8","passo24","superata","successiva"])
        def counts(g,k):
            return sum(int(values[s,t,e,g][k+str(i)]) for i in range(3) for s in seeds for t in policies)
        table("Occasioni su 90 per gruppo",["Gruppo","Vecchia acquisita","Rilevate","Rilasciate","Successi","Persistenti"],
              [[g]+[counts(g,k) for k in ("acquisita","rilevato","rilasciato","successo","persistente")] for g in groups])
        for i,title in enumerate(("Prodotto invertito","Media quadratica invertita","Ripristino della media quadratica")):
            table(title,["Gruppo","Vecchia prima","Nuova prima","Nuova +8","Nuova +24","Superata +24","Nuova al ritorno","Successi /30","Persistenti /30"],
                  [[g]+[f"{mean(g,k+str(i)):.5f}" for k in ("vecchia","nuova","passo8","passo24","superata","successiva")]
                   +[round(mean(g,k+str(i))*30) for k in ("successo","persistente")] for g in groups])
    pairs=[("E2"+g,"F"+g) for g in "BSGA"]+[(m+a,m+b) for m in ("F","E2") for a,b in ("AB","SB","GS","AG")]
    contrasts={}
    for a,b in pairs:
        diff={k:stats(v-vectors[b][k]) for k,v in vectors[a].items()}
        contrasts[a+"/"+b]=dict(diff=diff)
    for field in (["score","passo24"] if e=="variabile" else ["score"]):
        rows=[]
        for a,b in pairs:
            entry=contrasts[a+"/"+b]
            gain=1-mean(a,field)/mean(b,field)
            wins=int(sum(z<0 for z in entry["diff"][field]["paired"]))
            cost=entry["diff"]["rientro"]["mean"]
            rows.append([a+" / "+b,f"{gain:.2%}",wins,ci(entry["diff"][field]),f"{cost:.5f}"])
            entry[field]=dict(gain=gain,wins=wins,cost=cost,
                passed=bool(gain>=(.05 if field=="score" else .1) and wins>=7 and cost<=.005))
        table(e.capitalize()+" · "+field,["Gruppi","Riduzione","Vittorie /10","Δ e intervallo 95%","Δ rientro"],rows)
    show("MSE per ciclo",["ciclo"+str(i) for i in range(1,13)],".4f")
    report[e]=dict(metrics=metrics,contrasts=contrasts)
    print(e,contrasts["E2A/FA"]["score"])
    if e=="variabile":
        for k in ("FA/FG","E2A/E2G"):
            print(k,contrasts[k]["passo24"])
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",newline="\n")
