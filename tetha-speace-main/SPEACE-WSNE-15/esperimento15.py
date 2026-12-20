"""WSNE-15. Archivio limitato con maturazione e fusione verificata."""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-14"))
from esperimento14 import Archive, Adaptive, BASE, TRIALS, evaluation, examples, context, exam

SEEDS = range(1801,1811)
GROUPS = ("U5","B2","M2","F2","F1","T2","G2")


class Limited(Archive):
    def __init__(self,model,mode):
        super().__init__(model,"A16")
        self.mode = mode
        self.limit = int(mode[-1])
        self.mature = [0]*5

    def choose(self,k,support,bit,learn):
        slot,scores = super().choose(k,support,bit,learn)
        if learn:
            self.denied = None
            if slot==1 and k not in self.spare:
                if self.mode not in ("U5","B2") and self.mature[k]<2:
                    self.denied = "immature"
                elif len(self.spare)>=self.limit:
                    self.denied = "full"
                if self.denied:
                    slot = 0
        return slot,scores

    def start(self,k,support):
        row = self.route(k,support,None)
        assert len(self.spare)<=self.limit
        row.update(denied=self.denied,mature=self.mature[k],peak=len(self.spare))
        if row["changed"]:
            self.mature[k] = 0
        return row

    @torch.no_grad()
    def finish(self,k,batch,row):
        self.mature[k] = self.mature[k]+1 if row["train_after"]<=.04 else 0
        row["fusion"] = None
        if self.mode in ("F1","F2","G2") and k in self.spare:
            sample = batch[-64:]
            preds = self.outputs(k,sample)
            distance = float((preds[0]-preds[1]).square().mean())
            active = float((preds[self.active[k]]-sample[:,7]).square().mean())
            merged = tuple((p+q)*.5 for p,q in zip(self.head(k),self.spare[k]))
            w,b,out,bias = merged
            core = self.model.net.core(sample[:,:7]).tanh()
            pred = (core@w+b).tanh()@out+bias
            error = float((pred-sample[:,7]).square().mean())
            accept = distance<=.02 and error<=min(.04,active+.003)
            row["fusion"] = dict(distance=distance,active=active,error=error,accept=accept)
            if accept:
                for p,new in zip(self.head(k),merged):
                    p.copy_(new)
                del self.spare[k]
                self.active[k] = 0
                self.model.maps.pop(k,None)
                self.model.streak[k] = 0
                mem = self.model.memory[k]
                def mse(data):
                    return (self.model.net(data[:,:7]).flatten()-data[:,7]).square().mean()
                # La banca contiene solo etichette della versione attiva.
                mem["ref"] = mse(mem["probe"])
                self.model.last[k] = float(mse(batch))
                row["merged_train"] = self.model.last[k]
        row["used"] = len(self.spare)

def stream(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if 1806<=seed<=1810 else i))%5 for i in range(5)]
    for c in range(1,13):
        tasks = [k for k in order if not (k in (3,4) and 5<=c<=7)]
        for k in tasks:
            batch = examples(torch.rand(512,2,generator=rng),k)
            if context(c,k):
                batch[:,7] = 1-batch[:,7]
            yield c,k,batch,torch.randint(512,(24,128),generator=rng),k==tasks[-1]


def run(seed,trial,group):
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Adaptive(seed,genome,"FG")
    bank = Limited(model,group)
    test = evaluation(seed)
    rows,cycles = [],[]
    for c,k,batch,idx,last in stream(seed):
        old = bank.read(k,test[0][k])
        support = batch[:16].clone()
        if group in ("T2","G2") and (c,k)==(4,0):
            support[:,7] += .4
        row = bank.start(k,support)
        before = bank.read(k,test[0][k])
        steps = model.visit_task(k,batch,idx)
        assert next(steps) is None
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
