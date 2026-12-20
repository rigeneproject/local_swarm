"""Esperimento sequenziale WSNE-03. Eseguire in una cartella senza risultati."""
import os
import sys
import json
import time
from pathlib import Path
os.environ["HF_HUB_OFFLINE"] = "1"
from theta import WeightSpacePipeline
from theta.windowing import Window, to_state_dict
import torch
from torch import nn

DEVICE = "cuda:0"
REV = "1ca50ef01360affdefa2f704371f9d51ba7291d8"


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
    return net.requires_grad_(False)


def latent(pipe, state, w0):
    win, = pipe.prepare_state(state, lape={k: torch.zeros(512) for k in state})
    n = int(win.mask.any(dim=-1).sum())
    win = Window(win.tokens[:n], win.mask[:n], win.pos[:n],
                 {k: v[:n] for k, v in win.signals.items()})
    pos = win.pos[None].to(DEVICE)
    signals = {k: v[None].to(DEVICE) for k, v in win.signals.items()}
    with torch.no_grad():
        z0 = pipe.model.encode([win.tokens], [win.pos], signals=[win.signals])[0].to(DEVICE)

    def decode(z):
        tokens = pipe.model.decode(z[None], pos, signals=signals)[0].cpu()
        decoded = to_state_dict([Window(tokens, win.mask, win.pos)], state, pipe.tokenizer)
        return {k: v.to(DEVICE) for k, v in decoded.items()}

    anchor = decode(z0)
    z = nn.Parameter(z0.clone())

    def weights():
        return {k: w0[k] + (v - anchor[k]) for k, v in decode(z).items()}

    return [z], weights



TASKS = ["somma", "prodotto", "media_quadratica", "differenza", "seno"]
GROUPS = ["A", "R", "F", "D", "P", "T", "TF", "TD"]


def examples(x, k):
    u, v = x.T
    y = [(u+v)/2, u*v, ((u*u+v*v)/2).sqrt(), (u-v).abs(), torch.sin(torch.pi*u*v)][k]
    return torch.cat([x, torch.eye(5)[k].expand(len(x), 5), y[:, None]], 1)


def samples(seed):
    rng = torch.Generator().manual_seed(seed+5000)
    order = [(seed-301+i) % 5 for i in range(15)]
    train = torch.stack([examples(torch.rand(512, 2, generator=rng), k) for k in order])
    inside = torch.rand(1024, 2, generator=rng)
    x = torch.rand(4096, 2, generator=rng)*2-.5
    outside = x[((x < 0) | (x > 1)).any(1)][:1024]
    test = torch.stack([examples(x, k) for x in (inside, outside) for k in range(5)])
    ids = torch.randint(512, (15, 32, 128), generator=rng)
    return order, train.to(DEVICE), test.to(DEVICE), ids.to(DEVICE)


def run(pipe, seed, group, schedule):
    order, train, test, ids = samples(seed)
    net = network(seed)
    state = net.state_dict()
    w0 = {k: v.to(DEVICE) for k, v in state.items()}
    net.to(DEVICE)
    if group.startswith("T"):
        params, weights = latent(pipe, state, w0)
    else:
        direct = {k: nn.Parameter(v.clone()) for k, v in w0.items()}
        params, weights = list(direct.values()), lambda: direct

    def errors(w, batch):
        pred = torch.func.functional_call(net, w, (batch[..., :7],), strict=True)
        return (pred[..., 0] - batch[..., 7]).square()

    @torch.no_grad()
    def evaluate():
        return errors(weights(), test).mean(-1).tolist()

    with torch.no_grad():
        assert all(torch.equal(v, w0[k]) for k, v in weights().items())
    memory, baseline, trace = {}, {}, []
    initial = evaluate()
    start = time.perf_counter()
    for b, k in enumerate(order):
        opt = torch.optim.Adam(params, lr=.01)
        row = dict(task=k, windows=[])
        others = sorted(set(memory) - {k})
        if others:
            bank = torch.stack([memory[j] for j in others])
            ref = torch.stack([baseline[j] for j in others])
        for h in range(4):
            q, drift = 0, None
            if others:
                q = 32
                if group in ("D", "TD"):
                    with torch.no_grad():
                        drift = (errors(weights(), bank).mean(1)-ref).max().item()
                    q = 16 if drift <= .005 else 32 if drift <= .02 else 48 if drift <= .05 else 64
                if group == "P":
                    q = schedule[4*b+h]
            trace.append(q)
            row["windows"].append([q, drift])
            batches = train[b, ids[b, h*8:h*8+8]]
            if q:
                gen = torch.Generator().manual_seed(seed*1000+b*4+h)
                r = torch.randint(len(others)*128, (8, 64), generator=gen)[:, :q]
                batches[:, -q:] = bank.flatten(0, 1)[r.to(DEVICE)]
            for batch in batches:
                opt.zero_grad(set_to_none=True)
                loss = errors(weights(), batch).mean()
                loss.backward()
                opt.step()
            if h == 0:
                row["early"] = evaluate()[k]
        row["end"] = evaluate()
        if group not in ("A", "T"):
            with torch.no_grad():
                pool = train[b]
                if group == "R":
                    gen = torch.Generator().manual_seed(seed*100+b)
                    keep = torch.randperm(512, generator=gen)[:128].to(DEVICE)
                else:
                    if k in memory:
                        pool = torch.cat([pool, memory[k]])
                    keep = errors(weights(), pool).topk(128).indices
                memory[k] = pool[keep]
                baseline[k] = errors(weights(), memory[k]).mean()
                row.update(retained=int((keep >= 512).sum()), anchor=baseline[k].item())
        if b == 0:
            rows = []
        rows.append(row)
    return dict(seed=seed, group=group, initial=initial, blocks=rows,
                seconds=time.perf_counter()-start), trace


if __name__ == "__main__":
    path = Path("prove.jsonl")
    if path.exists():
        sys.exit("Usare una cartella vuota")
    pipe = WeightSpacePipeline.from_pretrained(str(Path(sys.prefix) / REV)).to(DEVICE)
    pipe.model.requires_grad_(False).eval()
    print(torch.cuda.get_device_name(), torch.__version__, flush=True)
    for seed in range(301, 306):
        schedule = None
        for group in GROUPS:
            result, trace = run(pipe, seed, group, schedule)
            if group == "D":
                gen = torch.Generator().manual_seed(seed+20000)
                schedule = [0]*4 + [trace[i+4] for i in torch.randperm(56, generator=gen).tolist()]
            with path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(result, allow_nan=False)+"\n")
            print(seed, group, round(result["seconds"], 2), flush=True)
