"""Calibrazione locale CUDA di microprove di riapprendimento FG."""
import ctypes as ct
import hashlib
import json
import random
import sys
import time
from pathlib import Path
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-10"))
from esperimento10 import Modular,examples

root = Path(sys.argv[1]).resolve()
digest = hashlib.sha256((root/"cpm.py").read_bytes()).hexdigest()
assert digest=="f4b531cb4856ea28e54816b6a334fe87389547f8e509fd019c0417a5ac856238"
sys.dont_write_bytecode = True
sys.path.insert(0,str(root))
import cpm

nv = ct.CDLL("nvml.dll")
def checked(code):
    if code:
        raise RuntimeError(f"NVML {code}")

def counter():
    v = ct.c_ulonglong()
    checked(nv.nvmlDeviceGetTotalEnergyConsumption(device,ct.byref(v)))
    return v.value

def train(net,opt,data):
    for batch in data:
        opt.zero_grad(set_to_none=True)
        loss = (net(batch[:,:7]).flatten()-batch[:,7]).square().mean()
        loss.backward()
        opt.step()

def case(seed,k,steps):
    rng = torch.Generator().manual_seed(seed)
    data = examples(torch.rand((48+24)*128+1024,2,generator=rng),k)
    pre,post,test = data.split([48*128,24*128,1024])
    if seed%2:
        pre[:,7] = 1-pre[:,7]
    else:
        post[:,7] = 1-post[:,7]
        test[:,7] = 1-test[:,7]
    net = Modular(seed,"F").cuda()
    train(net,torch.optim.Adam(net.parameters(),lr=.01),pre.cuda().view(48,128,8))
    return net,torch.optim.Adam(net.parameters(),lr=.01),post[:steps*128].cuda().view(steps,128,8),test.cuda()

@torch.no_grad()
def error(net,test):
    return float((net(test[:,:7]).flatten()-test[:,7]).square().mean())

def block(k,steps,i):
    jobs = [case(70000+1000*k+20*i+j,k,steps) for j in range(12)]
    initial = [error(n,t) for n,_,_,t in jobs]
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    e0 = counter()
    start = time.perf_counter()
    for net,opt,data,_ in jobs:
        train(net,opt,data)
    torch.cuda.synchronize()
    elapsed = time.perf_counter()-start
    e1 = counter()
    assert e1>e0
    peak = torch.cuda.max_memory_allocated()
    return dict(task=k,steps=steps,block=i,initial=initial,final=[error(n,t) for n,_,_,t in jobs],
                peak_bytes=peak,elapsed=elapsed,start_mJ=e0,end_mJ=e1)

def aggregate(rows):
    n = 12*len(rows)
    return dict(quality=sum(x<=.05 for r in rows for x in r["final"])/n,
                seconds=sum(r["elapsed"] for r in rows)/n,
                joules=sum(r["end_mJ"]-r["start_mJ"] for r in rows)/(1000*n))

def consult(rows):
    advice = {}
    for k in range(5):
        options = []
        for steps in (8,24):
            subset = [r for r in rows if r["task"]==k and r["steps"]==steps]
            trainset = [r for r in subset if r["block"]<5]
            profile = aggregate(trainset)
            valid = aggregate([r for r in subset if r["block"]>=5])
            role = f"FG-{k}-{steps}"
            now = time.time()
            node = dict(id="RTX-local",model="FG",local=True,veto=False,timestamp=now,
                        wait_s=0,free_mib=torch.cuda.mem_get_info()[0]/2**20,profiles={role:profile})
            job = dict(role=role,private=True,extra_mib=max(r["peak_bytes"] for r in trainset)/2**20)
            a = cpm.propose(job,[node],{("RTX-local","FG",role)},{},now=now,mode="adaptive")
            assert a["status"]=="PROPOSAL"
            options.append(dict(steps=steps,profile=profile,validation=valid,job=job,node=node,advice=a))
        best = max(options,key=lambda o:o["advice"]["ranking"][0]["score"])
        advice[k] = dict(options=options,steps=best["steps"],profile=best["profile"])
    for item in advice.values():
        p = item["profile"]
        item["R"] = (1-p["quality"]+sum(p[m]/max(a["profile"][m] for a in advice.values())
                                      for m in ("seconds","joules")))/3
    return advice

if __name__=="__main__":
    assert torch.cuda.device_count()==1
    checked(nv.nvmlInit_v2())
    device = ct.c_void_p()
    checked(nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(device)))
    try:
        n,o,d,_ = case(69999,1,24)
        train(n,o,d)
        del n,o,d
        rows = []
        with open("blocchi.jsonl","x",encoding="utf-8",newline="\n") as f:
            for i in range(7):
                pairs = [(k,h) for k in range(5) for h in (8,24)]
                random.Random(2026+i).shuffle(pairs)
                for k,h in pairs:
                    row = block(k,h,i)
                    rows.append(row)
                    f.write(json.dumps(row,allow_nan=False)+"\n")
                    f.flush()
                print(i+1,"di 7",flush=True)
                if i==4:
                    # Controllo dei soli blocchi di calibrazione.
                    for r in rows:
                        assert r["end_mJ"]>r["start_mJ"]
        info = dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,
                    cpm_sha256=digest,profiles=consult(rows))
        Path("profili.json").write_text(json.dumps(info,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    finally:
        checked(nv.nvmlShutdown())
