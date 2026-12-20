"""WSNE-13. Ancore SI transitorie dopo il riapprendimento."""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-12"))
from esperimento12 import Adaptive, BASE, TRIALS, examples, evaluation, measure, ablate, clip
from esperimento09 import errors

SEEDS = range(1601,1611)
GROUPS = ("DA","RI","RP","RD","RA","FG")


def factor(mode,age,previous,locked,mse,ref,history,conflict):
    if mode=="RI":
        return 1.
    if mode=="RP":
        return min(1.,age/3)
    if mode=="RD":
        return float(locked or (age>=2 and max(previous,mse)<=.04 and abs(previous-mse)<=.01))
    assert mode=="RA"
    return clip(.1+.2*history+.4*conflict+.6*clip((mse-ref)/.05))


class Reconsolidation(Adaptive):
    def __init__(self,seed,genome,group):
        super().__init__(seed,genome,"FG" if group=="FG" else "DA")
        self.mode = group
        self.pending = {}

    def begin(self,k,batch):
        self.pending.pop(k,None)
        row = super().begin(k,batch)
        # L'allarme azzera la serie e cancella la vecchia mappa prima della visita.
        self.n = 1 if self.mode.startswith("R") and row["alarm"] else 3
        self.weights = {}
        row["bridges"] = {}
        for j,state in self.pending.items():
            mem = self.memory[j]
            mse = float(errors(self.net,mem["probe"]).mean())
            ref = float(mem["ref"])
            age = self.visit-state["birth"]
            conflict = max(self.conflict(batch,[j]))
            q = factor(self.mode,age,state["prev"],state["locked"],mse,ref,self.history[j],conflict)
            self.weights[j] = q
            state.update(prev=mse,locked=q==1.)
            row["bridges"][j] = dict(age=age,mse=mse,ref=ref,h=self.history[j],conflict=conflict,q=q)
        return row

    def terms(self):
        pair = super().terms()
        for j,q in self.weights.items():
            if q>0:
                importance,anchor = self.pending[j]["pair"]
                mass = .02*q*importance
                add = mass,mass*anchor
                pair = add if pair is None else (pair[0]+add[0],pair[1]+add[1])
        return pair

    def visit_task(self,k,batch,idx):
        steps = super().visit_task(k,batch,idx)
        yield next(steps)
        row = next(steps)
        steps.close()
        row["created"] = self.n==1 and row["save"]
        if row["created"]:
            assert k not in row["protected"] and row["streak"]==1
            pair = self.maps.pop(k)
            assert abs(float(pair[0].mean())-1)<1e-5
            self.pending[k] = dict(pair=pair,birth=self.visit-1,prev=None,locked=False)
            row["save"] = False
            row["maps"].remove(k)
            del row["mass"][k]
        self.n = 3
        yield row

def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1606<=seed<=1610 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if (k==1 and c>=5) or (k==2 and 6<=c<=9):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]



def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Reconsolidation(seed,genome,group)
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
            model.pending.pop(k,None)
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
