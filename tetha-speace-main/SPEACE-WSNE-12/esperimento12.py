"""WSNE-12. Modulazione causale delle protezioni SI a ogni visita."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-11"))
from esperimento11 import Hierarchy, BASE, TRIALS, flat, examples, evaluation, measure, ablate


SEEDS = range(1501,1511)
GROUPS = "D111 Dwww D1ww DA DE DI DH FG F1w FA".split()
ADAPTIVE = {"DA","DE","DI","DH","FA"}


def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1506<=seed<=1510 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if (k==1 and c>=5) or (k==2 and 6<=c<=9):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]



def clip(v):
    return min(1.,max(0.,v))


def policy(group,error,conflict,history):
    e = 0. if group=="DE" else error
    h = .5 if group=="DH" else history
    params = ((.30,.45,.25,.75),(.02,.15,.30,1.),(.08,.35,.50,.95))
    return [clip(b+s*h+i*(0. if group=="DI" else c))*(1-d*e)**2
            for c,(b,s,i,d) in zip(conflict,params)]


class Adaptive(Hierarchy):
    def __init__(self,seed,genome,group):
        self.group = group
        self.history = [.5]*5
        base = ("FG" if group=="FA" else "D111") if group in ADAPTIVE else group
        super().__init__(seed,genome,base)
        self.nblocks = 2 if group.startswith("F") else 3

    def conflict(self,batch,others):
        if not others:
            return [0.]*self.nblocks

        def gradient(data):
            loss = (self.net(data[:,:7]).flatten()-data[:,7]).square().mean()
            return flat(torch.autograd.grad(loss,tuple(self.net.parameters())))

        current = gradient(batch[:128])
        memory = gradient(torch.cat([self.memory[j]["probe"] for j in others]))
        signals = []
        for i in range(self.nblocks):
            mask = self.blocks==i
            cos = torch.nn.functional.cosine_similarity(current[mask],memory[mask],dim=0)
            signals.append(clip(-float(cos)))
        return signals

    def begin(self,k,batch):
        row = super().begin(k,batch)
        if self.group in ADAPTIVE:
            mse = row["train_before"]
            if k in self.last:
                self.history[k] = .7*self.history[k]+.3*clip(1-mse/.08)
            h = sum(self.history[j] for j in self.maps)/len(self.maps) if self.maps else .5
            e = clip((mse-.02)/.08)
            i = self.conflict(batch,sorted(set(self.memory)-{k}))
            self.gains = policy(self.group,e,i,h)
            self.gain = torch.tensor(self.gains)[self.blocks]
            row.update(error=e,conflict=i,history=h)
        row["gains"] = self.gains[:self.nblocks]
        return row

def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Adaptive(seed,genome,group)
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
        row.update(si=model.strength,c=c,k=k,before=before,early=early,after=measure(model.net,test[0][k]),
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
    with open("conferma.jsonl","x",encoding="utf-8",newline="\n") as f, ProcessPoolExecutor(7) as pool:
        for i,r in enumerate(pool.map(worker,jobs),1):
            f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")
            if i%len(GROUPS)==0:
                f.flush()
                print(i,"di",len(jobs),flush=True)
