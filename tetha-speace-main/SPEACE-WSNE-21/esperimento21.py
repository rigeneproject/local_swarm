"""WSNE-21. Quote correnti, saldo NVML e priorità di consolidamento."""
import ctypes as ct
import json
from pathlib import Path
import random
import sys
import torch

previous = Path(__file__).resolve().parents[1]/"SPEACE-WSNE-20"
sys.path.insert(0,str(previous))
from esperimento20 import (Controller,Arbitration,Effort,BASE,schedule,stream,controls,
                           evaluation,hw,propose,stamp,assessment,priors)

GROUPS = ["REG24","META","OPEN","HOME","SEL"]
profiles = json.loads((previous/"risultati.json").read_text())["ALL"]


def quota(seed,c):
    if c<=4:
        return 1.
    if c<=7:
        return .8
    return (.4,.65,.5)[((c-8)//5+seed-2401)%3]


def allocate(group,share,n,full,ratio,balance):
    cost = n*full/179
    correction = max(-.2,min(.2,balance/(4*cost))) if group in ("HOME","SEL") else 0.
    effective = share+correction
    limit = 6 if effective<ratio-.07 else 1 if effective>ratio+.07 else 2
    return dict(share=share,grant=cost*share,balance=balance,effective=effective,limit=limit)


def run(seed,flow,g,short=False):
    torch.cuda.reset_peak_memory_stats()
    initial = stamp()
    trial = 51+(seed-2401)%3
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
    profiles_cpm = {m:propose("quota-"+m,profiles[m]["mean"]) for m in ("REG24","META")}
    full,low = [profiles_cpm[m]["ranking"][0]["estimated_j"] for m in ("REG24","META")]
    total = 0.
    previous_visit = [0]*5
    pauses = [0]*5
    for c,k,batch,idx,last in stream(seed,flow):
        if not rows or rows[-1]["c"]!=c:
            spent = (cycles[-1]["end"][0]-initial[0])/1000 if cycles else 0.
            budget = allocate(g,quota(seed,c),3 if 5<=c<=7 else 5,full,low/full,total-spent)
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
        protected_visit = g=="SEL" and risk
        if g in ("OPEN","HOME","SEL"):
            extend = known and not recover and row["mature"]>=2 and pauses[k]<budget["limit"]
            eligible = (recover or extend) and not protected_visit
        row.update(risk=risk,reserved=protected_visit,gap=gap)
        previous_visit[k] = c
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
    rng = random.Random(202621)
    keys = [(s,f) for s in range(2401,2406) for f in ("STR","IID")]
    rng.shuffle(keys)
    return [(s,f,g) for s,f in keys for g in rng.sample(GROUPS,5)]


if __name__=="__main__":
    assert torch.cuda.device_count()==1
    hw.checked(hw.nv.nvmlInit_v2())
    hw.device = ct.c_void_p()
    hw.checked(hw.nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(hw.device)))
    try:
        hw.lab.alignment = hw.alignment
        run(2400,"STR","SEL",True)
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
