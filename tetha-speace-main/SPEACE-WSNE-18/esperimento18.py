"""WSNE-18. Previsioni congelate prima del ciclo e politica selezionata online."""
import json
import random
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-17"))
from esperimento17 import (Adaptive,Archive,Economy,BASE,TRIALS,evaluation,examples,
                           exam,training_error,value)

SEEDS = range(2101,2111)
GROUPS = ("MIX","PRED","REG")
FLOWS = ("STR","IID")


def schedule(seed,flow):
    rng = random.Random(30000+seed)
    first = rng.sample(range(3),3)
    pattern = rng.sample(range(3),3)
    # La fase centrale cambia identità rispetto al ciclo precedente e al successivo.
    fixed = rng.choice([j for j in range(3) if j!=pattern[0]])
    structured = (pattern*4)[:10]+[fixed]*10+(pattern*4)[:10]
    rest = structured if flow=="STR" else rng.choices(range(3),k=30)
    return dict(enumerate(first+rest,5))


def stream(seed,flow):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 2106<=seed<=2110 else i))%5 for i in range(5)]
    events = schedule(seed,flow)
    inverted = set()
    for c in range(1,38):
        if c in events:
            inverted.symmetric_difference_update([events[c]])
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if k in inverted:
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


def forecast(history):
    scores = {}
    for n in (2,5,12):
        data = [j for j in history[-n:] if j is not None]
        scores[str(n)] = [(1+data.count(k))/(3+len(data)) for k in range(3)]
    scores["mean"] = [sum(x)/3 for x in zip(*scores.values())]
    period = 0
    if len(history)>=3 and history[-1] is not None and len(set(history[-3:]))==1:
        period = 1
    else:
        for lag in range(2,6):
            tail = history[-lag:]
            if len(history)>=2*lag and None not in tail and len(set(tail))>1 and tail==history[-2*lag:-lag]:
                period = lag
                break
    scores["REG"] = ([.9 if k==history[-period] else .05 for k in range(3)] if period
                     else [(x+1/3)/2 for x in scores["mean"]])
    return period,scores


class Temporal(Economy):
    def __init__(self,model,policy):
        super().__init__(model,policy)
        self.rate = [1/3]*5
        self.damage = [.25]*5
        self.history = []
        self.signals = {}

    def prediction(self):
        period,fc = forecast(self.history)
        fc["EWMA"] = self.rate[:3]
        return dict(period=period,fc=fc)

    def close_cycle(self):
        hit = max(self.signals,key=self.signals.get)
        observation = hit if self.signals[hit]>.08 else None
        self.history = (self.history+[observation])[-12:]
        self.signals.clear()
        return observation

    def choose(self,k,support,bit,learn):
        slot,scores = Archive.choose(self,k,support,bit,learn)
        if not learn:
            return slot,scores
        self.denied = self.contest = None
        self.err = scores[self.active[k]]
        if slot==1 and k not in self.spare:
            if self.mature[k]<2:
                self.denied = "immature"
                return 0,scores
            if len(self.spare)==self.limit:
                pool = {**self.saved,k:self.current[k]}
                now,p = self.model.visit,sum(self.recent)/len(self.recent)
                base = {j:value("MIX",v,now,self.cost[j],self.utility[j],p) for j,v in pool.items()}
                period,fc = forecast(self.history+[k]) if k<3 else (0,None)
                bids = base
                if self.policy=="PRED":
                    bids = {j:self.rate[j]*self.damage[j] for j in pool}
                elif self.policy=="REG" and period:
                    bids = {j:.4*base[j]+.6*(fc["REG"][j] if j<3 else 0.) for j in pool}
                def victim(v):
                    return min(pool,key=lambda j:(v[j],pool[j][0],j))
                loser = victim(bids)
                self.contest = dict(bids=bids,loser=loser,mix=victim(base),lag=period)
                if loser==k:
                    self.denied = "full"
                    return 0,scores
                del self.spare[loser],self.saved[loser]
                self.active[loser] = 0
        return slot,scores

    def finish(self,k,batch,row):
        known = k in self.seen
        super().finish(k,batch,row)
        if k<3:
            self.signals[k] = self.err if known else 0.
        if known:
            self.rate[k] = .65*self.rate[k]+.35*(self.err>.08)
            if self.err>.08:
                self.damage[k] = .5*(self.damage[k]+min(1.,self.err))


def run(seed,trial,flow,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Adaptive(seed,genome,"FG")
    bank = Temporal(model,group)
    test = evaluation(seed)
    rows,cycles,predictions = [],[],[]
    for c,k,batch,idx,last in stream(seed,flow):
        if len(predictions)<c:
            predictions.append(bank.prediction())
        old = bank.read(k,test[0][k])
        row = bank.start(k,batch[:16])
        before = bank.read(k,test[0][k])
        steps = model.visit_task(k,batch,idx)
        assert next(steps) is None
        row.update(train8=training_error(model.net,batch),early=bank.read(k,test[0][k]))
        row.update(next(steps))
        steps.close()
        bank.finish(k,batch,row)
        if c==4 and k in (3,4):
            del model.memory[k]
        row.update(c=c,k=k,old=old,before=before,after=bank.read(k,test[0][k]),
                   stored=20*len(model.memory))
        rows.append(row)
        if last:
            predictions[-1]["obs"] = bank.close_cycle()
            cycles.append([bank.read(j,test[0][j]) for j in range(5)])
    assert model.gate.index==534
    return dict(seed=seed,trial=trial,flow=flow,group=group,rows=rows,cycles=cycles,
                archive=sorted(bank.spare),exam=exam(bank,seed,test),predictions=predictions)


def worker(args):
    return run(*args)


if __name__=="__main__":
    jobs = [(s,t,f,g) for s in SEEDS for t in TRIALS for f in FLOWS for g in GROUPS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(7) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%6==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
