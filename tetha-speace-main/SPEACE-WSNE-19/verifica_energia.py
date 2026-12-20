"""Verifica dei controlli, del contatore NVML e delle decisioni CPM01."""
import json
from pathlib import Path
import numpy as np


def audit(row,mode):
    checks = row["checks"]
    steps = 24
    if row["eligible"] and mode=="AUTO":
        for i,(m,e) in enumerate(checks):
            assert m>=0 and e>=0 and np.isfinite(m+e)
            if m+2*e<=.01:
                steps = i*8
                break
        assert len(checks)==min(3,steps//8+1)
    else:
        assert not checks
        if row["eligible"] and mode=="SIMPLE" and min(row["scores"])<=.05:
            steps = 0
    assert row["steps"]==steps
    if not steps:
        assert not row["save"] and row["train8"]==row["train_after"]


def profile(rows):
    visits = [a for r in rows for a in r["usage"]]
    n = len(visits)
    errors = [a["error"] for a in visits]
    assert np.isfinite(errors).all()
    return dict(n=n,joules=sum(r["end_mJ"]-r["start_mJ"] for r in rows)/(1000*n),
                seconds=sum(r["elapsed"] for r in rows)/n,quality=sum(x<=.05 for x in errors)/n,
                mse=sum(errors)/n,steps=sum(a["steps"] for a in visits)/n,
                counts=[sum(a["steps"]==i for a in visits) for i in range(0,25,8)],
                samples=64*sum(len(a["checks"]) for a in visits)/n,
                failures=sum(x>.05 for x in errors),eligible=sum(a["eligible"] for a in visits))


def verify():
    modes = ["FULL","SIMPLE","AUTO"]
    info = json.loads(Path("profili.json").read_text())
    refs = info["profiles"]
    blocks,pairs = {},{}
    last = 0
    for line in Path("blocchi.jsonl").read_text().splitlines():
        r = json.loads(line)
        i,k,m = key = r["block"],r["task"],r["mode"]
        assert key not in blocks and len(r["usage"])==12
        assert last<=r["start_mJ"]<r["end_mJ"] and r["elapsed"]>0
        last = r["end_mJ"]
        blocks[key] = r
        for j,a in enumerate(r["usage"]):
            assert len(a["scores"])==1+j%2
            assert pairs.setdefault((i,k,j),a["scores"])==a["scores"]
            assert a["eligible"]==(a["signal"]>.08 or a["changed"] and not a["created"])
            audit(a,m)
            assert len(a["events"])*8==a["steps"] and bool(a["steps"])==(a["si"]>0)
    assert len(blocks)==90
    for k,ref in enumerate(refs):
        scores = {}
        profiles = {}
        for m in modes:
            p = profiles[m] = profile([blocks[i,k,m] for i in range(6)])
            item = ref["proposals"][m]
            advice = item["advice"]
            ranking = advice["ranking"][0]
            assert advice["status"]=="PROPOSAL" and advice["mode"]=="adaptive"
            assert p["mse"]==item["mse"] and p["quality"]==ranking["quality"]
            assert p["seconds"]==ranking["expected_s"] and p["joules"]==ranking["estimated_j"]
            scores[m] = p["quality"]/(1+p["seconds"]/30+p["joules"]/3000)
            assert abs(scores[m]-ranking["score"])<1e-10
        valid = [m for m,p in profiles.items() if p["quality"]>=profiles["FULL"]["quality"]-.01
                 and p["mse"]<=profiles["FULL"]["mse"]+.005]
        assert ref["direct"]==max(modes,key=scores.get)
        assert ref["bounded"]==min(valid,key=lambda m:profiles[m]["joules"])
    results = {}
    for split,states in [("cal",range(6)),("val",range(6,10))]:
        part = results[split] = {}
        draws = np.random.default_rng(2026).integers(0,len(states),(10000,len(states)))
        for m in modes+["bounded","direct"]:
            rows = [blocks[i,k,m if m in modes else refs[k][m]] for i in states for k in range(3)]
            p = part[m] = profile(rows)
            p["tasks"] = [profile(rows[k::3]) for k in range(3)]
            p["states"] = [profile([r for r in rows if r["block"]==i]) for i in states]
            base = np.array([a["joules"] for a in part["FULL"]["states"]])
            new = np.array([a["joules"] for a in p["states"]])
            p["saving"] = 1-new.mean()/base.mean()
            p["paired"] = (1-new/base).tolist()
            p["interval"] = np.quantile(1-new[draws].mean(1)/base[draws].mean(1),[.025,.975]).tolist()
            print(split,m,{k:v for k,v in p.items() if k not in ("tasks","states")})
    a,b = results["val"]["AUTO"],results["val"]["FULL"]
    results["criterio"] = bool(a["saving"]>=.20 and a["quality"]>=b["quality"]-.01
                              and a["mse"]<=b["mse"]+.005)
    Path("energia.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n",newline="\n")


if __name__=="__main__":
    verify()
