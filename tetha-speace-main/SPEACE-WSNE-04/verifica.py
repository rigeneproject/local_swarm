"""Controlli sui campioni ricostruiti, con formule indipendenti in NumPy."""
import numpy as np
from esperimento import samples


def check(batch, k, outside):
    u, v = batch[:, 0], batch[:, 1]
    y = [np.mean([u, v], axis=0), u*v, np.hypot(u, v)/np.sqrt(2),
         np.maximum(u, v)-np.minimum(u, v), np.sin(u*v*np.pi)][k]
    np.testing.assert_allclose(y, batch[:, -1], atol=1e-6)
    assert (batch[:, 2:7] == np.eye(5)[k]).all()
    assert ((batch[:, :2] >= -.5) & (batch[:, :2] <= 1.5)).all()
    assert (((batch[:, :2] < 0) | (batch[:, :2] > 1)).any(1) == outside).all()
    return set(map(tuple, batch[:, :2].tolist()))


for seed in (*range(401,406), *range(501,511)):
    order, train, test, ids = samples(seed)
    train, test = train.cpu().numpy(), test.cpu().numpy()
    assert train.shape == (15, 512, 8) and test.shape == (10, 1024, 8)
    assert ids.min() >= 0 and ids.max() < 512
    used = set()
    for k in range(5):
        used.update(check(test[k], k, False))
        used.update(check(test[k+5], k, True))
    for k, batch in zip(order, train):
        points = check(batch, k, False)
        assert len(points) == 512 and points.isdisjoint(used)
        used.update(points)
print("Dati verificati per 15 semi, 225 blocchi e 150 insiemi di test.")

# Verifica su dati sintetici con ID univoci e priorità riprodotte separatamente.
import torch
from esperimento import archive
gen = torch.Generator().manual_seed(900)
ref = torch.Generator().manual_seed(900)
keys, old = [], None
for i in range(3):
    batch = (torch.arange(512)+512*i)[:,None].float()
    old = archive(batch, batch[:,0], old, gen, i)
    rnd = torch.randperm(512, generator=ref)[:128]
    keys.extend(torch.rand(512, generator=ref, dtype=torch.float64).tolist())
    assert torch.equal(old[0][0], batch[rnd])
    assert torch.equal(old[0][1], batch[-128:].flip(0))
    expected = sorted(range(len(keys)), key=keys.__getitem__, reverse=True)[:128]
    assert old[0][2,:,0].tolist() == expected
    assert old[2].tolist() == [j//512 for j in expected]
print("Tre archivi verificati su tre visite.")
