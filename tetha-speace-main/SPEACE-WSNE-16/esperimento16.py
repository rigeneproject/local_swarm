"""WSNE-16. Decisioni di ammissione e sostituzione a budget costante."""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-15"))
from esperimento15 import Limited, Adaptive, BASE, TRIALS, evaluation, examples
from esperimento14 import Archive

SEEDS = range(1901,1911)
GROUPS = ("KEEP","LRU","LFU","COST","UTIL","MIX")
FLOWS = ("PM","MP")


def switches(flow):
    first,second = (1,2) if flow=="PM" else (2,1)
    return {first:(5,8,11,14),second:(6,10,13,16),0:(7,12,15)}


def stream(seed,flow):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed>=1906 else i))%5 for i in range(5)]
    calendar = switches(flow)
    for c in range(1,17):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if sum(c>=i for i in calendar.get(k,()))%2:
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


def value(policy,record,now,cost,utility,p):
    last,n = record
    if policy=="MIX":
        return .15/(1+(now-last)/5)+.15*n/(n+3)+(.5-.25*p)*cost+(.2+.25*p)*utility
    return {"KEEP":0.,"LRU":last,"LFU":n,"COST":cost,"UTIL":utility}[policy]


class Economy(Limited):
    def __init__(self,model,policy):
        super().__init__(model,"F2")
        self.policy = policy
        self.current = [(-1,0)]*5
        self.saved = {}
        self.cost = [None]*5
        self.utility = [0.]*5
        self.recent = []
        self.seen = set()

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
                now = self.model.visit
                p = sum(self.recent)/len(self.recent)
                bids = {j:value(self.policy,v,now,self.cost[j],self.utility[j],p)
                        for j,v in pool.items()}
                loser = k if self.policy=="KEEP" else min(pool,key=lambda j:(bids[j],pool[j][0],j))
                self.contest = dict(bids=bids,loser=loser,p=p,cost={j:self.cost[j] for j in pool})
                if loser==k:
                    self.denied = "full"
                    return 0,scores
                del self.spare[loser],self.saved[loser]
                self.active[loser] = 0
        return slot,scores

    def start(self,k,support):
        row = super().start(k,support)
        if row["changed"]:
            old = self.current[k]
            self.current[k] = self.saved.get(k,(-1,0))
            self.saved[k] = old
        row.update(contest=self.contest,signal=self.err)
        return row

    def finish(self,k,batch,row):
        super().finish(k,batch,row)
        if k not in self.spare:
            self.saved.pop(k,None)
        assert set(self.saved)==set(self.spare)
        reuse = row["changed"] and not row["created"]
        if self.cost[k] is None or (self.err>.08 and not reuse):
            observed = row["train8"]/(row["train8"]+.02)
            self.cost[k] = observed if self.cost[k] is None else .5*(self.cost[k]+observed)
        if k in self.seen:
            reward = min(1.,self.err/.25)*max(0.,1-row["train_after"]/.08)
            self.utility[k] = .65*self.utility[k]+.35*reward
        self.seen.add(k)
        self.recent = (self.recent+[int(self.err>.08)])[-10:]
        self.current[k] = self.model.visit-1,self.current[k][1]+1

def probes(seed):
    rng = torch.Generator().manual_seed(seed+80000)
    calibration = torch.rand(512,2,generator=rng)
    tasks = [(k,b) for k in (0,1,2) for b in (0,1)]*16
    episodes = []
    for i in torch.randperm(len(tasks),generator=rng):
        k,b = tasks[i]
        support = examples(torch.rand(16,2,generator=rng),k)
        if b:
            support[:,7] = 1-support[:,7]
        episodes.append((k,b,support))
    return calibration,episodes


@torch.no_grad()
def exam(bank,seed,test):
    calibration,episodes = probes(seed)
    matrices = {}
    for k in (0,1,2):
        def losses(data):
            preds = bank.outputs(k,data)
            if bank.group=="P":
                preds = torch.cat([preds,preds.mean(0,keepdim=True)])
            targets = torch.stack([data[:,7],1-data[:,7]])
            return (preds[:,None,:]-targets).square().mean(-1).tolist()
        matrices[k] = dict(cal=losses(examples(calibration,k)),inside=losses(test[0][k]),
                           outside=losses(test[3][k]))
    choices = []
    for k,b,support in episodes:
        slot,scores = bank.choose(k,support,b if bank.group in ("P","E") else None,False)
        choices.append([k,b,2 if bank.group=="P" else slot,scores])
    return dict(matrices=matrices,choices=choices)



@torch.no_grad()
def training_error(net,batch):
    return float((net(batch[:,:7]).flatten()-batch[:,7]).square().mean())


def run(seed,trial,flow,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Adaptive(seed,genome,"FG")
    bank = Economy(model,group)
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
    assert model.gate.index==219
    return dict(seed=seed,trial=trial,flow=flow,group=group,rows=rows,cycles=cycles,
                archive=sorted(bank.spare),exam=exam(bank,seed,test))


def worker(args):
    return run(*args)


if __name__=="__main__":
    jobs = [(s,t,f,g) for s in SEEDS for t in TRIALS for f in FLOWS for g in GROUPS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(7) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%12==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
