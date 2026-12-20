"""Esperimento GPU con prove fattoriali locali e scelta transazionale."""
from copy import deepcopy
import ctypes as ct
import json
from pathlib import Path
import random
import sys
import numpy as np
import torch

previous = Path(__file__).resolve().parents[1]/"SPEACE-WSNE-22"
sys.path.insert(0,str(previous))
from esperimento22 import (Controller,Arbitration,BASE,schedule,controls,evaluation,
                           hw,propose,stamp,assessment,profiles,allocate,quota,stream,
                           Preventive,Hazard,prevention,flat,examples)

GROUPS = ["REG24","SEL","STEP","LOCK","REV","AUTO"]
PREVENT = GROUPS[2:]
ARMS = ("SEL","STEP","LOCK","BOTH")


def same(x,y):
    """Controllo dello stato persistente dopo una prova su copie."""
    if type(x)!=type(y):
        return False
    if isinstance(x,torch.Tensor):
        return torch.equal(x,y)
    if isinstance(x,np.ndarray):
        return np.array_equal(x,y)
    if isinstance(x,dict):
        return x.keys()==y.keys() and all(same(v,y[k]) for k,v in x.items())
    if isinstance(x,(list,tuple)):
        return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
    if isinstance(x,torch.nn.Module):
        return same(x.state_dict(),y.state_dict())
    if hasattr(x,"__dict__"):
        return same(vars(x),vars(y))
    return x==y


def stress(source,samples,probe):
    model = deepcopy(source)
    net = model.net
    params = list(net.parameters())
    sizes = [p.numel() for p in params]
    terms = model.terms()
    optimizer = torch.optim.Adam(params,lr=.01)

    @torch.no_grad()
    def read():
        return [float(hw.lab.errors(net,x).mean()) for x in probe]

    before = read()
    for _ in range(4):
        optimizer.zero_grad(set_to_none=True)
        loss = (net(samples[:,:7]).flatten()-samples[:,7]).square().mean()
        loss.backward()
        if terms is not None:
            penalty = terms[0]*flat(params)-terms[1]
            for p,z in zip(params,penalty.split(sizes)):
                p.grad.add_(z.view_as(p))
        optimizer.step()
    after = read()
    def mean(v):
        return .5*(v[0]+sum(v[1:])/(len(v)-1))
    return dict(pre=before,post=after,loss=.5*(mean(before)+mean(after)))


def decide(g,scores,steps,ratio,effective):
    ref = scores["SEL"]
    options = ["BOTH"] if g=="REV" else ARMS[1:]
    best,utility = "SEL",0.
    for arm in options:
        other = scores[arm]
        if max(x-y for x,y in zip(other["post"],ref["post"]))>.001:
            continue
        required = .0001
        if g=="AUTO":
            extra = (24-steps)/24 if arm in ("STEP","BOTH") else 0
            lock = float(arm in ("LOCK","BOTH"))
            required += (.0002*extra+.00004*lock)*(1+max(0,ratio-effective))
        value = ref["loss"]-other["loss"]-required
        if value>=0 and (best=="SEL" or value>utility):
            best,utility = arm,value
    return best


def intervene(g,model,k,batch,idx,check,eligible,row,budget,ratio,seed):
    candidate = row["candidate"]
    trial = candidate and (g=="REV" or (g=="AUTO" and
            budget["effective"]>=ratio-.05 and row["priority"]>=row["cutoff"]+.025))
    action = g if candidate and g in ("STEP","LOCK") else "SEL"
    alt = deepcopy(model) if trial else None
    ordinary = eligible and action!="STEP"
    record = model.train_budget(k,batch,idx,"AUTO" if ordinary else "FULL",
                                 check.cuda() if ordinary else None,min(row["scores"]))
    if trial:
        snapshot = deepcopy(model)
        if record["steps"]<24:
            full = alt.train_budget(k,batch,idx,"FULL",None,min(row["scores"]))
        else:
            alt,full = deepcopy(model),record
        variants = dict(SEL=model,STEP=alt,LOCK=deepcopy(model),BOTH=deepcopy(alt))
        for mode in ("LOCK","BOTH"):
            variants[mode].protect(k,batch)
        others = sorted(set(model.memory)-{k})
        samples = torch.cat([model.memory[j]["banks"][0] for j in others])
        generator = torch.Generator().manual_seed(seed)
        fresh = examples(torch.rand(64,2,generator=generator),k).cuda()
        probe = [fresh]+[model.memory[j]["probe"] for j in others]
        scores = {m:stress(variants[m],samples,probe) for m in ARMS}
        assert same(snapshot,model)
        action = decide(g,scores,record["steps"],ratio,budget["effective"])
        row["experiment"] = dict(scores=scores,ordinary=record["steps"],others=others,
                                 verified=True,checks=record["checks"])
        model = variants[action]
        if action in ("STEP","BOTH"):
            record = full
    elif action=="LOCK":
        model.protect(k,batch)
    row.update(record)
    row.update(action=action,preventive=action in ("BOTH","LOCK"),
               eligible=eligible and action not in ("STEP","BOTH"))
    return model


def run(seed,flow,g,short=False):
    torch.cuda.reset_peak_memory_stats()
    initial = stamp()
    trial = 51+(seed-2601)%3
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
            budget = allocate("SEL" if g in PREVENT else g,quota(seed-200,c),len(tasks),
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
        probability = pred[k] if k<3 else 0.
        gap = known and c-previous_visit[k]>1
        risk = known and (gap or (min(row["scores"])>.02 and probability<.5))
        candidate = prevention("PLAN" if g in PREVENT else g,k,model,row,hazard,pred,budget,low/full)
        extend = g!="REG24" and known and not recover and row["mature"]>=2 and pauses[k]<budget["limit"]
        eligible = g!="REG24" and (recover or extend) and not risk
        row.update(risk=risk,candidate=candidate,gap=gap)
        previous_visit[k] = c
        check = controls(rng,k,k in inverted)
        model = intervene(g,model,k,batch,idx,check,eligible,row,budget,low/full,
                          2000000+seed*1000+c*10+k)
        bank.model = model
        row["reserved"] = g!="REG24" and (risk or row["action"] in ("STEP","BOTH"))
        pauses[k] = pauses[k]+1 if extend and row["steps"]<24 else 0
        bank.finish(k,batch,row)
        row.update(k=k,c=c,before=before,after=bank.read(k,test[0][k]),
                   recover=recover,extend=extend)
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
    rng = random.Random(202623)
    keys = [(s,f) for s in range(2601,2606) for f in ("STR","IID")]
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
        run(2600,"STR","REV",True)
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
