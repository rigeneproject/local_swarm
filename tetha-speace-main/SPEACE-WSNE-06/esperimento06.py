"""WSNE-06. Esecuzione offline sui tre regolatori WSNE-05 congelati."""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch

BASE = Path(__file__).resolve().parent.parent / "SPEACE-WSNE-05"
sys.path.insert(0,str(BASE))
from esperimento import network, examples, evaluation, errors, alignment, regulate, store, domain, transform, SIZES

TEST = range(801,811)
TRIALS = (51,52,53)
CONDS = ("libera","esclusa")
GROUPS = ("F","L","I","E0","E2","E5","P","L+","I+","E2+")


def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed>=806 else i))%5 for i in range(5)]
    for c in range(1,11):
        tasks = [k for k in order if not (k==4 and 5<=c<=7)]
        for k in tasks:
            x = transform(torch.rand(512,2,generator=rng),domain(c,"shift"))
            yield c,k,examples(x,k),torch.randint(512,(24,128),generator=rng),k==tasks[-1]


class Gate:
    def __init__(self, group, schedule=None):
        self.mode = group.rstrip("+")
        self.schedule = schedule
        self.v = self.prev = 0.
        self.theta = .35
        self.wait = self.index = 0

    def step(self,d):
        mode = self.mode
        self.index += 1
        self.v = .6*self.v+.4*d
        eligible = self.v>=self.theta and min(self.prev,d)>=.2
        blocked = self.wait>0
        if mode.startswith("E"):
            fire = eligible and not blocked
            self.wait = int(mode[1]) if fire else max(0,self.wait-1)
        elif mode=="P":
            fire = bool(self.schedule[self.index-1])
        else:
            fire = mode=="L" or (mode=="I" and self.index%4==0)
        record = [d,int(fire),int(blocked),int(eligible),self.v,self.theta]
        if mode.startswith("E"):
            self.theta = min(.75,max(.15,self.theta+.04*(int(fire)-.25)))
            if fire:
                self.v = 0.
        self.prev = d
        return fire,record


@torch.no_grad()
def archive(net,batch,old,rng,plus):
    mem = store(net,batch,old,rng)
    if plus:
        mem["targets"] = []
        for bank in mem["banks"]:
            y = bank[:,7]
            pred = net(bank[:,:7])[:,0]
            mask = (pred-y).abs()<=.1
            mem["targets"].append((torch.where(mask,.75*y+.25*pred,y),mask))
    return mem


def run(seed,cond,g,trial,genome,schedule=None):
    net = network(seed)
    gate = Gate(g,schedule)
    plus = g.endswith("+")
    test = evaluation(seed)
    genome = np.array(genome)
    offset = np.zeros(3)
    records,cycles,memory = [],[],{}
    hidden = False
    for i,(c,k,batch,idx,last) in enumerate(stream(seed)):
        if c==8 and k==4:
            hidden = False
        opt = torch.optim.Adam(net.parameters(),lr=.01)
        others = sorted(set(memory)-{k}-({4} if hidden else set()))
        row = dict(c=c,k=k,active=others,before=errors(net,test[0][k]).mean().item(),
                   windows=[],consolidated=0,sine_replays=0)
        if others:
            banks = [torch.stack([memory[j]["banks"][a] for j in others]) for a in range(3)]
            probe = torch.stack([memory[j]["probe"] for j in others])
            ref = torch.stack([memory[j]["ref"] for j in others])
            if plus:
                targets = [[torch.stack([memory[j]["targets"][a][b] for j in others])
                            for b in range(2)] for a in range(3)]
        for h in range(3):
            current = batch[idx[h*8:h*8+8]]
            if others:
                d = float(((errors(net,probe).mean(1)-ref).max()/.05).clamp(0,1))
                fire,record = gate.step(d)
                cos = alignment(net,probe,banks) if fire else None
                q,offset = regulate(genome,offset,d,cos)
                rg = torch.Generator().manual_seed(seed*1000+i*3+h)
                t = torch.randint(len(others),(8,32),generator=rg)
                u = torch.rand(8,32,generator=rg)
                pos = 0
                for a,n in enumerate(q):
                    sl = slice(pos,pos+n)
                    ids = (t[:,sl],(u[:,sl]*SIZES[a]).long())
                    chosen = banks[a][ids]
                    if plus:
                        chosen[:,:,7] = targets[a][0][ids]
                        row["consolidated"] += int(targets[a][1][ids].sum())
                    current[:,96+pos:96+pos+n] = chosen
                    pos += n
                row["sine_replays"] += int(current[:,96:,6].sum())
                row["windows"].append(record+q)
            for data in current:
                opt.zero_grad(set_to_none=True)
                loss = (net(data[:,:7]).squeeze(1)-data[:,7]).square().mean()
                loss.backward()
                opt.step()
            if h==0:
                row["early"] = errors(net,test[0][k]).mean().item()
        row["after"] = errors(net,test[0][k]).mean().item()
        rg = torch.Generator().manual_seed(90000+seed*100+i)
        memory[k] = archive(net,batch,memory.get(k),rg,plus)
        if cond=="esclusa" and c==4 and k==4:
            hidden = True
        row["stored"] = sum(len(m["probe"])+sum(map(len,m["banks"])) for m in memory.values())
        assert row["stored"]<=100
        records.append(row)
        if last:
            cycles.append(errors(net,test[0]).mean(1).tolist())
    assert gate.index==138
    return dict(seed=seed,cond=cond,g=g,trial=trial,blocks=records,cycles=cycles,
                OOD=errors(net,test[3]).mean(1).tolist())


def series(args):
    seed,cond,trial,genome = args
    schedule = None
    results = []
    for g in GROUPS:
        r = run(seed,cond,g,trial,genome,schedule)
        results.append(r)
        if g=="E2":
            fires = [w[1] for b in r["blocks"] for w in b["windows"]]
            schedule = np.random.default_rng(seed*100+trial).permutation(fires)
    return results


if __name__=="__main__":
    policies = json.loads((BASE/"politiche.json").read_text())
    jobs = [(s,c,t,policies[str(t)]["genome"]) for s in TEST for c in CONDS for t in TRIALS]
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(4) as pool:
        for i,results in enumerate(pool.map(series,jobs)):
            for r in results:
                f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            f.flush()
            print(i+1, "di",len(jobs),flush=True)
