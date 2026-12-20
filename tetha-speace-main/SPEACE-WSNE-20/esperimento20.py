"""Esperimento longitudinale FG su CUDA. Eseguire dalla directory di raccolta."""
import ctypes as ct
import json
from pathlib import Path
import random
import sys
import time
import torch

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/"SPEACE-WSNE-19"
sys.path.insert(0,str(PREV))
from esperimento19 import Controller,Trust,Effort,BASE,schedule,stream,controls,evaluation,examples
from esperimento16 import probes
import calibra19 as hw

GROUPS = ["REG24","REG-A","CAL-A","ARB","META"]
priors = json.loads((PREV/"energia.json").read_text())["cal"]


def propose(role,p):
    now = time.time()
    profile = {key:p[key] for key in ("seconds","joules","quality")}
    node = dict(id="RTX-local",model="FG",local=True,veto=False,timestamp=now,
                wait_s=0,free_mib=torch.cuda.mem_get_info()[0]/2**20,profiles={role:profile})
    job = dict(role=role,private=True,extra_mib=64)
    reply = hw.cpm.propose(job,[node],{("RTX-local","FG",role)},{},now=now,mode="adaptive")
    assert reply["status"]=="PROPOSAL"
    return reply


class Arbitration(Trust):
    def __init__(self):
        super().__init__()
        self.expert = "CAL"
        self.gaps = []

    def predict(self,h):
        p,fc = super().predict(h)
        fc["raw"] = fc["CAL"]
        fc["CAL"] = fc[self.expert]
        return p,fc

    def close(self,h,p,fc,obs):
        self.observe(h,p,obs)
        if obs is not None:
            def loss(label):
                return sum((v-(j==obs))**2 for j,v in enumerate(fc[label]))/3
            self.gaps = (self.gaps+[loss("raw")-loss("REG")])[-6:]
        self.expert = ("REG" if len(self.gaps)>=2 and sum(self.gaps)>.005*len(self.gaps)
                       else "CAL")


def stamp():
    torch.cuda.synchronize()
    return hw.counter(),time.perf_counter()


def assessment(bank,seed,test):
    _,episodes = probes(seed)
    scores = []
    for k,b,support in episodes:
        j,_ = bank.choose(k,support.cuda(),None,False)
        def error(data):
            y = bank.outputs(k,data)[j]
            return float((y-(1-data[:,7] if b else data[:,7])).square().mean())
        scores.append([k,b,j,error(test[0][k]),error(test[3][k])])
    return scores


def run(seed,flow,g,short=False):
    torch.cuda.reset_peak_memory_stats()
    initial = stamp()
    trial = 51+(seed-2301)%3
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Effort(seed,genome,"FG")
    bank = Controller(model,"REG24" if g.startswith("REG") else "CAL24")
    bank.trust = trust = Arbitration()
    if g.startswith("REG"):
        trust.expert = "REG"
    hw.move(bank)
    test = [x.cuda() for x in evaluation(seed)]
    rng = torch.Generator().manual_seed(920000+seed)
    events = schedule(seed,flow)
    inverted = set()
    rows,cycles,advice = [],[],{}
    saving = 0
    if g=="META":
        advice = {m:propose(m,priors[m]) for m in ("FULL","AUTO")}
        f,a = [advice[m]["ranking"][0] for m in ("FULL","AUTO")]
        if a["quality"]>=f["quality"]-.01 and priors["AUTO"]["mse"]<=priors["FULL"]["mse"]+.005:
            saving = 1-a["estimated_j"]/f["estimated_j"]
    pauses = [0]*5
    for c,k,batch,idx,last in stream(seed,flow):
        if not rows or rows[-1]["c"]!=c:
            h = bank.history[:]
            p,fc = trust.predict(h)
            expert = trust.expert
            pred = fc["CAL"]
            if c in events:
                inverted.symmetric_difference_update([events[c]])
        batch = batch.cuda()
        known = k in bank.seen
        row = bank.start(k,batch[:16])
        before = bank.read(k,test[0][k])
        recover = known and (row["signal"]>.08 or row["changed"] and not row["created"])
        stable = known and not recover and row["mature"]>=2 and pauses[k]<2
        extend = g=="META" and stable and saving*(1-(pred[k] if k<3 else 0))>=.20
        eligible = (recover or extend) and g!="REG24" and (g!="META" or saving>0)
        check = controls(rng,k,k in inverted)
        row.update(model.train_budget(k,batch,idx,"AUTO" if eligible else "FULL",
                                      check.cuda() if eligible else None,min(row["scores"])))
        pauses[k] = pauses[k]+1 if extend and row["steps"]<24 else 0
        bank.finish(k,batch,row)
        if c==4 and k>=3:
            del model.memory[k]
        row.update(k=k,c=c,before=before,after=bank.read(k,test[0][k]),
                   recover=recover,extend=extend,eligible=eligible)
        rows.append(row)
        if last:
            obs = bank.close_cycle()
            if g in ("ARB","META"):
                trust.close(h,p,fc,obs)
            else:
                trust.observe(h,p,obs)
            errors = [bank.read(j,test[0][j]) for j in range(5)]
            cycles.append(dict(c=c,obs=obs,expert=expert,reg=fc["REG"],cal=fc["raw"],
                               pred=pred,errors=errors,end=stamp()))
            if short and c==8:
                break
    assert model.gate.index==sum(len(a["events"]) for a in rows)
    return dict(seed=seed,trial=trial,flow=flow,group=g,initial=initial,cycles=cycles,
                rows=rows,peak=torch.cuda.max_memory_allocated(),advice=advice,
                exam=assessment(bank,seed,test))


def order():
    rng = random.Random(202620)
    keys = [(s,f) for s in range(2301,2306) for f in ("STR","IID")]
    rng.shuffle(keys)
    return [(s,f,g) for s,f in keys for g in rng.sample(GROUPS,5)]


if __name__=="__main__":
    assert torch.cuda.device_count()==1
    hw.checked(hw.nv.nvmlInit_v2())
    hw.device = ct.c_void_p()
    hw.checked(hw.nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(hw.device)))
    try:
        hw.lab.alignment = hw.alignment
        run(2300,"STR","META",True)
        print("Warm-up completato",flush=True)
        meta = dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,
                    cpm_sha256=hw.digest)
        with open("hardware.json","x") as out:
            json.dump(meta,out,indent=2)
        with open("sequenze.jsonl","x",newline="\n") as out:
            for i,key in enumerate(order(),1):
                r = run(*key)
                out.write(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n")
                out.flush()
                print(i,key,(r["cycles"][-1]["end"][0]-r["initial"][0])/1000,flush=True)
    finally:
        hw.checked(hw.nv.nvmlShutdown())
