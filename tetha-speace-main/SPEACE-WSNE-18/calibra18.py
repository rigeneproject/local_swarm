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
from esperimento18 import Temporal, Adaptive, BASE, examples, stream, evaluation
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
    seed = 4201+i
    trial = 51+i%3
    genome = json.loads((BASE/"politiche.json").read_text())[str(trial)]["genome"]
    bank = Temporal(Adaptive(seed,genome,"FG"),"MIX")
    for c,k,batch,idx,last in stream(seed,"STR"):
        if c>4:
            break
        visit(bank,k,batch,idx)
        if last:
            bank.close_cycle()
    result = []
    for k in range(3):
        work = deepcopy(bank)
        rng = torch.Generator().manual_seed(92000+100*i+k)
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


def block(state,k,available,i):
    work,batches,test = state
    jobs = []
    for data,idx in batches:
        bank = deepcopy(work)
        if not available:
            del bank.saved[k],bank.spare[k]
            bank.active[k] = 0
        move(bank)
        jobs.append((bank,data.cuda(),idx))
    test = test.cuda()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    initial = counter()
    start = time.perf_counter()
    rows = [visit(bank,k,data,idx) for bank,data,idx in jobs]
    torch.cuda.synchronize()
    elapsed = time.perf_counter()-start
    end = counter()
    peak = torch.cuda.max_memory_allocated()
    assert end>initial and all(len(r["events"])==3 and r["protected"] for r in rows)
    return dict(block=i,task=k,available=available,start_mJ=initial,end_mJ=end,
                elapsed=elapsed,peak_bytes=peak,
                usage=[dict(si=sum(b.model.strength),fires=sum(e[1] for e in r["events"]),
                            memory=[e[-3:] for e in r["events"]],
                            reuse=r["changed"] and not r["created"],created=r["created"],
                            error=b.read(k,test)[0]) for (b,_,_),r in zip(jobs,rows)])


def profile(rows):
    n = len(rows)*6
    return dict(quality=sum(o["error"]<=.05 for r in rows for o in r["usage"])/n,
                seconds=sum(r["elapsed"] for r in rows)/n,
                joules=sum(r["end_mJ"]-r["start_mJ"] for r in rows)/(1000*n))


def consult(rows):
    out = []
    for k in range(3):
        for available in (False,True):
            subset = [r for r in rows if r["task"]==k and r["available"]==available]
            train = [r for r in subset if r["block"]<4]
            holdout = [r for r in subset if r["block"]>=4]
            prior = profile(train)
            role = f"E2-SI-{k}-{int(available)}"
            now = time.time()
            node = dict(id="RTX-local",model="FG",local=True,veto=False,timestamp=now,
                        wait_s=0,free_mib=torch.cuda.mem_get_info()[0]/2**20,profiles={role:prior})
            job = dict(role=role,private=True,extra_mib=max(r["peak_bytes"] for r in train)/2**20)
            a = cpm.propose(job,[node],{("RTX-local","FG",role)},{},now=now,mode="adaptive")
            assert a["status"]=="PROPOSAL"
            out.append(dict(task=k,available=available,profile=prior,validation=profile(holdout),
                            node=node,job=job,advice=a))
    return out


if __name__=="__main__":
    assert torch.cuda.device_count()==1
    checked(nv.nvmlInit_v2())
    device = ct.c_void_p()
    checked(nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(device)))
    try:
        lab.alignment = alignment
        rows = []
        for i in range(-1,6):
            states = prepare(i)
            if i<0:
                block(states[1],1,True,i)
                block(states[1],1,False,i)
                print("Riscaldamento completo.",flush=True)
                continue
            order = [(k,a) for k in range(3) for a in (False,True)]
            random.Random(i+301).shuffle(order)
            for k,a in order:
                row = block(states[k],k,a,i)
                rows.append(row)
                assert all(o["si"]>0 for o in row["usage"])
            print(i+1,"di 6",flush=True)
        info = dict(gpu=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,
                    cpm_sha256=digest,profiles=consult(rows),blocks=rows)
        with open("energia.json","x",encoding="utf-8",newline="\n") as out:
            json.dump(info,out,indent=2,allow_nan=False)
            out.write("\n")
    finally:
        checked(nv.nvmlShutdown())
