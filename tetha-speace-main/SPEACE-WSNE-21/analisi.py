"""Audit dei calendari e delle protezioni e confronti appaiati WSNE-21."""
import json, random
from pathlib import Path
import numpy as np

seeds = range(2401,2406)
groups = "REG24 META OPEN HOME SEL".split()
flows = ("STR","IID")
values,first = {},{}

def detect(h):
    if len(h)>=3 and h[-3:]==[h[-1]]*3 and h[-1]!=None:
        return 1
    for p in (2,3,4,5):
        seq = h[-2*p:]
        if len(seq)==2*p and None not in seq and len(set(seq))>1 and seq==seq[:p]*2:
            return p
    return 0

def predictions(h,log):
    table = {}
    for n in (2,5,12):
        counts = np.array([h[-n:].count(j)+1 for j in range(3)])
        table[str(n)] = counts/counts.sum()
    table["mean"] = np.mean(list(table.values()),axis=0)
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


import sys
prev = Path(__file__).resolve().parents[1]/"SPEACE-WSNE-19"
sys.path.insert(0,str(prev))
from verifica_energia import audit

priors = json.loads((prev/"energia.json").read_text())["cal"]
rng = random.Random(202621)
pairs = [(s,f) for s in seeds for f in flows]
rng.shuffle(pairs)
order = [(s,f,g) for s,f in pairs for g in rng.sample(groups,5)]
last_end = 0
timeline = []
source = json.loads((prev.parent/"SPEACE-WSNE-20"/"risultati.json").read_text())["ALL"]
full,low = [source[m]["mean"]["joules"] for m in ("REG24","META")]
with open("sequenze.jsonl",encoding="utf-8") as file:
    for line in file:
        r = json.loads(line)
        s,t,flow,g = trajectory = r["seed"],r["trial"],r["flow"],r["group"]
        assert trajectory not in values and (s,flow,g)==order[len(values)]
        assert t==51+(s-2401)%3
        assert last_end<=r["initial"][0]
        last_end = r["cycles"][-1]["end"][0]
        energy,seconds = (np.diff([r["initial"]]+[u["end"] for u in r["cycles"]],axis=0)).T
        assert min(energy)>=0 and min(seconds)>0 and energy.sum()>0
        assert bool(r["advice"])==(g=="META")
        saving = 0.
        if g=="META":
            for m in ("AUTO","FULL"):
                a = r["advice"][m]["ranking"][0]
                assert a["estimated_j"]==priors[m]["joules"] and a["quality"]==priors[m]["quality"]
                assert a["expected_s"]==priors[m]["seconds"]
            assert priors["AUTO"]["mse"]<=priors["FULL"]["mse"]+.005
            assert priors["AUTO"]["quality"]>=priors["FULL"]["quality"]-.01
            saving = 1-priors["AUTO"]["joules"]/priors["FULL"]["joules"]
        pauses = [0]*5
        for method in ("REG24","META"):
            item = r["profiles"][method]
            assert item["mode"]=="adaptive" and item["status"]=="PROPOSAL"
            a = item["ranking"][0]
            m = source[method]["mean"]
            assert a["estimated_j"]==m["joules"] and a["expected_s"]==m["seconds"]
            assert a["quality"]==m["quality"]
            assert abs(a["score"]-m["quality"]/(1+m["seconds"]/30+m["joules"]/3000))<1e-10
        shares = [1.]*4+[.8]*3
        levels = [.40,.65,.50]*4
        shares += [v for level in levels[(s-2401)%3:][:6] for v in [level]*5]
        grants = np.array(shares)*np.array([5]*4+[3]*3+[5]*30)*full/179
        balance = (grants-energy/1000).cumsum()
        seen_cycle = {}
        gaps = []
        rows = r["rows"]
        sequence = [(c,(s-1+i*(1 if s<2406 else -1))%5) for c in range(1,38) for i in range(5)]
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
        history = []
        log = []
        pred = r['cycles']
        assert len(pred)==37
        for i,a in enumerate(rows):
            c,k = a["c"],a["k"]
            if not i or rows[i-1]["c"]!=c:
                p0,fc = predictions(history,log)
                cycle = pred[c-1]
                assert cycle["c"]==c
                b = cycle["budget"]
                opening = balance[c-2] if c>1 else 0
                share = shares[c-1]
                adj = np.clip(opening*.25*share/grants[c-1],-.2,.2) if g in ("HOME","SEL") else 0.
                effective = share+adj
                np.testing.assert_allclose([b["share"],b["grant"],b["balance"],b["effective"]],
                                           [share,grants[c-1],opening,effective],atol=1e-9)
                pause_limit = 6 if effective<low/full-.07 else 1 if effective>low/full+.07 else 2
                assert pause_limit==b["limit"]
                expert = "REG" if g.startswith("REG") else "CAL"
                if g!="REG24" and len(gaps)>=2 and np.mean(gaps[-6:])>.005:
                    expert = "REG"
                assert cycle["expert"]==expert
                np.testing.assert_allclose([cycle["reg"],cycle["cal"],cycle["pred"]],
                                           [fc["REG"],fc["CAL"],fc[expert]],atol=1e-10)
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
                    computed,base = {},{}
                    for j,(when,hits) in pool.items():

                        combined = .75/(5+i-when)+.15*hits/(hits+3)
                        combined += .5*costs[j]+.2*utility[j]+.25*p*(utility[j]-costs[j])
                        base[j] = combined
                        computed[j] = combined
                        if lag:
                            dist = predictions(history+[k],log)[1][expert]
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
            assert len(memory)<=5
            if 5<=c<=7:
                assert len(memory)==3 and set(a["active"])<={0,1,2}
            assert a["recover"]==(k in costs and (signal>.08 or a["changed"] and not a["created"]))
            prob = fc[expert][k] if k<3 else 0
            gap = k in seen_cycle and c-seen_cycle[k]>1
            risk = k in seen_cycle and (gap or (min(scores)>.02 and prob<.5))
            assert a["gap"]==gap and a["risk"]==risk and a["reserved"]==(g=="SEL" and risk)
            seen_cycle[k] = c
            stable = k in costs and not a["recover"] and a["mature"]>=2
            if g in ("OPEN","HOME","SEL"):
                extend = stable and pauses[k]<pause_limit
            else:
                extend = stable and pauses[k]<2 and saving*(1-prob)>=.20
            assert a["extend"]==extend,(g,c,k,a["extend"],extend,pause_limit,pauses[k],b)
            assert a["eligible"]==((a["recover"] or extend) and g!="REG24" and not a["reserved"])
            audit(a,"AUTO")
            pauses[k] = pauses[k]+1 if a["extend"] and a["steps"]<24 else 0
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
                if obs is not None:
                    y = np.eye(3)[obs]
                    gaps.append(np.mean((fc["CAL"]-y)**2-(fc["REG"]-y)**2))
                history.append(obs)

        rng = random.Random(30000+s)
        init = rng.sample(range(3),3)
        seq = rng.sample(range(3),3)
        fixed = rng.choice(sorted(set(range(3))-{seq[0]}))
        repeat = (seq*4)[:10]
        demand = repeat+[fixed]*10+repeat if flow=="STR" else rng.choices(range(3),k=30)
        truth = np.zeros((37,5),dtype=int)
        returns = []
        for c,k in enumerate(init+demand,5):
            truth[c-1:,k] ^= 1
            if c>=8:
                returns.append((index[c,k],truth[c-1,k]))
        errors = np.array([a["errors"] for a in pred])
        current = np.take_along_axis(errors,truth[:,:,None],axis=2).squeeze(2)
        assert current.shape==(37,5)
        for i,cycle in enumerate(pred):
            timeline.append([s,flow,g,i+1,energy[i]/1000,seconds[i],current[i].mean(),
                             cycle["expert"],sum(a["steps"] for a in rows if a["c"]==i+1),
                             shares[i],grants[i],balance[i],cycle["budget"]["effective"],
                             cycle["budget"]["limit"] if g in ("OPEN","HOME","SEL") else "",
                             sum(a["reserved"] for a in rows if a["c"]==i+1)])
        tests = r["exam"]
        assert len(tests)==96 and sorted((k,b) for k,b,*_ in tests)==[
            (k,b) for k in range(3) for b in range(2) for _ in range(16)]
        after = np.array([a["after"][b] for a,b in returns])
        brier = ((np.array([a["pred"] for a in pred[7:]])-np.eye(3)[demand])**2).mean(1)
        x = dict(joules=energy.sum()/1000,seconds=seconds.sum(),steps=sum(a["steps"] for a in rows),
                 quality=np.mean(after<=.05),global_mse=current[4:].mean(),
                 before=np.mean([a["before"][b] for a,b in returns]),after=after.mean(),
                 balanced=np.mean([a[-2] for a in tests]),outside=np.mean([a[-1] for a in tests]),
                 suspended=np.mean([index[8,k]["before"][0] for k in (3,4)]),
                 brier=brier.mean(),switch=brier[[10,20]].mean(),
                 reg=np.mean([a["expert"]=="REG" for a in pred[7:]]),
                 control=sum(len(a["checks"])*64 for a in rows),extended=sum(a["extend"] for a in rows),
                 zero=sum(a["steps"]==0 for a in rows),peak_mib=r["peak"]/2**20)
        unexpected = [(a,b) for a,b in returns if pred[a["c"]-1]["pred"][a["k"]]<.5]
        debt = np.maximum(0,-balance[7:])
        x.update(debt=debt.mean(),peak_debt=debt.max(),abs_balance=abs(balance[7:]).mean(),
                 abs_cycle=abs(energy[7:]/1000-grants[7:]).mean(),
                 over=(energy[7:]/1000>grants[7:]).mean(),budget=grants.sum(),
                 met=float(balance[-1]>=0),residual=balance[-1],
                 reserved=sum(a["reserved"] for a in rows),
                 interruption=sum(a["reserved"] and a["gap"] for a in rows),
                 changed_limit=sum(a["budget"]["limit"]!=(6 if a["budget"]["share"]<low/full-.07
                                   else 1 if a["budget"]["share"]>low/full+.07 else 2) for a in pred),
                 unexpected=len(unexpected),unexpected_after=np.mean([a["after"][b] for a,b in unexpected]),
                 reentry_after=np.mean([index[8,k]["after"][0] for k in (3,4)]),
                 modified=sum(abs(a["budget"]["effective"]-a["budget"]["share"])>1e-10 for a in pred))
        for level in (40,50,65):
            idx = np.array(shares)==level/100
            x[f"j{level}"] = energy[idx].mean()/1000
            x[f"steps{level}"] = sum(a["steps"] for a in rows if idx[a["c"]-1])/10
        assert np.isfinite(list(x.values())).all()
        values[trajectory] = x

assert len(values)==50,len(values)

import csv
with open("cicli.csv","w",newline="") as out:
    writer = csv.writer(out,lineterminator="\n")
    writer.writerow(["seed","flow","group","cycle","joules","seconds","mse","expert","steps","share","grant","closing_balance","effective","pause_limit","reserved"])
    writer.writerows(timeline)

draws = np.random.default_rng(2026).integers(0,5,(10000,5))


def interval(mean,replicates):
    lo,hi = np.quantile(replicates,[.025,.975])
    return [float(mean),float(lo),float(hi)]


report = {}
for flow in ("STR","IID","ALL"):
    part = report[flow] = {}
    for g in groups:
        observations = [[values[s,51+(s-2401)%3,f,g] for f in flows if f==flow or flow=="ALL"]
                        for s in seeds]
        data = {k:np.array([np.mean([a[k] for a in block]) for block in observations])
                for k in observations[0][0]}
        if g=="REG24":
            base = data
        ratio = 1-data["joules"].mean()/base["joules"].mean()
        boot = 1-data["joules"][draws].mean(1)/base["joules"][draws].mean(1)
        means = {k:float(v.mean()) for k,v in data.items()}
        diff = {k:interval(v.mean()-base[k].mean(),(v-base[k])[draws].mean(1)) for k,v in data.items()}
        part[g] = dict(mean=means,delta=diff,saving=interval(ratio,boot),
                       wins=int((data["joules"]<base["joules"]).sum()),
                       paired={k:a.tolist() for k,a in data.items()})
        print(flow,g,*(f"{k}={means[k]:.6f}" for k in ("joules","debt","met","before","after","suspended")))

def contrast(g,h,k):
    paired = report["ALL"]
    a,b = [np.array(paired[m]["paired"][k]) for m in (g,h)]
    return dict(delta=interval((a-b).mean(),(a-b)[draws].mean(1)),wins=int((a<b).sum()))


all_data = report["ALL"]
debt = contrast("HOME","OPEN","debt")
d0,d1 = [all_data[m]["mean"]["debt"] for m in ("OPEN","HOME")]
debt["saving"] = 1-d1/d0 if d0>0 else None
debt["passed"] = bool(d0>0 and d1<=.9*d0 and debt["wins"]>=3)
sel = all_data["SEL"]
tests = dict(energy=sel["saving"][0]>=.30,budget=sel["mean"]["met"]>=.8,
             mse=sel["delta"]["global_mse"][0]<=.002,success=sel["delta"]["quality"][0]>=-.01,
             reentry=sel["mean"]["suspended"]<all_data["HOME"]["mean"]["suspended"])
for f in flows:
    tests[f] = report[f]["SEL"]["delta"]["before"][0]<=.005
report["criteria"] = dict(home=debt,sel=tests,passed_sel=all(tests.values()))
report["selective_vs_home"] = {k:contrast("SEL","HOME",k) for k in sel["mean"]}
print(report["criteria"])
Path("risultati.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",newline="\n")
