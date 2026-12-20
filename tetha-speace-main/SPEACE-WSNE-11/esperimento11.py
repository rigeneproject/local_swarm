"""WSNE-11. Controllo separato della penalità di Synaptic Intelligence."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-10"))
from esperimento10 import (Lab, BASE, TRIALS, flat, examples, evaluation, measure, ablate)

SEEDS = range(1401,1411)
BINARY = ["D"+"".join(p) for p in product("01",repeat=3)]
GROUPS = BINARY + ["D1w1","D1ww","Dw1w","Dwww","DL","FG","FL","F1w"]


class Hierarchy(Lab):
    def __init__(self,seed,genome,group):
        control = group if group in ("DL","FG","FL") else group[0]+"G"
        super().__init__(seed,genome,control)
        code = ("111" if group==control else group[1:])
        self.gains = [dict(zip("0w1",(0.,.1,1.)))[v] for v in code]
        blocks = []
        for name,p in self.net.named_parameters():
            block = 0 if name.startswith("core.") else 2 if name.startswith("router.") else 1
            blocks.append(torch.full_like(p,block))
        self.blocks = flat(blocks).long()
        self.gain = torch.tensor(self.gains)[self.blocks]

    def terms(self):
        pair = super().terms()
        self.strength = [0.]*3
        if pair is None:
            return None
        mass,weighted = (v*self.gain for v in pair)
        self.strength = (torch.bincount(self.blocks,weights=mass,minlength=3)/mass.numel()).tolist()
        return mass,weighted

def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1406<=seed<=1410 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if (k==1 and c>=5) or (k==2 and 6<=c<=9):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]



def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Hierarchy(seed,genome,group)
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
