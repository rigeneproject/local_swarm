"""WSNE-17. Politiche predittive con feedback differito e consigli CPM01."""
import json
import random
import math
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-16"))
from esperimento16 import (Adaptive,Archive,Economy,BASE,TRIALS,evaluation,examples,
                           exam,training_error,value)

SEEDS = range(2001,2011)
EXPERTS = ("UTIL","COST","MIX","PRED")
GROUPS = EXPERTS+("FIX","META","MCP")
FLOWS = ("REV","IID")


def schedule(seed,flow):
    rng = random.Random(30000+seed)
    order = rng.sample(range(3),3)
    events = dict(zip(range(5,8),order))
    for c in range(8,21):
        weights = (1,1,1) if flow=="IID" else (7,2,1) if c<14 else (1,2,7)
        events[c] = rng.choices(order,weights)[0]
    return events


def stream(seed,flow):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed>=2006 else i))%5 for i in range(5)]
    events = schedule(seed,flow)
    inverted = set()
    for c in range(1,21):
        if c in events:
            inverted.symmetric_difference_update([events[c]])
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if k in inverted:
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


def weights(losses):
    raw = [math.exp(-2*x) for x in losses]
    return [x/sum(raw) for x in raw]


class Predictive(Economy):
    def __init__(self,model,policy,resource):
        super().__init__(model,policy)
        self.resource = resource
        self.rate = [1/3]*5
        self.damage = [.25]*5
        self.losses = [0.]*4
        self.windows = []

    def choose(self,k,support,bit,learn):
        slot,scores = Archive.choose(self,k,support,bit,learn)
        if not learn:
            return slot,scores
        self.denied = None
        self.contest = None
        self.err = scores[self.active[k]]
        if slot==1 and k not in self.spare:
            if self.mature[k]<2:
                self.denied = "immature"
                return 0,scores
            if len(self.spare)==self.limit:
                pool = {**self.saved,k:self.current[k]}
                now,p = self.model.visit,sum(self.recent)/len(self.recent)
                def priority(j):
                    return [value(g,pool[j],now,self.cost[j],self.utility[j],p)
                            for g in EXPERTS[:3]]+[self.rate[j]*self.damage[j]]
                estimates = {j:priority(j) for j in pool}
                w = weights(self.losses) if self.policy in ("META","MCP") else [.25]*4
                if self.policy in EXPERTS:
                    w = [float(name==self.policy) for name in EXPERTS]
                bids = {j:sum(x*y for x,y in zip(w,v)) for j,v in estimates.items()}
                if self.policy=="MCP":
                    bids = {j:b*(.5+self.resource[j]) for j,b in bids.items()}
                def pick(scores):
                    return min(pool,key=lambda j:(scores[j],pool[j][0],j))
                votes = [pick({j:v[i] for j,v in estimates.items()}) for i in range(4)]
                loser = pick(bids)
                self.contest = dict(bids=bids,loser=loser,votes=votes,weights=w)
                if self.policy in ("META","MCP"):
                    self.windows.append((now,votes,{}))
                if loser==k:
                    self.denied = "full"
                    return 0,scores
                del self.spare[loser],self.saved[loser]
                self.active[loser] = 0
        return slot,scores

    def start(self,k,support):
        row = super().start(k,support)
        row["forecast"] = self.rate[k]
        return row

    def finish(self,k,batch,row):
        known = k in self.seen
        super().finish(k,batch,row)
        event = known and self.err>.08
        damage = min(1.,self.err)
        if known:
            self.rate[k] = .65*self.rate[k]+.35*event
            if event:
                self.damage[k] = .5*(self.damage[k]+damage)
        now = self.model.visit-1
        for start,votes,seen in self.windows:
            age = now-start
            if age>0 and event and k not in seen:
                seen[k] = damage*.9**(age-1)
            if age==10:
                self.losses = [.85*old+seen.get(j,0.) for old,j in zip(self.losses,votes)]
        self.windows = [v for v in self.windows if now-v[0]<10]


def profiles():
    info = json.loads(Path("profili.json").read_text(encoding="utf-8"))
    return [info["profiles"][str(k)]["R"] for k in range(5)]

def run(seed,trial,flow,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Adaptive(seed,genome,"FG")
    bank = Predictive(model,group,profiles())
    test = evaluation(seed)
    rows,cycles = [],[]
    for c,k,batch,idx,last in stream(seed,flow):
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
            cycles.append([bank.read(j,test[0][j]) for j in range(5)])
    assert model.gate.index==279
    return dict(seed=seed,trial=trial,flow=flow,group=group,rows=rows,cycles=cycles,
                archive=sorted(bank.spare),exam=exam(bank,seed,test))


def worker(args):
    return run(*args)


if __name__=="__main__":
    jobs = [(s,t,f,g) for s in SEEDS for t in TRIALS for f in FLOWS for g in GROUPS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(7) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%14==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
