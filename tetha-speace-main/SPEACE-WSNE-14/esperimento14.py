"""WSNE-14. Archivio di moduli e selezione da esempi di supporto."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-12"))
from esperimento12 import Adaptive, BASE, TRIALS, evaluation, examples, measure

SEEDS = range(1701,1711)
GROUPS = ("S","P","E","A1","A16")


def context(c,k):
    return int((k==1 and c>=5) or (k==2 and 6<=c<=9))


def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1706<=seed<=1710 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if context(c,k):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


class Archive:
    def __init__(self,model,group):
        self.model = model
        self.group = group
        self.active = [0]*5
        self.spare = {}

    def head(self,k):
        net = self.model.net
        return net.w[k],net.b[k],net.out[k],net.bias[k]

    @torch.no_grad()
    def outputs(self,k,x):
        core = self.model.net.core(x[:,:7]).tanh()
        def predict(head):
            w,b,out,bias = head
            return (core@w+b).tanh()@out+bias
        preds = [predict(self.head(k))]
        if k in self.spare:
            preds.append(predict(self.spare[k]))
            if self.active[k]:
                preds.reverse()
        return torch.stack(preds)

    def choose(self,k,support,bit,learn):
        if self.group=="S":
            return 0,[]
        if self.group in ("P","E"):
            return bit,[]
        assert bit is None
        sample = support[:int(self.group[1:])]
        scores = (self.outputs(k,sample)-sample[:,7]).square().mean(1)
        if learn and k in self.model.last and len(scores)==1 and scores[0]>.08:
            return 1,scores.tolist()
        return int(scores.argmin()),scores.tolist()

    @torch.no_grad()
    def route(self,k,batch,bit):
        slot,scores = self.choose(k,batch,bit,True)
        changed = slot!=self.active[k]
        created = changed and k not in self.spare
        if changed:
            current = self.head(k)
            previous = tuple(p.clone() for p in current)
            if not created:
                for p,source in zip(current,self.spare[k]):
                    p.copy_(source)
            self.spare[k] = previous
            self.active[k] = slot
            for bank in (self.model.maps,self.model.last,self.model.memory):
                bank.pop(k,None)
            self.model.streak[k] = 0
        return dict(slot=slot,scores=scores,changed=changed,created=created)

    def read(self,k,data):
        if self.group=="P" and k in self.spare:
            y = self.outputs(k,data).mean(0)
            return [float((y-data[:,7]).square().mean()),float((y-(1-data[:,7])).square().mean())]
        return measure(self.model.net,data)


def probes(seed):
    rng = torch.Generator().manual_seed(seed+80000)
    calibration = torch.rand(512,2,generator=rng)
    tasks = [(k,b) for k in (1,2) for b in (0,1)]*16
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
    for k in (1,2):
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


def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Adaptive(seed,genome,"FG")
    bank = Archive(model,group)
    test = evaluation(seed)
    rows,cycles = [],[]
    for c,k,batch,idx,last in stream(seed):
        old = bank.read(k,test[0][k])
        row = bank.route(k,batch,context(c,k) if group in ("P","E") else None)
        before = bank.read(k,test[0][k])
        steps = model.visit_task(k,batch,idx)
        assert next(steps) is None
        row.update(next(steps))
        steps.close()
        if c==4 and k in (3,4):
            del model.memory[k]
        row.update(c=c,k=k,old=old,before=before,after=bank.read(k,test[0][k]),
                   stored=20*len(model.memory))
        rows.append(row)
        if last:
            cycles.append([bank.read(j,test[0][j]) for j in range(5)])
    assert model.gate.index==159
    return dict(seed=seed,trial=trial,group=group,rows=rows,cycles=cycles,
                archive=sorted(bank.spare),exam=exam(bank,seed,test))


def worker(args):
    return run(*args)


if __name__=="__main__":
    jobs = [(s,t,g) for s in SEEDS for t in TRIALS for g in GROUPS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(7) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%len(GROUPS)==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
