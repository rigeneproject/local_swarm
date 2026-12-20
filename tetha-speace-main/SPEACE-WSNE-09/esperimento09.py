"""WSNE-09. Ambiente WSNE-08, controllore SI con maturazione e rilascio."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
import torch
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"SPEACE-WSNE-08"))
from esperimento08 import (Learner, BASE, evaluation, errors, flat, measure, update_map,
                           penalty_terms, alignment, regulate, store, SIZES, examples, TRIALS)

SEEDS = range(1201,1211)
PROFILES = {"M1":(1,.04),"M2":(2,.04),"M3":(3,.04),"T":(2,.02),"W":(2,.06)}
GROUPS = ["B"]+[p+"-"+m for p in PROFILES for m in "KDPR"]


def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1206<=seed<=1210 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if (k==1 and c>=5) or (k==2 and 6<=c<=9):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


class Mature(Learner):
    def __init__(self,seed,genome,group):
        super().__init__(seed,genome,"E2",group)
        p,self.rule = group.split("-") if group!="B" else ("M1","B")
        self.n,self.tau = PROFILES[p]
        self.streak = [0]*5
        self.shadow = {}
        self.snap = {}

    @torch.no_grad()
    def begin(self,k,batch):
        # Base class clears alarmed banks, but never releases SI for our group codes.
        row = super().begin(k,batch)
        restore = False
        previous = None
        if k in self.shadow:
            pair,snapshot,age = self.shadow[k]
            if self.rule=="R":
                pred = torch.func.functional_call(self.net,snapshot,(batch[:128,:7],),strict=True)
                previous = (pred[:,0]-batch[:128,7]).square().mean().item()
                restore = previous<=self.tau and previous+.02<=row["train_before"]
            if restore:
                self.maps[k],self.snap[k] = pair,snapshot
                del self.shadow[k]
                self.memory.pop(k,None)
            elif age==4:
                del self.shadow[k]
            else:
                self.shadow[k] = pair,snapshot,age+1
        release = row["alarm"] and not restore and k in self.maps and self.rule in ("D","P","R")
        if release:
            pair = self.maps.pop(k)
            if self.rule in ("P","R"):
                self.shadow[k] = pair,self.snap.pop(k,None),1
        if row["alarm"] or restore:
            self.streak[k] = 0
        row.update(restore=restore,release=release,old_mse=previous,
                   residual={j:age for j,(_,_,age) in self.shadow.items()})
        return row

    def terms(self):
        if not self.shadow:
            return penalty_terms(self.maps)
        active = self.maps.copy()
        for k,((imp,anchor),_,age) in self.shadow.items():
            active[k+5] = (imp*(2.**(-age)/imp.mean()),anchor)
        mass = sum(a for a,w in active.values())
        weighted = sum(a*w for a,w in active.values())
        scale = .1/mass.mean().clamp_min(1.)
        return scale*mass,scale*weighted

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
        terms = self.terms()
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
        self.streak[k] = self.streak[k]+1 if mse<=self.tau else 0
        row["streak"] = self.streak[k]
        save = use_si and self.streak[k]>=self.n
        if save:
            w = flat(params)
            imp = path.relu()/((w-start).square()+.001)
            assert imp.mean()>0
            self.maps[k] = update_map(self.maps.get(k),imp/imp.mean(),w)
            if self.rule=="R":
                self.snap[k] = {n:p.detach().clone() for n,p in net.named_parameters()}
        rg = torch.Generator().manual_seed(90000+self.seed*100+self.visit)
        self.memory[k] = store(net,batch,self.memory.get(k),rg)
        self.visit += 1
        row.update(train_after=mse,save=save,maps=sorted(self.maps),
                   mass={a:float(v[0].mean()) for a,v in self.maps.items()})
        yield row


def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Mature(seed,genome,group)
    test = evaluation(seed)
    rows,cycles = [],[]
    for c,k,batch,idx,last in stream(seed):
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
    return dict(seed=seed,trial=trial,group=group,rows=rows,cycles=cycles,
                external=measure(model.net,test[3]))


def worker(args):
    return run(*args)


if __name__=="__main__":
    jobs = [(s,t,g) for s in SEEDS for t in TRIALS for g in GROUPS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(5) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%21==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
