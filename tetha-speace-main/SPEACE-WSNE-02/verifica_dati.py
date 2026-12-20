"""Verifica indipendente delle etichette e dei domini ricostruiti dai semi."""
import torch
from esperimento import data

for seed in (11, 12, *range(101, 109)):
    sets = data(seed)
    for task in ("prod", "diff"):
        points = {}
        for split, expected in (("train", 512), ("id", 2048), ("ood", 2048)):
            batch = sets[task, split].cpu()
            assert batch.shape == (expected, 3)
            x, v, y = batch.T
            u = x + 2 if task == "prod" else x - 1
            assert ((x < 0) if task == "prod" else (x > 0)).all()
            assert torch.allclose(y, u*v if task == "prod" else (u-v).abs(), atol=2e-7)
            inside = (u >= 0) & (v >= 0) & (u <= 1) & (v <= 1)
            assert (inside == (split != "ood")).all()
            assert (u >= -.5).all() and (u <= 1.5).all()
            assert (v >= -.5).all() and (v <= 1.5).all()
            points[split] = set(map(tuple, batch[:, :2].tolist()))
        assert points["train"].isdisjoint(points["id"] | points["ood"])
print("Controllati 10 semi, 2 funzioni e 3 insiemi per funzione.")
