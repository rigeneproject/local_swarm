"""WSNE-08. Simulatore e apprendista separati. Esecuzione locale su CPU."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"SPEACE-WSNE-07"))
from esperimento07 import (Gate, BASE, network, examples, evaluation, errors, alignment,
                           regulate, store, domain, transform, SIZES, flat)

SEEDS = range(1101,1111)
TRIALS = (51,52,53)
ENVS = ("stabile","variabile")
MODES = ("F","E2")
STRATEGIES = ("B","S","G","A")


def flip(env,c,k):
    return env=="variabile" and ((k==1 and c>=5) or (k==2 and 6<=c<=9))


def stream(seed,env):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed>=1106 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if flip(env,c,k):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


@torch.no_grad()
def update_map(old,importance,weights):
    if old is None:
        return importance,weights
    previous,anchor = old
    mass = .8*previous+importance
    numerator = .8*previous*anchor+importance*weights
    return mass,torch.where(mass>0,numerator/mass.clamp_min(1e-30),weights)


@torch.no_grad()
def penalty_terms(maps):
    if not maps:
        return None
    mass = sum(a for a,w in maps.values())
    weighted = sum(a*w for a,w in maps.values())
    scale = .1/mass.mean()
    return scale*mass,scale*weighted


class Learner:
    def __init__(self,seed,genome,mode,strategy):
        self.seed = seed
        self.net = network(seed)
        self.genome = np.array(genome)
        self.strategy = strategy
        self.gate = Gate(mode)
        self.offset = np.zeros(3)
        self.memory,self.maps,self.last = {},{},{}
        self.visit = 0

    def begin(self,k,batch):
        err = errors(self.net,batch[:128]).mean().item()
        threshold = max(.08,3*self.last[k]) if k in self.last else None
        alarm = threshold is not None and err>threshold
        release = alarm and self.strategy=="A" and k in self.maps
        if alarm:
            self.memory.pop(k,None)
        if release:
            del self.maps[k]
        return dict(train_before=err,threshold=threshold,alarm=alarm,release=release)

    def visit_task(self,k,batch,idx):
        row = self.begin(k,batch)
        net = self.net
        params = list(net.parameters())
        opt = torch.optim.Adam(params,lr=.01)
        others = sorted(set(self.memory)-{k})
        row.update(active=others,events=[],protected=sorted(self.maps))
        if others:
            banks = [torch.stack([self.memory[j]["banks"][a] for j in others]) for a in range(3)]
            probe = torch.stack([self.memory[j]["probe"] for j in others])
            ref = torch.stack([self.memory[j]["ref"] for j in others])
        use_si = self.strategy!="B"
        if use_si:
            start = flat(params)
            path = torch.zeros_like(start)
        terms = penalty_terms(self.maps)
        sizes = [p.numel() for p in params]
        for h in range(3):
            current = batch[idx[h*8:h*8+8]]
            if others:
                d = float(((errors(net,probe).mean(1)-ref).max()/.05).clamp(0,1))
                fire,record = self.gate.step(d)
                cos = alignment(net,probe,banks) if fire else None
                q,self.offset = regulate(self.genome,self.offset,d,cos)
                rg = torch.Generator().manual_seed(self.seed*1000+self.visit*3+h)
                t = torch.randint(len(others),(8,32),generator=rg)
                u = torch.rand(8,32,generator=rg)
                pos = 0
                for a,n in enumerate(q):
                    sl = slice(pos,pos+n)
                    current[:,96+pos:96+pos+n] = banks[a][t[:,sl],(u[:,sl]*SIZES[a]).long()]
                    pos += n
                row["events"].append(record+q)
                assert set(current[:,96:,2:7].argmax(2).unique().tolist())<=set(others)
            for data in current:
                opt.zero_grad(set_to_none=True)
                losses = (net(data[:,:7]).squeeze(1)-data[:,7]).square()
                if use_si:
                    before = flat(params)
                    grad = flat(torch.autograd.grad(losses[:96].mean(),params,retain_graph=True)) if others else None
                losses.mean().backward()
                if use_si and grad is None:
                    grad = flat(p.grad for p in params)
                if terms is not None:
                    penalty = terms[0]*before-terms[1]
                    for p,z in zip(params,penalty.split(sizes)):
                        p.grad.add_(z.view_as(p))
                opt.step()
                if use_si:
                    path -= grad*(flat(params)-before)
            if h==0:
                yield None
        mse = errors(net,batch).mean().item()
        self.last[k] = mse
        save = use_si and (self.strategy=="S" or mse<=.04)
        if save:
            w = flat(params)
            imp = path.relu()/((w-start).square()+.001)
            assert imp.mean()>0
            self.maps[k] = update_map(self.maps.get(k),imp/imp.mean(),w)
        rg = torch.Generator().manual_seed(90000+self.seed*100+self.visit)
        self.memory[k] = store(net,batch,self.memory.get(k),rg)
        self.visit += 1
        row.update(train_after=mse,save=save,maps=sorted(self.maps),
                   mass={a:float(v[0].mean()) for a,v in self.maps.items()})
        yield row


@torch.no_grad()
def measure(net,data):
    y = net(data[...,:7]).squeeze(-1)
    return torch.stack([(y-data[...,7]).square().mean(-1),
                        (y-(1-data[...,7])).square().mean(-1)],dim=-1).tolist()


def run(seed,trial,env,mode,strategy):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Learner(seed,genome,mode,strategy)
    test = evaluation(seed)
    rows,cycles = [],[]
    for c,k,batch,idx,last in stream(seed,env):
        before = measure(model.net,test[0][k])
        steps = model.visit_task(k,batch,idx)
        assert next(steps) is None
        early = measure(model.net,test[0][k])
        row = next(steps)
        steps.close()
        if c==4 and k in (3,4):
            del model.memory[k]
        row.update(c=c,k=k,before=before,early=early,after=measure(model.net,test[0][k]),
                   stored=20*len(model.memory))
        rows.append(row)
        if last:
            cycles.append(measure(model.net,test[0]))
    assert model.gate.index==159
    return dict(seed=seed,trial=trial,env=env,mode=mode,strategy=strategy,rows=rows,
                cycles=cycles,external=measure(model.net,test[3]))


def worker(args):
    return [run(*args,st) for st in STRATEGIES]


if __name__=="__main__":
    jobs = [(s,t,e,m) for s in SEEDS for t in TRIALS for e in ENVS for m in MODES]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(4) as pool:
        for i,rs in enumerate(pool.map(worker,jobs)):
            for r in rs:
                f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            f.flush()
            print(i+1,"di",len(jobs),flush=True)
