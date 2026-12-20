"""WSNE-19. Previsioni congelate prima del ciclo e politica selezionata online."""
import json
import random

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch


from collections import defaultdict
from sforzo import Effort,recovery,controls
from esperimento18 import Temporal,Archive,BASE,TRIALS,evaluation,examples,exam,value,forecast


class Trust:
    def __init__(self):
        self.stats = defaultdict(lambda:[1,3])
        self.last = 0
        self.run = [1,3]

    @staticmethod
    def keys(h,p):
        return p,tuple(h[-p:])

    def predict(self,h):
        p,fc = forecast(h)
        prob = [1/3]*3
        if p:
            prior = [self.stats.get(key,(1,3)) for key in self.keys(h,p)]
            streak = self.run if self.last==p else (1,3)
            q = max(1/3,sum(a/b for a,b in prior)/4+.5*streak[0]/streak[1])
            prob = [(1-q)/2]*3
            prob[h[-p]] = q
        fc["CAL"] = prob
        return p,fc

    def observe(self,h,p,obs):
        if p!=self.last:
            self.run = [1,3]
        self.last = p
        if p:
            for pair in [self.run]+[self.stats[key] for key in self.keys(h,p)]:
                pair[0] += int(h[-p]==obs)
                pair[1] += 1


SEEDS = range(2201,2211)
GROUPS = ("REG24","CAL24","AUTO")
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
    order = [(seed-1+(-i if 2206<=seed<=2210 else i))%5 for i in range(5)]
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


class Controller(Temporal):
    def __init__(self,model,policy):
        super().__init__(model,policy)
        self.trust = Trust()

    def prediction(self):
        period,fc = self.trust.predict(self.history)
        fc["EWMA"] = self.rate[:3]
        return dict(period=period,fc=fc)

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
                period,fc = self.trust.predict(self.history+[k]) if k<3 else (0,None)
                bids = base
                if period:
                    probs = fc["REG" if self.policy=="REG24" else "CAL"]
                    if max(probs)>=.5:
                        bids = {j:.4*base[j]+.6*(probs[j] if j<3 else 0.) for j in pool}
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


def run(seed,trial,flow,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Effort(seed,genome,"FG")
    bank = Controller(model,group)
    test = evaluation(seed)
    rng = torch.Generator().manual_seed(920000+seed)
    events,inverted = schedule(seed,flow),set()
    rows,cycles,predictions = [],[],[]
    for c,k,batch,idx,last in stream(seed,flow):
        if len(predictions)<c:
            predictions.append(bank.prediction())
            if c in events:
                inverted.symmetric_difference_update([events[c]])
        old = bank.read(k,test[0][k])
        checks = controls(rng,k,k in inverted)
        row = recovery(bank,k,batch,idx,checks,"AUTO" if group=="AUTO" else "FULL",test[0][k])
        if c==4 and k in (3,4):
            del model.memory[k]
        row.update(c=c,k=k,old=old,after=bank.read(k,test[0][k]),
                   stored=20*len(model.memory))
        rows.append(row)
        if last:
            h = bank.history[:]
            predictions[-1]['obs'] = bank.close_cycle()
            bank.trust.observe(h,predictions[-1]['period'],predictions[-1]['obs'])
            cycles.append([bank.read(j,test[0][j]) for j in range(5)])
    assert model.gate.index==sum(len(a["events"]) for a in rows)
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
