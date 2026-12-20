"""Esperimento locale WSNE-04."""
import json
import sys
from pathlib import Path
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)
DEVICE = "cpu"
DEV = range(401, 406)
TEST = range(501, 511)
GROUPS = "ARCHUSEQ"
FIXED = {"R": [32,0,0], "C": [0,32,0], "H": [0,0,32], "U": [11,10,11]}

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


def samples(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-1+(-i if seed >= 506 else i)) % 5 for i in range(15)]
    train = torch.stack([examples(torch.rand(512, 2, generator=rng), k) for k in order])
    inside = torch.rand(1024, 2, generator=rng)
    x = torch.rand(4096, 2, generator=rng)*2-.5
    outside = x[((x < 0) | (x > 1)).any(1)][:1024]
    test = torch.stack([examples(x, k) for x in (inside, outside) for k in range(5)])
    ids = torch.randint(512, (15, 32, 128), generator=rng)
    return order, train.to(DEVICE), test.to(DEVICE), ids.to(DEVICE)



def counts(g, genome, d):
    if g in FIXED:
        return FIXED[g]
    z = np.array(genome[:3])+d*np.array(genome[3:])
    p = np.exp(z-z.max())
    q = 32*p/p.sum()
    n = np.floor(q).astype(int)
    n[np.argsort(n-q)[:32-n.sum()]] += 1
    return n.tolist()


def metrics(rows):
    a = np.empty((3,5,3))
    for i, b in enumerate(rows):
        a[i//5,b["task"]] = b["before"], b["early"], b["end"][b["task"]]
    forget = a[1:,:,0]-a[:-1,:,2]
    final = np.array(rows[-1]["end"])
    inside, outside = final[:5].mean(), final[5:].mean()
    return dict(J=inside+.2*outside+max(0.,forget.mean()), ID=inside, OOD=outside,
                oblio=forget.mean(), prima=a[0,:,2].mean(), ritorno=a[1:,:,0].mean(),
                passo8=a[1:,:,1].mean(), passo32=a[1:,:,2].mean())


@torch.no_grad()
def archive(batch, errors, old, gen, visit):
    recent = batch[torch.randperm(len(batch), generator=gen)[:128]]
    hard = batch[errors.topk(128).indices]
    keys = torch.rand(len(batch), generator=gen, dtype=torch.float64)
    ages = torch.full((len(batch),), visit)
    if old is not None:
        batch = torch.cat([old[0][2], batch])
        keys = torch.cat([old[1], keys])
        ages = torch.cat([old[2], ages])
    chosen = keys.topk(128).indices
    return torch.stack([recent, hard, batch[chosen]]), keys[chosen], ages[chosen]


def run(seed, g, genome=None):
    order, train, test, ids = samples(seed)
    net = network(seed)
    memory, ref, rows = {}, {}, []
    gen = torch.Generator().manual_seed(30000+seed)

    def errors(batch):
        return (net(batch[..., :7]).squeeze(-1) - batch[..., 7]).square()

    @torch.no_grad()
    def evaluate():
        return errors(test).mean(-1).tolist()

    initial = evaluate()
    for i, k in enumerate(order):
        opt = torch.optim.Adam(net.parameters(), lr=.01)
        others = sorted(set(memory)-{k})
        if others:
            bank = torch.stack([memory[j][0] for j in others])
            baseline = torch.stack([ref[j] for j in others])
        b = dict(task=k, before=(rows[-1]["end"] if rows else initial)[k], windows=[])
        for h in range(4):
            batches = train[i, ids[i, h*8:h*8+8]]
            d, q = 0., [0,0,0]
            if others and g != "A":
                if g in ("E","Q"):
                    with torch.no_grad():
                        d = float(((errors(bank[:,0]).mean(1)-baseline).max()/.05).clamp(0,1))
                q = counts(g, genome, d)
                rg = torch.Generator().manual_seed(seed*1000+i*4+h)
                task = torch.randint(len(others), (8,32), generator=rg)
                pos = torch.randint(128, (8,32), generator=rg)
                source = torch.tensor([j for j,n in enumerate(q) for _ in range(n)])
                batches[:, -32:] = bank[task,source,pos]
            b["windows"].append([d,*q])
            for batch in batches:
                opt.zero_grad(set_to_none=True)
                loss = errors(batch).mean()
                loss.backward()
                opt.step()
            if h == 0:
                with torch.no_grad():
                    b["early"] = errors(test[k]).mean().item()
        b["end"] = evaluate()
        with torch.no_grad():
            memory[k] = archive(train[i], errors(train[i]), memory.get(k), gen, i//5)
            ref[k] = errors(memory[k][0][0]).mean()
            b["history"] = torch.bincount(memory[k][2], minlength=3).tolist()
        rows.append(b)
    return dict(seed=seed, group=g, initial=initial, blocks=rows, metrics=metrics(rows))


def append(path, record):
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record, allow_nan=False)+"\n")


def search():
    if Path("sviluppo.jsonl").exists() or Path("politiche.json").exists():
        sys.exit("Usare una cartella vuota")
    rng = np.random.default_rng(404)
    start = rng.normal(size=(4,6))
    policies = {}
    for g in "SEQ":
        ranked = []
        for i in range(16):
            if i < 4:
                genome = start[i].copy()
            elif g == "Q":
                genome = rng.normal(size=6)
            else:
                if i%4 == 0:
                    parents = sorted(ranked)[:2]
                genome = np.array(parents[i%2][2])+rng.normal(0,.6,6)
            if g == "S":
                genome[3:] = 0
            scores = [run(s,g,genome)["metrics"] for s in DEV]
            score = np.mean([r["J"] for r in scores])
            ranked.append((score,i,genome.tolist()))
            append("sviluppo.jsonl",dict(group=g, candidate=i, genome=genome.tolist(),
                                         J=score, metrics=scores))
            if i%4 == 3:
                print(g, i+1, min(ranked)[0], flush=True)
        score, i, genome = min(ranked)
        policies[g] = dict(candidate=i, genome=genome, J=score)
    Path("politiche.json").write_text(json.dumps(policies, indent=2, allow_nan=False)+"\n", newline="\n")


def confirm():
    if Path("conferma.jsonl").exists():
        sys.exit("Conferma già presente")
    policies = json.loads(Path("politiche.json").read_text())
    for seed in TEST:
        for g in GROUPS:
            append("conferma.jsonl", run(seed,g,policies.get(g,{}).get("genome")))
        print(seed, flush=True)


if __name__ == "__main__":
    print(torch.__version__, np.__version__, flush=True)
    {"sviluppo":search, "conferma":confirm}[sys.argv[1]]()
