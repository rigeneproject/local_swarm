"""WSNE-22. Protezione parametrica decisa prima delle assenze."""
import ctypes as ct
import json
from pathlib import Path
import random
import sys
import torch

previous = Path(__file__).resolve().parents[1]/"SPEACE-WSNE-21"
sys.path.insert(0,str(previous))
from esperimento21 import (Controller,Arbitration,Effort,BASE,schedule,controls,evaluation,
                           hw,propose,stamp,assessment,priors,profiles,allocate,quota)
from esperimento19 import examples
from sforzo import flat

GROUPS = ["REG24","META","SEL","FRAG","ANT","PLAN"]
PREVENT = ("FRAG","ANT","PLAN")


def stream(seed,flow):
    rng = torch.Generator().manual_seed(seed+5000)
    events = schedule(seed,flow)
    order = [(seed-1+j)%5 for j in range(5)]
    absent = {}
    for k in (3,4):
        draw = random.Random(100000+seed*10+k)
        start = 1
        absent[k] = set()
        while start<=37:
            start += draw.randint(4,7)
            absent[k].update(range(start,start+3))
            start += 3
    inverted = set()
    for c in range(1,38):
        if c in events:
            inverted.symmetric_difference_update([events[c]])
        tasks = [k for k in order if c not in absent.get(k,())]
        for k in tasks:
            data = examples(torch.rand(512,2,generator=rng),k)
            if k in inverted:
                data[:,7] = 1-data[:,7]
            yield c,k,data,torch.randint(512,(24,128),generator=rng),tasks


class Hazard:
    def __init__(self):
        self.age = {3:0,4:0}
        self.counts = {}

    def observe(self,tasks):
        for k in (3,4):
            age = self.age[k]
            if age:
                pair = self.counts.setdefault(age,[0,0])
                pair[0] += int(k not in tasks)
                pair[1] += 1
            self.age[k] = age+1 if k in tasks else 0

    def predict(self,k):
        hit,total = self.counts.get(self.age[k],(0,0))
        return (1+hit)/(5+total)


class Preventive(Effort):
    def __init__(self,*args):
        super().__init__(*args)
        self.anchors = {}

    def drift(self,k):
        if k not in self.maps:
            return None
        imp,w = self.maps[k]
        return float((imp*(flat(self.net.parameters())-w).square()).sum()/imp.sum())

    def protect(self,k,batch):
        pars = tuple(self.net.parameters())
        squared = []
        for x in batch.chunk(4):
            loss = (self.net(x[:,:7]).flatten()-x[:,7]).square().mean()
            squared.append(flat(torch.autograd.grad(loss,pars)).square())
        imp = torch.stack(squared).mean(0)
        imp = (imp/imp.mean().clamp_min(1e-12)).clamp(max=30)
        self.anchors[k] = (.15*imp,flat(pars))

    def terms(self):
        pair = super().terms()
        for mass,w in self.anchors.values():
            if pair is None:
                pair = mass,mass*w
            else:
                pair = pair[0]+mass,pair[1]+mass*w
        return pair


def prevention(g,k,model,row,hazard,pred,budget,ratio):
    model.anchors.pop(k,None)
    row["extra"] = sorted(model.anchors)
    if k<3:
        return False
    age = hazard.age[k]
    prob = hazard.predict(k)
    row.update(age=age,hazard=prob)
    if g not in PREVENT or age<2:
        return False
    drift = model.drift(k) if g!="ANT" else None
    frag = .5*min(1,min(row["scores"])/.04)+.5*(.5 if drift is None else min(1,drift/.001))
    score,threshold = {"FRAG":(frag,.40),"ANT":(prob,.25),
                       "PLAN":(.4*frag+.4*prob+.2*max(pred),
                               .40+.35*(ratio-budget["effective"]))}[g]
    row.update(drift=drift,priority=score,cutoff=threshold)
    return score>=threshold


def run(seed,flow,g,short=False):
    torch.cuda.reset_peak_memory_stats()
    initial = stamp()
    trial = 51+(seed-2501)%3
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    model = Preventive(seed,genome,"FG")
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
    profiles_cpm = {m:propose("quota-"+m,profiles[m]["mean"]) for m in ("REG24","META")}
    full,low = [profiles_cpm[m]["ranking"][0]["estimated_j"] for m in ("REG24","META")]
    total = 0.
    previous_visit = [0]*5
    pauses = [0]*5
    hazard = Hazard()
    for c,k,batch,idx,tasks in stream(seed,flow):
        last = k==tasks[-1]
        if not rows or rows[-1]["c"]!=c:
            spent = (cycles[-1]["end"][0]-initial[0])/1000 if cycles else 0.
            hazard.observe(tasks)
            for missing in {3,4}-set(tasks):
                model.memory.pop(missing,None)
            budget = allocate("SEL" if g in PREVENT else g,quota(seed-100,c),len(tasks),
                              full,low/full,total-spent)
            total += budget["grant"]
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
        probability = pred[k] if k<3 else 0.
        gap = known and c-previous_visit[k]>1
        risk = known and (gap or (min(row["scores"])>.02 and probability<.5))
        preventive = prevention(g,k,model,row,hazard,pred,budget,low/full)
        row["preventive"] = preventive
        protected_visit = (g=="SEL" or g in PREVENT) and (risk or preventive)
        if g=="SEL" or g in PREVENT:
            extend = known and not recover and row["mature"]>=2 and pauses[k]<budget["limit"]
            eligible = (recover or extend) and not protected_visit
        row.update(risk=risk,reserved=protected_visit,gap=gap)
        previous_visit[k] = c
        check = controls(rng,k,k in inverted)
        row.update(model.train_budget(k,batch,idx,"AUTO" if eligible else "FULL",
                                      check.cuda() if eligible else None,min(row["scores"])))
        pauses[k] = pauses[k]+1 if extend and row["steps"]<24 else 0
        bank.finish(k,batch,row)
        if preventive:
            model.protect(k,batch)
        row.update(k=k,c=c,before=before,after=bank.read(k,test[0][k]),
                   recover=recover,extend=extend,eligible=eligible)
        rows.append(row)
        if last:
            obs = bank.close_cycle()
            if g!="REG24":
                trust.close(h,p,fc,obs)
            else:
                trust.observe(h,p,obs)
            errors = [bank.read(j,test[0][j]) for j in range(5)]
            cycles.append(dict(c=c,obs=obs,expert=expert,reg=fc["REG"],cal=fc["raw"],
                               pred=pred,errors=errors,budget=budget,end=stamp()))
            if short and c==8:
                break
    assert model.gate.index==sum(len(a["events"]) for a in rows)
    return dict(seed=seed,trial=trial,flow=flow,group=g,initial=initial,cycles=cycles,
                rows=rows,peak=torch.cuda.max_memory_allocated(),advice=advice,
                profiles=profiles_cpm,exam=assessment(bank,seed,test))


def order():
    rng = random.Random(202622)
    keys = [(s,f) for s in range(2501,2506) for f in ("STR","IID")]
    rng.shuffle(keys)
    jobs = [(s,f,g) for s,f in keys for g in rng.sample(GROUPS,len(GROUPS))]


    assert len(set(jobs))==len(jobs)==60
    assert all(set(j[2] for j in jobs[i:i+6])==set(GROUPS) for i in range(0,60,6))
    return jobs


if __name__=="__main__":
    assert torch.cuda.device_count()==1
    hw.checked(hw.nv.nvmlInit_v2())
    hw.device = ct.c_void_p()
    hw.checked(hw.nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(hw.device)))
    try:
        hw.lab.alignment = hw.alignment
        run(2500,"STR","PLAN",True)
        print("Warm-up completato",flush=True)
        meta = dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,
                    cpm_sha256=hw.digest)
        with open("hardware.json","x",newline="\n") as out:
            json.dump(meta,out,indent=2)
        with open("sequenze.jsonl","x",newline="\n") as out:
            for i,key in enumerate(order(),1):
                r = run(*key)
                out.write(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n")
                out.flush()
                print(i,key,(r["cycles"][-1]["end"][0]-r["initial"][0])/1000,flush=True)
    finally:
        hw.checked(hw.nv.nvmlShutdown())
