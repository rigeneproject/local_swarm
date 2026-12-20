"""WSNE-07. Sviluppo e conferma separati, interamente locali."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
import json
import sys
import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"SPEACE-WSNE-06"))
from esperimento06 import Gate, BASE, network, examples, evaluation, errors, alignment, regulate, store, domain, transform, SIZES

TRIALS = (51,52,53)
DEV = range(901,904)
TEST = range(1001,1011)
TASKS = (3,4)
GRID = {"EWC":[.001,.01,.1],"SI":[.001,.01,.1],"LOC":[.1,1.,10.]}
GROUPS = ("B","EWC","EWC-P","SI","SI-P","LOC","LOC-P","LOC-U")


def stream(seed,target):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed>=1006 else i))%5 for i in range(5)]
    i = 0
    for c in range(1,11):
        tasks = [k for k in order if not (k==target and 5<=c<=7)]
        for k in tasks:
            x = transform(torch.rand(512,2,generator=rng),domain(c,"shift"))
            yield i,c,k,examples(x,k),torch.randint(512,(24,128),generator=rng),k==tasks[-1]
            i += 1


def flat(items):
    return torch.cat([x.detach().flatten() for x in items])


@torch.no_grad()
def fisher(net,x):
    # Jacobiano analitico della rete tanh con uscita scalare.
    h1 = net.clock_mlp[:2](x)
    h2 = net.clock_mlp[2:](h1)
    d2 = (1-h2.square())*net.critic.weight
    d1 = (1-h1.square())*(d2@net.clock_mlp[2].weight)
    return flat([d1.square().T@x.square()/len(x),d1.square().mean(0),
                 d2.square().T@h1.square()/len(x),d2.square().mean(0),
                 h2.square().mean(0),torch.ones(1)])


def normalise(x):
    assert torch.isfinite(x).all() and x.min()>=0 and x.mean()>0
    return x/x.mean()


def permute(x,params,seed):
    rng = torch.Generator().manual_seed(700000+seed)
    return torch.cat([v[torch.randperm(v.numel(),generator=rng)]
                      for v in x.split([p.numel() for p in params])])


class Protection:
    def __init__(self,net,g,strength,importance,seed):
        params = list(net.parameters())
        self.g = g
        self.lam = strength
        imp = importance["SI" if g.startswith("SI") else "EWC"]
        if g.endswith("-P"):
            imp = permute(imp,params,seed)
        if g.startswith("LOC"):
            scale = (1+strength*imp).reciprocal()
            if g=="LOC-U":
                scale = torch.full_like(scale,scale.mean())
            self.factors = [v.view_as(p) for v,p in zip(scale.split([p.numel() for p in params]),params)]
        elif g!="B":
            self.ref = flat(params)
            self.imp = imp

    @torch.no_grad()
    def step(self,params,opt):
        if self.g=="B":
            opt.step()
        elif self.g.startswith("LOC"):
            before = [p.clone() for p in params]
            opt.step()
            for p,b,f in zip(params,before,self.factors):
                p.copy_(b+f*(p-b))
        else:
            penalty = self.imp*(flat(params)-self.ref)
            for p,z in zip(params,penalty.split([p.numel() for p in params])):
                p.grad.add_(z.view_as(p),alpha=self.lam)
            opt.step()


class State:
    def __init__(self,seed,trial,target):
        self.net = network(seed)
        self.seed,self.target = seed,target
        self.genome = np.array(json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"])
        self.gate = Gate("E2")
        self.offset = np.zeros(3)
        self.memory = {}
        self.cycles = []
        self.rows = []

    def block(self,item,test,protect=None,suspend=False):
        i,c,k,batch,idx,last = item
        net = self.net
        params = list(net.parameters())
        opt = torch.optim.Adam(params,lr=.01)
        others = sorted(set(self.memory)-{k})
        if protect is not None:
            assert self.target not in self.memory and k!=self.target
        row = dict(c=c,k=k,active=others,events=[],replay=0)
        if others:
            banks = [torch.stack([self.memory[j]["banks"][a] for j in others]) for a in range(3)]
            probe = torch.stack([self.memory[j]["probe"] for j in others])
            ref = torch.stack([self.memory[j]["ref"] for j in others])
        if suspend:
            start = flat(params)
            path = torch.zeros_like(start)
        for h in range(3):
            current = batch[idx[h*8:h*8+8]]
            if others:
                d = float(((errors(net,probe).mean(1)-ref).max()/.05).clamp(0,1))
                fire,record = self.gate.step(d)
                cos = alignment(net,probe,banks) if fire else None
                q,self.offset = regulate(self.genome,self.offset,d,cos)
                rg = torch.Generator().manual_seed(self.seed*1000+i*3+h)
                t = torch.randint(len(others),(8,32),generator=rg)
                u = torch.rand(8,32,generator=rg)
                pos = 0
                for a,n in enumerate(q):
                    sl = slice(pos,pos+n)
                    current[:,96+pos:96+pos+n] = banks[a][t[:,sl],(u[:,sl]*SIZES[a]).long()]
                    pos += n
                row["events"].append(record+q)
                row["replay"] += int(current[:,96:,2+self.target].sum())
            if protect is not None:
                assert current[:,:,2+self.target].count_nonzero()==0
            for data in current:
                opt.zero_grad(set_to_none=True)
                losses = (net(data[:,:7]).squeeze(1)-data[:,7]).square()
                if suspend:
                    grad = flat(torch.autograd.grad(losses[:96].mean(),params,retain_graph=True))
                    before = flat(params)
                losses.mean().backward()
                if protect is None:
                    opt.step()
                else:
                    protect.step(params,opt)
                if suspend:
                    path -= grad*(flat(params)-before)
            if h==0:
                row["early"] = errors(net,test[0][k]).mean().item()
        row["after"] = errors(net,test[0][k]).mean().item()
        if suspend:
            self.memory.pop(k)
            importance = dict(EWC=normalise(fisher(net,batch[:,:7])),
                              SI=normalise(path.clamp_min(0)/((flat(params)-start).square()+.001)))
        else:
            gen = torch.Generator().manual_seed(90000+self.seed*100+i)
            self.memory[k] = store(net,batch,self.memory.get(k),gen)
        row["stored"] = sum(len(m["probe"])+sum(map(len,m["banks"])) for m in self.memory.values())
        assert row["stored"]<=100
        self.rows.append(row)
        if last:
            self.cycles.append(dict(ID=errors(net,test[0]).mean(1).tolist(),
                                    local=errors(net,test[domain(c,"shift")]).mean(1).tolist()))
        if suspend:
            opt.zero_grad(set_to_none=True)
            return importance


def series(args):
    seed,trial,target,selected = args
    test = evaluation(seed)
    base = State(seed,trial,target)
    it = stream(seed,target)
    for item in it:
        if item[1:3]==(4,target):
            imp = base.block(item,test,suspend=True)
            break
        base.block(item,test)
    del item
    tail = list(it)
    assert tail[16][1:3]==(8,target) and all(z[2]!=target for z in tail[:16])
    variants = [(g,x) for g,grid in GRID.items() for x in grid] if selected is None else [
        (g,selected.get(g.split("-")[0],0.)) for g in GROUPS]
    result = []
    for g,x in variants:
        state = deepcopy(base)
        protection = Protection(state.net,g,x,imp,seed)
        for item in tail[:16]:
            state.block(item,test,protection)
        del protection
        score = errors(state.net,test[0][target]).mean().item()
        shift = (flat(state.net.parameters())-flat(base.net.parameters())).norm().item()
        for item in tail[16:]:
            state.block(item,test)
        assert state.gate.index==138
        other = np.delete(np.array([r["ID"] for r in state.cycles[4:7]]),target,axis=1).mean()
        record = dict(seed=seed,trial=trial,target=target,g=g,strength=x,return_mse=score,
                      other=other,J=score+other,displacement=shift)
        if selected is not None:
            record.update(blocks=state.rows,cycles=state.cycles,OOD=errors(state.net,test[3]).mean(1).tolist())
        result.append(record)
    return result


if __name__=="__main__":
    stage = sys.argv[1]
    assert stage in ("sviluppo","conferma")
    dev = stage=="sviluppo"
    selected = None if dev else json.loads(Path("intensita.json").read_text())
    jobs = [(s,t,k,selected) for s in (DEV if dev else TEST) for t in TRIALS for k in TASKS]
    scores = {(g,x):[] for g,grid in GRID.items() for x in grid}
    with open(stage+".jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(4) as pool:
        for i,rs in enumerate(pool.map(series,jobs)):
            for r in rs:
                f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
                if dev:
                    scores[r["g"],r["strength"]].append(r["J"])
            f.flush()
            print(i+1,"di",len(jobs),flush=True)
    if dev:
        selected = {g:min(grid,key=lambda x:np.mean(scores[g,x])) for g,grid in GRID.items()}
        Path("intensita.json").write_text(json.dumps(selected,indent=2)+"\n",newline="\n")
        print(selected)
