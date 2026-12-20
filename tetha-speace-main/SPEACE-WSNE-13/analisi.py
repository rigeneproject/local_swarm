"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-13."""
import json
from itertools import combinations
from pathlib import Path
import numpy as np

seeds = range(1601,1611)
policies = (51,52,53)
groups = "DA RI RP RD RA FG".split()
changes = [(5,1,1),(6,2,1),(10,2,0)]
values,first,details = {},{},{}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,g = trajectory = r["seed"],r["trial"],r["group"]
        assert trajectory not in values
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<1606 else -1))%5) for c in range(1,13) for i in range(5)]
        assert [(a["c"],a["k"]) for a in rows]==[(c,k) for c,k in sequence if c not in (5,6,7) or k<3]
        prefix = [a["after"] for a in rows[:5]]
        assert first.setdefault((s,t,g[0]),prefix)==prefix
        index = {(a["c"],a["k"]):a for a in rows}
        last,memory,maps,streak = {},set(),{},[0]*5
        wait,theta,potential,prev = 0,.35,0.,0.
        pending,history = {},[.5]*5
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
            pending.pop(k,None)
            if k in last:
                history[k] = .7*history[k]+.3*max(0.,1-a["train_before"]/.08)
            assert set(map(int,a["bridges"]))==set(pending)<=set(a["active"])
            for j,state in pending.items():
                b = a["bridges"][str(j)]
                age = i-state["birth"]
                assert b["age"]==age and abs(b["h"]-history[j])<1e-10
                assert 0<=b["conflict"]<=1 and min(b["mse"],b["ref"])>=0
                assert state.setdefault("ref",b["ref"])==b["ref"]
                if age==1:
                    assert abs(b["ref"]-b["mse"])<1e-6
                if g=="RI":
                    q = 1.
                elif g=="RP":
                    q = min(age,3)/3
                elif g=="RD":
                    if age>1 and b["mse"]<=.04 and state["prev"]<=.04 and abs(b["mse"]-state["prev"])<=.01:
                        state["locked"] = True
                    q = float(state["locked"])
                else:
                    assert g=="RA"
                    q = min(1.,.1+.2*history[j]+.4*b["conflict"]+.6*np.clip(20*(b["mse"]-b["ref"]),0,1))
                assert abs(q-b["q"])<1e-8
                state["prev"] = b["mse"]
            created = g.startswith("R") and alarm and a["train_after"]<=.04
            assert created==a["created"]
            if created:
                pending[k] = dict(birth=i,locked=False)
            memory.add(k)
            if c==4 and k>=3:
                memory.remove(k)
                pending.pop(k,None)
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
        x.update(nuova=0,vecchia=0,entrambe_perse=0)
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
            if success(after) and not success(later):
                new_fail = later[nxt]>min(.05,.25*before[nxt])
                old_fail = later[1-nxt]-before[1-nxt]<.10
                assert new_fail or old_fail
                x["entrambe_perse" if new_fail and old_fail else "nuova" if new_fail else "vecchia"] += 1
        for metric in ("iniziale","successo","persistente"):
            x[metric] = np.mean([x[metric+str(j)] for j in range(3)])
        bridges = [b for a in rows for b in a["bridges"].values()]
        actual = [index[c,k] for c,k,_ in changes]
        x.update(creazioni=sum(a["created"] for a in rows),
                 allarmi=sum(a["alarm"] for a in rows),
                 rilevati=sum(a["alarm"] for a in actual),
                 coperti=sum(a["created"] for a in actual),
                 disponibili=len(bridges),attive_si=sum(b["q"]>0 for b in bridges),
                 dose=sum(b["q"] for b in bridges),
                 perse=x["successo"]-x["persistente"])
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
        gain = np.array([a["gains"] for a in rows])
        n = 2 if g.startswith("F") else 3
        assert gain.shape==(54,n) and np.all((gain>=0)&(gain<=1))
        if g!="FG":
            history = np.full(5,.5)
            seen = set()
            for a in rows:
                k = a["k"]
                if k in seen:
                    history[k] = .7*history[k]+.3*max(0.,1-a["train_before"]/.08)
                seen.add(k)
                h = history[a["protected"]].mean() if a["protected"] else .5
                e = min(1.,max(0.,(a["train_before"]-.02)/.08))
                assert abs(a["history"]-h)<1e-10 and a["error"]==e
                conflicts = np.array(a["conflict"])
                assert conflicts.shape==(n,) and np.all((conflicts>=0)&(conflicts<=1))
                if not a["active"]:
                    assert not conflicts.any()
            E = np.array([a["error"] for a in rows])[:,None]
            H = np.array([a["history"] for a in rows])[:,None]
            I = np.array([a["conflict"] for a in rows])
            for i,key in enumerate(("nucleo","moduli","router")[:n]):
                x["conflitto_"+key] = I[:,i].mean()
            x["storia"] = H.mean()
            x["errore"] = E.mean()
            base,hist,inter,drop = np.array([[.3,.02,.08],[.45,.15,.35],[.25,.3,.5],[.75,1,.95]])[:,:n]
            expected = base+hist*H+inter*I
            expected = np.clip(expected,0,1)*(1-drop*E)**2
            np.testing.assert_allclose(gain,expected,atol=1e-10)
        else:
            assert np.all(gain==[.1 if j=="w" else 1. for j in ("11" if g=="FG" else g[1:])])
        enabled = np.array([bool(a["protected"]) for a in rows])
        assert (strengths[~enabled]==0).all() and (strengths[:,n:]==0).all()
        assert (strengths[:,:n][gain==0]==0).all()
        restored = np.divide(strengths[:,:n],gain,out=np.zeros_like(gain),where=gain>0)
        assert np.all(restored.sum(1)<=.10001)
        full = (gain>0).all(1)
        np.testing.assert_allclose(restored.sum(1)[full],.1*enabled[full],atol=.00001)
        change = np.array([(a["c"],a["k"]) in [(c,k) for c,k,_ in changes] for a in rows])
        assert change.sum()==3
        for i,key in enumerate(("nucleo","moduli","router")[:n]):
            x["cambio_"+key] = gain[change,i].mean()
            x["altre_"+key] = gain[~change,i].mean()
            for c in range(1,13):
                x[f"{key}_{c}"] = gain[[a["c"]==c for a in rows],i].mean()
        for i in range(3):
            x[f"si{i}"] = strengths[:,i].mean()
        assert np.isfinite(list(x.values())).all()
        values[trajectory]=x
assert len(values)==180, f"Registro incompleto ({len(values)}/180)"
print("180 traiettorie, 9720 visite, 28620 finestre verificate.")

boot=np.random.default_rng(2026).integers(0,10,(10000,10))
def stats(a):
    low,high=np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()),low=float(low),high=float(high),paired=a.tolist())
def ci(x):
    return f"{x['mean']:.5f} [{x['low']:.5f}, {x['high']:.5f}]"


data = {g:{k:np.array([np.mean([values[s,t,g][k] for t in policies]) for s in seeds])
           for k in values[1601,51,g]} for g in groups}
report = {"gruppi":{g:{k:stats(a) for k,a in metrics.items()} for g,metrics in data.items()}}
lines = ["# WSNE-13 · Misure appaiate","",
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

rows = []
report["confronti"] = {}
for a,b in [(g,"DA") for g in groups[1:5]]+list(combinations(groups[1:5],2)):
    d = {key:data[a][key]-data[b][key] for key in ("persistente","successo","score","rientro")}
    wins = int(sum(d["persistente"]>1e-10))
    passed = None
    if b=="DA":
        passed = bool(d["persistente"].mean()>=.1-1e-10 and wins>=7 and d["successo"].mean()>=-.05
                      and d["score"].mean()<=.002 and d["rientro"].mean()<=.005)
    name = a+" − "+b
    delta = {key:stats(v) for key,v in d.items()}
    report["confronti"][name] = dict(delta=delta,vittorie=wins,criterio=passed)
    rows.append([name,wins,*[ci(v) for v in delta.values()],{None:"—",True:"sì",False:"no"}[passed]])
table("Confronti appaiati",["Coppia","Vittorie persistenza /10","Δ quota persistente","Δ quota immediata","Δ globale","Δ rientro","Criterio"],rows)
table("Attivazione delle protezioni provvisorie",
      ["Gruppo","Allarmi","Cambi rilevati /90","Mappe create","Mappe ai cambi /90","Coppie mappa-visita","Attive","Somma q"],
      [[g,*[count(g,k,30) for k in ("allarmi","rilevati","creazioni","coperti","disponibili","attive_si")],
        f"{mean(g,'dose')*30:.2f}"] for g in groups])
table("Durata della sostituzione",["Gruppo","Vecchia regola acquisita /90","Successi a 24 passi /90","Persistenti /90"],
      [[g,*[count(g,k,90) for k in ("iniziale","successo","persistente")]] for g in groups])
table("Diagnosi esplorativa dei successi persi alla visita successiva",
      ["Gruppo","Solo soglia nuova risposta","Solo soglia abbandono precedente","Entrambe","Totale perso"],
      [[g,*[count(g,k,30) for k in ("nuova","vecchia","entrambe_perse")],count(g,"perse",90)] for g in groups])
table("Cambi persistenti e MSE dopo 24 passi",
      ["Gruppo","Prodotto /30","Inversione media /30","Ripristino /30","MSE prodotto","MSE inversione","MSE ripristino"],
      [[g,*[count(g,f"persistente{i}",30) for i in range(3)],*cells(g,"passo24_0 passo24_1 passo24_2")] for g in groups])
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
