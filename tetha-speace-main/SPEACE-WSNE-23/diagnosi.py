"""Ricostruzione delle scelte locali dal registro, senza importare il controllore."""
import csv
import numpy as np

ARMS = ("SEL","STEP","LOCK","BOTH")


def reconstruct(method,row,effective,ratio):
    trial = row["experiment"]
    assert trial["verified"] and trial["others"]==row["active"]
    losses = {}
    scores = trial["scores"]
    for arm in ARMS:
        b = scores[arm]
        mse = np.array([b["pre"],b["post"]])
        assert mse.shape==(2,1+len(trial["others"])) and np.isfinite(mse).all() and (mse>=0).all()
        loss = .5*(mse[:,0].mean()+mse[:,1:].mean())
        assert abs(b["loss"]-loss)<1e-10
        losses[arm] = loss
    assert scores["SEL"]["pre"]==scores["LOCK"]["pre"]
    assert scores["STEP"]["pre"]==scores["BOTH"]["pre"]
    if trial["ordinary"]==24:
        assert scores["SEL"]==scores["STEP"] and scores["LOCK"]==scores["BOTH"]
    allowed = {}
    for arm in (ARMS[1:] if method=="AUTO" else ("BOTH",)):
        harm = np.array(scores[arm]["post"])-scores["SEL"]["post"]
        if max(harm)>.001:
            continue
        price = 0.
        if method=="AUTO":
            if arm!="LOCK":
                price += .0002*((24-trial["ordinary"])/24)
            if arm!="STEP":
                price += .00004
        gain = losses["SEL"]-losses[arm]-(.0001+price*(1+max(0,ratio-effective)))
        if gain>=0:
            allowed[arm] = gain
    pick = max(allowed,key=allowed.get,default="SEL")
    assert pick==row["action"]
    assert row["steps"]==(24 if pick in ("STEP","BOTH") else trial["ordinary"])
    y,s,l,b = [losses[m] for m in ARMS]
    return dict(ordinary=trial["ordinary"],action=pick,**losses,
                steps=((s-y)+(b-l))/2,anchor=((l-y)+(b-s))/2,
                interaction=b-s-l+y,chosen=losses[pick]-y,
                worst=max(np.array(scores[pick]["post"])-scores["SEL"]["post"]))


def summarize(rows,draws):
    with open("diagnosi.csv","w",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    report = {}
    for group in ("REV","AUTO"):
        for changed in (False,True):
            subset = [r for r in rows if r["group"]==group and (not changed or r["ordinary"]<24)]
            part = report[group+("_diversi" if changed else "")] = dict(n=len(subset))
            part["actions"] = {m:sum(r["action"]==m for r in subset) for m in ARMS}
            for k in ("steps","anchor","interaction","chosen"):
                means = []
                for seed in range(2601,2606):
                    pooled = []
                    for flow in ("STR","IID"):
                        vals = [r[k] for r in subset if r["seed"]==seed and r["flow"]==flow]
                        if vals:
                            pooled.append(np.mean(vals))
                    if pooled:
                        means.append(np.mean(pooled))
                if means:
                    part[k] = dict(mean=float(np.mean(means)),seeds=len(means))
                    if len(means)==5:
                        part[k]["interval"] = np.quantile(np.array(means)[draws].mean(1),[.025,.975]).tolist()
    return report
