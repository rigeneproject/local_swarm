"""WSNE-05: confronto con separazione fra sviluppo e conferma."""
import json
import sys
from pathlib import Path
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)
SEARCH = (51,52,53)
DEV = range(601,604)
TEST = range(701,711)
REGIMES = ("shift","uniform")
SIZES = (6,5,5)
def network(seed):
    torch.manual_seed(seed)
    net = nn.Sequential()
    net.add_module("clock_mlp", nn.Sequential(nn.Linear(7, 64), nn.Tanh(),
                                              nn.Linear(64, 64), nn.Tanh()))
    net.add_module("critic", nn.Linear(64, 1))
    for layer in net.modules():
        if isinstance(layer, nn.Linear):
            nn.init.xavier_uniform_(layer.weight)
            nn.init.zeros_(layer.bias)
    return net



def examples(x, k):
    u, v = x.T
    y = [(u+v)/2, u*v, ((u*u+v*v)/2).sqrt(), (u-v).abs(), torch.sin(torch.pi*u*v)][k]
    return torch.cat([x, torch.eye(5)[k].expand(len(x), 5), y[:, None]], 1)



def domain(c, env):
    if env == "uniform" or c <= 3 or c >= 8:
        return 0
    return 1 if c <= 5 else 2


def transform(x, region):
    return x if region == 0 else (x+region-1)/2


def stream(seed, env):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed>=706 else i))%5 for i in range(5)]
    for c in range(1,11):
        for k in order:
            if k == 4 and 5 <= c <= 7:
                continue
            x = transform(torch.rand(512,2,generator=rng),domain(c,env))
            yield c,k,examples(x,k),torch.randint(512,(24,128),generator=rng)


def evaluation(seed):
    rng = torch.Generator().manual_seed(seed+8000)
    sets = [transform(torch.rand(1024,2,generator=rng),j) for j in range(3)]
    x = torch.rand(4096,2,generator=rng)*2-.5
    sets.append(x[((x<0)|(x>1)).any(1)][:1024])
    return [torch.stack([examples(x,k) for k in range(5)]) for x in sets]


@torch.no_grad()
def errors(net, data):
    return (net(data[..., :7]).squeeze(-1)-data[...,7]).square()


@torch.no_grad()
def store(net, batch, old, rng):
    ids = torch.randperm(512,generator=rng)
    probe, recent, pool = batch[ids[:4]],batch[ids[4:10]],batch[ids[10:]]
    hard = pool[errors(net,pool).topk(5).indices]
    candidates = batch[ids[4:]]
    keys = torch.rand(508,generator=rng,dtype=torch.float64)
    if old is not None:
        candidates = torch.cat((old["banks"][2],candidates))
        keys = torch.cat((old["keys"],keys))
    chosen = keys.topk(5).indices
    return dict(probe=probe, ref=errors(net,probe).mean(), keys=keys[chosen],
                banks=(recent,hard,candidates[chosen]))


@torch.no_grad()
def alignment(net, probe, banks):
    # Gradiente analitico dei pesi di uscita e del bias.
    chunks = [probe.flatten(0,1)] + [b.flatten(0,1) for b in banks]
    batch = torch.cat(chunks)
    hidden = net.clock_mlp(batch[:,:7])
    delta = net.critic(hidden)-batch[:,7:]
    grads = 2*delta*torch.cat((hidden,torch.ones_like(delta)),1)
    avg = torch.stack([x.mean(0) for x in grads.split([len(a) for a in chunks])])
    return nn.functional.cosine_similarity(avg[1:], avg[:1], dim=1).numpy()


def regulate(genome, offset, d, cos):
    def probs():
        z = genome[:3]+d*genome[3:]+offset
        p = np.exp(z-z.max())
        return p/p.sum()
    if cos is not None:
        p = probs()
        offset = np.clip(.98*offset+.5*p*(cos-p@cos),-2,2)
    raw = 32*probs()
    q = np.floor(raw).astype(int)
    q[np.argsort(q-raw)[:32-q.sum()]] += 1
    return q.tolist(),offset


def run(seed, env, group, genome=None, search=None):
    net = network(seed)
    test = evaluation(seed)
    memory, records, cycles = {}, [], []
    offset = np.zeros(3)
    if genome is not None:
        genome = np.array(genome)
    for i,(c,k,batch,idx) in enumerate(stream(seed,env)):
        opt = torch.optim.Adam(net.parameters(),lr=.01)
        others = sorted(set(memory)-{k})
        row = dict(cycle=c,task=k,before=errors(net,test[0][k]).mean().item(),windows=[])
        if others:
            banks = [torch.stack([memory[j]["banks"][a] for j in others]) for a in range(3)]
            probe = torch.stack([memory[j]["probe"] for j in others])
            ref = torch.stack([memory[j]["ref"] for j in others])
        for h in range(3):
            current = batch[idx[h*8:h*8+8]]
            if others:
                cos, d = None, 0.
                if group == "U":
                    q = [11,10,11]
                else:
                    d = float(((errors(net,probe).mean(1)-ref).max()/.05).clamp(0,1))
                    if group == "L":
                        cos = alignment(net,probe,banks)
                    q,offset = regulate(genome,offset,d,cos)
                rg = torch.Generator().manual_seed(seed*1000+i*3+h)
                t = torch.randint(len(others),(8,32),generator=rg)
                u = torch.rand(8,32,generator=rg)
                pos = 0
                for a,n in enumerate(q):
                    sl = slice(pos,pos+n)
                    current[:,96+pos:96+pos+n] = banks[a][t[:,sl],(u[:,sl]*SIZES[a]).long()]
                    pos += n
                row["windows"].append(dict(q=q,d=d,offset=offset.tolist(),
                                         cos=cos.tolist() if cos is not None else None))
            for data in current:
                opt.zero_grad(set_to_none=True)
                loss = (net(data[:,:7]).squeeze(1)-data[:,7]).square().mean()
                loss.backward()
                opt.step()
            if h == 0:
                row["early"] = errors(net,test[0][k]).mean().item()
        row["after"] = errors(net,test[0][k]).mean().item()
        if group != "A":
            rg = torch.Generator().manual_seed(90000+seed*100+i)
            memory[k] = store(net,batch,memory.get(k),rg)
        row["stored"] = sum(len(m["probe"])+sum(map(len,m["banks"])) for m in memory.values())
        assert row["stored"] <= 100
        records.append(row)
        if i+1 == sum(4 if 5<=a<=7 else 5 for a in range(1,c+1)):
            inside = errors(net,test[0]).mean(1).tolist()
            local = errors(net,test[domain(c,env)]).mean(1).tolist()
            cycles.append(dict(ID=inside,local=local))
    outside = errors(net,test[3]).mean(1).tolist()
    score = np.mean([r["ID"] for r in cycles[3:]])
    return dict(seed=seed,env=env,group=group,search=search,blocks=records,cycles=cycles,
                OOD=outside,score=score)


def write(name,obj):
    with open(name+".jsonl","a",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(obj,allow_nan=False)+"\n")


def develop():
    if Path("sviluppo.jsonl").exists() or Path("politiche.json").exists():
        sys.exit("Usare una cartella vuota")
    winners = {}
    for trial in SEARCH:
        rng = np.random.default_rng(trial)
        ranked = []
        for i in range(8):
            if i == 4:
                parents = sorted(ranked)[:2]
            genome = rng.normal(size=6) if i<4 else np.array(parents[i%2][2])+rng.normal(0,.6,6)
            scores = [run(s,"shift","F",genome)["score"] for s in DEV]
            score = np.mean(scores)
            ranked.append((score,i,genome.tolist()))
            write("sviluppo",dict(trial=trial,i=i,scores=scores,score=score,genome=genome.tolist()))
            print(trial,i,score,flush=True)
        score,i,genome = min(ranked)
        winners[str(trial)] = dict(i=i,genome=genome,score=score)
    Path("politiche.json").write_text(json.dumps(winners,indent=2)+"\n",newline="\n")


def confirm():
    if Path("conferma.jsonl").exists():
        sys.exit("Conferma già eseguita")
    winners = json.loads(Path("politiche.json").read_text())
    for seed in TEST:
        for env in REGIMES:
            for g in ("A","U"):
                write("conferma",run(seed,env,g))
            for trial in SEARCH:
                for g in ("F","L"):
                    write("conferma",run(seed,env,g,winners[str(trial)]["genome"],trial))
            print(seed,env,flush=True)


if __name__ == "__main__":
    {"sviluppo":develop,"conferma":confirm}[sys.argv[1]]()
