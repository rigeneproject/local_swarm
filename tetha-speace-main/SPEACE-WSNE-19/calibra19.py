"""Recuperi completi FG con memoria E2 e penalità SI."""
import ctypes as ct
import hashlib
import json
import random
import sys
import time
from pathlib import Path
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-10"))
from copy import deepcopy
from sforzo import Effort,recovery,controls
from esperimento18 import Temporal, BASE, examples, stream, evaluation
import esperimento10 as lab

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


# L'allineamento originale termina con numpy(). La variante locale sposta
# solamente i tre coseni su CPU prima della regolazione E2.
@torch.no_grad()
def alignment(net,probe,banks):
    chunks = [probe.flatten(0,1)]+[b.flatten(0,1) for b in banks]
    data = torch.cat(chunks)
    hidden,heads,p = net.parts(data[:,:7])
    delta = 2*((heads*p).sum(1,keepdim=True)-data[:,7:])*p
    grads = torch.cat([(delta[:,:,None]*hidden).flatten(1),delta],1)
    avg = torch.stack([x.mean(0) for x in grads.split([len(a) for a in chunks])])
    return torch.nn.functional.cosine_similarity(avg[1:],avg[:1],dim=1).cpu().numpy()


def visit(bank,k,batch,idx):
    model = bank.model
    row = bank.start(k,batch[:16])
    steps = model.visit_task(k,batch,idx)
    assert next(steps) is None
    row["train8"] = float(lab.errors(model.net,batch).mean())
    row.update(next(steps))
    steps.close()
    bank.finish(k,batch,row)
    return row


def sample(rng,k,inverted=False):
    batch = examples(torch.rand(512,2,generator=rng),k)
    if inverted:
        batch[:,7] = 1-batch[:,7]
    return batch,torch.randint(512,(24,128),generator=rng)


def prepare(i):
    seed = 4301+i
    trial = 51+i%3
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    bank = Temporal(Effort(seed,genome,"FG"),"MIX")
    for c,k,batch,idx,last in stream(seed,"STR"):
        if c>4:
            break
        visit(bank,k,batch,idx)
        if last:
            bank.close_cycle()
    result = []
    for k in range(3):
        work = deepcopy(bank)
        rng = torch.Generator().manual_seed(94000+100*i+k)
        for rep in range(3):
            visit(work,k,*sample(rng,k,True))
        assert k in work.spare and work.mature[k]>=2
        assert set(work.model.maps)-{k}
        result.append((work,[sample(rng,k) for _ in range(6)],evaluation(seed)[0][k]))
    return result


def move(bank):
    model = bank.model
    model.net.cuda()
    model.blocks,model.gain = model.blocks.cuda(),model.gain.cuda()
    model.maps = {k:tuple(t.cuda() for t in pair) for k,pair in model.maps.items()}
    for mem in model.memory.values():
        for key in ("ref","probe"):
            mem[key] = mem[key].cuda()
        mem["banks"] = tuple(t.cuda() for t in mem["banks"])
    bank.spare = {k:tuple(t.cuda() for t in head) for k,head in bank.spare.items()}


MODES = ("FULL","SIMPLE","AUTO")


def block(state,k,mode,i):
    work,batches,test = state
    jobs = []
    rng = torch.Generator().manual_seed(850000+10*i+k)
    for data,idx in batches:
        check = controls(rng,k).cuda()
        for available in (False,True):
            bank = deepcopy(work)
            if not available:
                del bank.saved[k],bank.spare[k]
                bank.active[k] = 0
            move(bank)
            jobs.append((bank,data.cuda(),idx,check))
    test = test.cuda()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    initial = counter()
    start = time.perf_counter()
    rows = [recovery(b,k,d,t,z,mode) for b,d,t,z in jobs]
    torch.cuda.synchronize()
    elapsed = time.perf_counter()-start
    end = counter()
    peak = torch.cuda.max_memory_allocated()
    assert end>initial
    for (b,*_),r in zip(jobs,rows):
        assert len(r["events"])*8==r["steps"]
        r.update(si=sum(b.model.strength) if r["steps"] else 0,error=b.read(k,test)[0])
        assert not r["steps"] or r["si"]>0
    return dict(block=i,task=k,mode=mode,start_mJ=initial,end_mJ=end,
                elapsed=elapsed,peak_bytes=peak,usage=rows)


def consult(rows):
    out = []
    for k in range(3):
        proposals = {}
        for mode in MODES:
            train = [r for r in rows if r["task"]==k and r["mode"]==mode]
            assert len(train)==6 and max(r["block"] for r in train)==5
            errors = [o["error"] for r in train for o in r["usage"]]
            n = len(errors)
            prior = dict(quality=sum(x<=.05 for x in errors)/n,
                         seconds=sum(r["elapsed"] for r in train)/n,
                         joules=sum(r["end_mJ"]-r["start_mJ"] for r in train)/(1000*n))
            role = f"FG-{k}-{mode}"
            now = time.time()
            node = dict(id="RTX-local",model="FG",local=True,veto=False,timestamp=now,
                        wait_s=0,free_mib=torch.cuda.mem_get_info()[0]/2**20,profiles={role:prior})
            job = dict(role=role,private=True,extra_mib=max(r["peak_bytes"] for r in train)/2**20)
            a = cpm.propose(job,[node],{("RTX-local","FG",role)},{},now=now,mode="adaptive")
            assert a["status"]=="PROPOSAL"
            proposals[mode] = dict(mse=sum(errors)/n,node=node,job=job,advice=a)
        def score(m):
            return proposals[m]["advice"]["ranking"][0]
        safe = [m for m in MODES if score(m)["quality"]>=score("FULL")["quality"]-.01
                and proposals[m]["mse"]<=proposals["FULL"]["mse"]+.005]
        out.append(dict(proposals=proposals,direct=max(MODES,key=lambda m:score(m)["score"]),
                        bounded=min(safe,key=lambda m:score(m)["estimated_j"])))
    return out


if __name__=="__main__":
    assert torch.cuda.device_count()==1
    checked(nv.nvmlInit_v2())
    device = ct.c_void_p()
    checked(nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(device)))
    try:
        lab.alignment = alignment
        rows = []
        with open("blocchi.jsonl","x",encoding="utf-8",newline="\n") as log:
            for i in range(-1,10):
                states = prepare(i)
                if i<0:
                    for m in MODES:
                        block(states[1],1,m,i)
                    print("Riscaldamento completo.",flush=True)
                    continue
                order = [(k,m) for k in range(3) for m in MODES]
                random.Random(i+301).shuffle(order)
                for k,m in order:
                    row = block(states[k],k,m,i)
                    rows.append(row)
                    log.write(json.dumps(row,allow_nan=False)+"\n")
                    log.flush()
                if i==5:
                    info = dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,
                                cuda=torch.version.cuda,cpm_sha256=digest,profiles=consult(rows))
                    with open("profili.json","x",encoding="utf-8",newline="\n") as out:
                        json.dump(info,out,indent=2,allow_nan=False)
                        out.write("\n")
                print(i+1,"di 10",flush=True)
    finally:
        checked(nv.nvmlShutdown())
