"""WSNE-10: reti condivise e modulari, E2, SI e ablazioni senza riaddestramento."""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
from torch import nn

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"SPEACE-WSNE-09"))
from esperimento09 import (Mature, BASE, evaluation, errors, flat, measure, update_map,
                           regulate, store, SIZES, examples, TRIALS, alignment as shared_alignment)

SEEDS = range(1301,1311)
GROUPS = ("S0","SG","I0","IL","F0","FG","FL","FR","U0","D0","DG","DL","DR")
COUNTS = dict(S=4737,I=4685,F=4735,U=4735,D=4775)


class Modular(nn.Module):
    def __init__(self,seed,kind):
        super().__init__()
        torch.manual_seed(seed)
        self.kind = kind
        h,j = (26,26) if kind=="I" else (40,21)
        if kind=="I":
            self.input_w = nn.Parameter(torch.empty(5,7,h))
            self.input_b = nn.Parameter(torch.zeros(5,1,h))
        else:
            self.core = nn.Linear(7,h)
            nn.init.xavier_uniform_(self.core.weight)
            nn.init.zeros_(self.core.bias)
        self.w = nn.Parameter(torch.empty(5,h,j))
        self.b = nn.Parameter(torch.zeros(5,1,j))
        self.out = nn.Parameter(torch.empty(5,j))
        self.bias = nn.Parameter(torch.zeros(5))
        for a in range(5):
            if kind=="I":
                nn.init.xavier_uniform_(self.input_w[a])
            nn.init.xavier_uniform_(self.w[a])
            nn.init.xavier_uniform_(self.out[a:a+1])
        if kind=="D":
            self.router = nn.Linear(7,5)
            nn.init.xavier_uniform_(self.router.weight)
            nn.init.zeros_(self.router.bias)

    def route(self,x):
        if self.kind=="D":
            return self.router(x).softmax(-1)
        if self.kind=="U":
            return torch.full_like(x[...,2:7],.2)
        return x[...,2:7]

    def parts(self,x):
        x = x.reshape(-1,7)
        if self.kind=="I":
            core = torch.baddbmm(self.input_b,x.expand(5,-1,-1),self.input_w).tanh()
        else:
            core = self.core(x).tanh().expand(5,-1,-1)
        hidden = torch.baddbmm(self.b,core,self.w).tanh()
        heads = torch.bmm(hidden,self.out.unsqueeze(2)).squeeze(2).T+self.bias
        return hidden.transpose(0,1),heads,self.route(x)

    def forward(self,x):
        _,heads,p = self.parts(x)
        return (heads*p).sum(-1).reshape(*x.shape[:-1],1)

    def local_mask(self,a):
        blocks = []
        for name,param in self.named_parameters():
            mask = torch.zeros_like(param)
            if "." not in name:
                assert param.shape[0]==5
                mask[a] = 1.
            blocks.append(mask)
        return flat(blocks)


@torch.no_grad()
def alignment(net,probe,banks):
    if not isinstance(net,Modular):
        return shared_alignment(net,probe,banks)
    chunks = [probe.flatten(0,1)]+[b.flatten(0,1) for b in banks]
    data = torch.cat(chunks)
    hidden,heads,p = net.parts(data[:,:7])
    delta = 2*((heads*p).sum(1,keepdim=True)-data[:,7:])*p
    grads = torch.cat([(delta[:,:,None]*hidden).flatten(1),delta],1)
    avg = torch.stack([x.mean(0) for x in grads.split([len(a) for a in chunks])])
    return nn.functional.cosine_similarity(avg[1:],avg[:1],dim=1).numpy()


@torch.no_grad()
def ablate(net,calibration,test,cycle):
    if not isinstance(net,Modular):
        return None
    dominant = net.route(calibration).mean(1).argmax(1)
    _,heads,route = net.parts(test[:,:,:7])
    heads,route = heads.view(5,-1,5),route.view(5,-1,5)
    y = test[:,:,7].clone()
    if cycle==12:
        y[1] = 1-y[1]
    pred = (heads*route).sum(-1)
    base = (pred-y).square().mean(1)
    disabled = ((pred-y)[:,:,None]-heads*route).square().mean(1)
    uniforme = (heads.mean(-1)-y).square().mean(1)
    return dict(dominant=dominant.tolist(),base=base.tolist(),
                route=route.mean(1).tolist(),spread=route.std(1).mean(1).tolist(),
                damage=(disabled-base[:,None]).tolist(),uniform=(uniforme-base).tolist())


class Lab(Mature):
    def __init__(self,seed,genome,group):
        kind,self.protection = group
        super().__init__(seed,genome,"B" if group[1]=="0" else "M3-"+("R" if group[1]=="R" else "D"))
        if kind!="S":
            self.net = Modular(seed,kind)
        assert flat(self.net.parameters()).numel()==COUNTS[kind]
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
            if self.protection in ("L","R"):
                with torch.no_grad():
                    dominant = int(net.route(batch[:,:7]).mean(0).argmax())
                    mask = net.local_mask(dominant)
                    row["selected"] = dominant
                    row["fraction"] = (imp@mask/imp.sum()).item()
                    imp = imp*mask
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



def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1306<=seed<=1310 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if (k==1 and c>=5) or (k==2 and 6<=c<=9):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]



def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Lab(seed,genome,group)
    generator = torch.Generator().manual_seed(seed+50000)
    x = torch.rand(512,2,generator=generator)
    calibration = torch.stack([examples(x,k)[:,:7] for k in range(5)])
    probes = {}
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
            if c in (4,12):
                probes[c] = ablate(model.net,calibration,test[0],c)
    assert model.gate.index==159
    return dict(seed=seed,trial=trial,group=group,probes=probes,rows=rows,cycles=cycles,
                external=measure(model.net,test[3]))


def worker(args):
    return run(*args)


if __name__=="__main__":
    jobs = [(s,t,g) for s in SEEDS for t in TRIALS for g in GROUPS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(5) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%13==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
