"""SPEACE-WSNE-01: verifica locale CUDA, senza accesso ai dati di test."""
import argparse
import json
import os
import platform
import sys
import time
from importlib.metadata import version
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from torch import nn
from theta import WeightSpacePipeline
from theta.windowing import Window, to_state_dict

REV = "1ca50ef01360affdefa2f704371f9d51ba7291d8"
DEVICE = "cuda:0"
STEPS = 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogo", action="store_true")
    parser.add_argument("output", nargs="?", type=Path)
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA non disponibile, prova annullata")
    torch.manual_seed(42)
    torch.cuda.reset_peak_memory_stats()
    free, total = torch.cuda.mem_get_info()
    report = dict(gpu=torch.cuda.get_device_name(), python=platform.python_version(),
                  torch=torch.__version__, cuda=torch.version.cuda, theta=version("wsl-theta"),
                  revision=REV, total_MiB=total/2**20, free_before_MiB=free/2**20,
                  seed=42, steps=STEPS, batch=128, lr=0.01)
    peaks = {}

    def measure(stage):
        torch.cuda.synchronize()
        peaks[stage] = round(torch.cuda.max_memory_allocated()/2**20, 2)
        print(stage, peaks[stage], "MiB", flush=True)

    pipe = WeightSpacePipeline.from_pretrained(str(Path(sys.prefix) / REV)).to(DEVICE)
    pipe.model.eval().requires_grad_(False)
    report["theta_parameters"] = sum(p.numel() for p in pipe.model.parameters())
    if not all(p.is_cuda for p in pipe.model.parameters()):
        raise RuntimeError("Theta non interamente su GPU")
    measure("load")
    net = nn.Sequential(nn.Linear(2, 16), nn.Tanh(), nn.Linear(16, 16),
                        nn.Tanh(), nn.Linear(16, 1))
    if args.catalogo:
        net = nn.Sequential()
        net.add_module("clock_mlp", nn.Sequential(nn.Linear(2, 64), nn.Tanh(),
                                                  nn.Linear(64, 64), nn.Tanh()))
        net.add_module("critic", nn.Linear(64, 1))
    for layer in net.modules():
        if isinstance(layer, nn.Linear):
            nn.init.xavier_uniform_(layer.weight)
            nn.init.zeros_(layer.bias)
    state = net.state_dict()
    w0 = {k: v.to(DEVICE) for k, v in state.items()}
    net.to(DEVICE).requires_grad_(False)
    report["target_parameters"] = sum(t.numel() for t in w0.values())
    x = torch.rand(report["batch"], 2).to(DEVICE)
    y = x.prod(dim=1, keepdim=True)

    # Una finestra senza padding, come nel notebook train.ipynb di Weight Space Labs.
    # La forma (16, 2) manca dal catalogo ufficiale. Nessuna API esterna.
    lape = {name: torch.zeros(512) for name in state}
    report["lape"] = "zero vectors (ablation)"
    if args.catalogo:
        lape = None
        report["lape"] = "official lookup"
    win, = pipe.prepare_state(state, lape=lape)
    n = int(win.mask.any(dim=-1).sum())
    win = Window(win.tokens[:n], win.mask[:n], win.pos[:n],
                 {k: v[:n] for k, v in win.signals.items()})
    pos = win.pos[None].to(DEVICE)
    signals = {k: v[None].to(DEVICE) for k, v in win.signals.items()}
    with torch.no_grad():
        z0 = pipe.model.encode([win.tokens], [win.pos], signals=[win.signals])[0].to(DEVICE)
    report["latent_shape"] = list(z0.shape)
    report["latent_dtype"] = str(z0.dtype)
    measure("encode")

    def decode(z):
        tokens = pipe.model.decode(z[None], pos, signals=signals)[0].cpu()
        decoded = to_state_dict([Window(tokens, win.mask, win.pos)], state, pipe.tokenizer)
        return {k: v.to(DEVICE) for k, v in decoded.items()}

    anchor = decode(z0)
    measure("decode")
    z = nn.Parameter(z0.clone())
    optimizer = torch.optim.Adam([z], lr=report["lr"])

    def loss():
        weights = {k: w0[k] + (v - anchor[k]) for k, v in decode(z).items()}
        out = torch.func.functional_call(net, weights, (x,), strict=True)
        return nn.functional.mse_loss(out, y)

    initial = loss().item()
    if abs(initial - nn.functional.mse_loss(net(x), y).item()) > 1e-6:
        raise RuntimeError("Errore nella ricostruzione iniziale con residuo")
    torch.cuda.synchronize()
    start = time.perf_counter()
    for i in range(STEPS):
        optimizer.zero_grad(set_to_none=True)
        error = loss()
        error.backward()
        if i == 0:
            report["first_gradient_norm"] = z.grad.norm().item()
        optimizer.step()
    torch.cuda.synchronize()
    report["loop_seconds"] = time.perf_counter() - start
    measure("train")
    with torch.no_grad():
        final = loss().item()
    report.update(mse_before=initial, mse_after=final, latent_delta=(z-z0).norm().item(),
                  cumulative_allocated_peak_MiB=peaks,
                  reserved_peak_MiB=torch.cuda.max_memory_reserved()/2**20)
    if not (report["first_gradient_norm"] > 0 and report["latent_delta"] > 0 and final < initial):
        raise RuntimeError(f"Controllo aggiornamento fallito: {report}")
    result = json.dumps(report, indent=2, allow_nan=False)
    print(result)
    if args.output:
        args.output.write_text(result + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
