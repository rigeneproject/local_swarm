"""Esperimento sequenziale WSNE-02. Eseguire in una cartella senza risultati."""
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
    net.add_module("clock_mlp", nn.Sequential(nn.Linear(2, 64), nn.Tanh(),
                                              nn.Linear(64, 64), nn.Tanh()))
    net.add_module("critic", nn.Linear(64, 1))
    for layer in net.modules():
        if isinstance(layer, nn.Linear):
            nn.init.xavier_uniform_(layer.weight)
            nn.init.zeros_(layer.bias)
    return net.requires_grad_(False)


def latent(pipe, state, w0):
    win, = pipe.prepare_state(state, lape=None)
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


def data(seed):
    g = torch.Generator().manual_seed(seed + 50000)
    sets = {}
    for task in ("prod", "diff"):
        for split, count in (("train", 512), ("id", 2048), ("ood", 2048)):
            if split == "ood":
                x = torch.rand(8192, 2, generator=g) * 2 - .5
                x = x[((x < 0) | (x > 1)).any(1)][:count]
            else:
                x = torch.rand(count, 2, generator=g)
            assert len(x) == count
            y = x.prod(1) if task == "prod" else (x[:, 0] - x[:, 1]).abs()
            x[:, 0] += -2 if task == "prod" else 1
            sets[task, split] = torch.cat([x, y[:, None]], 1).to(DEVICE)
    return sets


def run(seed, first, method, lr, confirm):
    other = "diff" if first == "prod" else "prod"
    sets = data(seed)
    old, new = sets[first, "train"], sets[other, "train"]
    g = torch.Generator().manual_seed(seed + 90000)
    idx = torch.randint(512, (2, 100, 128), generator=g).to(DEVICE)
    replay = torch.randint(128, (100, 32), generator=g).to(DEVICE)
    random_ids = torch.randperm(512, generator=g)[:128].to(DEVICE)
    net = network(seed)
    state = net.state_dict()
    w0 = {k: v.to(DEVICE) for k, v in state.items()}
    net.to(DEVICE)
    if method == "B":
        params, weights = latent(pipe, state, w0)
    else:
        direct = {k: nn.Parameter(v.clone()) for k, v in w0.items()}
        params, weights = list(direct.values()), lambda: direct

    def errors(w, batch):
        pred = torch.func.functional_call(net, w, (batch[:, :2],), strict=True)
        return (pred[:, 0] - batch[:, 2]).square()

    @torch.no_grad()
    def evaluate(prefix):
        w = weights()
        return {f"{prefix}_{name}_{split}": errors(w, sets[t, split]).mean().item()
                for name, t in (("old", first), ("new", other)) for split in ("id", "ood")}

    def train(batches, mid=None):
        opt = torch.optim.Adam(params, lr=lr)
        for i, batch in enumerate(batches):
            opt.zero_grad(set_to_none=True)
            loss = errors(weights(), batch).mean()
            loss.backward()
            opt.step()
            if mid is not None and i == 19:
                mid.update(evaluate("early"))

    with torch.no_grad():
        assert all(torch.equal(v, w0[k]) for k, v in weights().items())
    base = dict(seed=seed, first=first, lr=lr, **evaluate("start"))
    train(old[idx[0]])
    base.update(evaluate("switch"))
    saved = [p.detach().clone() for p in params]
    with torch.no_grad():
        hard = errors(weights(), old).topk(128).indices
    groups = ("AC" if method == "A" else "BDE") if confirm else method
    for group in groups:
        with torch.no_grad():
            for p, original in zip(params, saved):
                p.copy_(original)
        batches = new[idx[1]]
        if group in "CDE":
            ids = random_ids if group == "E" else hard
            batches[:, 96:] = old[ids[replay]]
        row = dict(base, group=group)
        torch.cuda.synchronize()
        t = time.perf_counter()
        train(batches, row)
        torch.cuda.synchronize()
        row["seconds_stage2"] = time.perf_counter() - t
        row.update(evaluate("end"))
        yield row


def write(path, row):
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, allow_nan=False) + "\n")


if __name__ == "__main__":
    if any(Path(p).exists() for p in ("sviluppo.jsonl", "conferma.jsonl")):
        sys.exit("Usare una cartella vuota per una nuova esecuzione.")
    pipe = WeightSpacePipeline.from_pretrained(str(Path(sys.prefix) / REV)).to(DEVICE)
    pipe.model.requires_grad_(False).eval()
    print(torch.cuda.get_device_name(), torch.__version__, flush=True)
    best = {}
    for method in "AB":
        scores = {}
        for lr in (.003, .01, .03):
            values = []
            for seed in (11, 12):
                for first in ("prod", "diff"):
                    row, = run(seed, first, method, lr, False)
                    write("sviluppo.jsonl", row)
                    values.extend([row["switch_old_id"], row["end_new_id"]])
            scores[lr] = sum(values)/len(values)
            print(method, lr, scores[lr], flush=True)
        best[method] = min(scores, key=scores.get)
    print(best, flush=True)
    for seed in range(101, 109):
        for first in ("prod", "diff"):
            for method in "AB":
                for row in run(seed, first, method, best[method], True):
                    write("conferma.jsonl", row)
            print(seed, first, flush=True)
