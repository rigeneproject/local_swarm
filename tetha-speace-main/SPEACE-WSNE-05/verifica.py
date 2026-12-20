"""Controlli sui campioni ricostruiti, con formule indipendenti in NumPy."""
import numpy as np
import torch
from esperimento import DEV, TEST, REGIMES, evaluation, stream, network, store, alignment


def check(batch, k, outside):
    u, v = batch[:, 0], batch[:, 1]
    y = [np.mean([u, v], axis=0), u*v, np.hypot(u, v)/np.sqrt(2),
         np.maximum(u, v)-np.minimum(u, v), np.sin(u*v*np.pi)][k]
    np.testing.assert_allclose(y, batch[:, -1], atol=1e-6)
    assert (batch[:, 2:7] == np.eye(5)[k]).all()
    assert ((batch[:, :2] >= -.5) & (batch[:, :2] <= 1.5)).all()
    assert (((batch[:, :2] < 0) | (batch[:, :2] > 1)).any(1) == outside).all()
    return set(map(tuple, batch[:, :2].tolist()))



net = network(42)
old = None
for i in range(4):
    batch = torch.rand(512,8)
    old = store(net,batch,old,torch.Generator().manual_seed(i))
    assert [len(x) for x in old["banks"]] == [6,5,5]
    assert len(old["probe"]) == 4
    for b in old["banks"]:
        assert not (old["probe"][:,None] == b[None]).all(-1).any()

probe = torch.rand(3,4,8)
banks = [torch.rand(3,n,8) for n in (6,5,5)]
grads = []
for x in [probe,*banks]:
    loss = (net(x[...,:7]).squeeze(-1)-x[...,7]).square().mean()
    dw,db = torch.autograd.grad(loss, tuple(net.critic.parameters()))
    grads.append(torch.cat([dw.flatten(),db]))
expected = torch.nn.functional.cosine_similarity(torch.stack(grads[1:]),grads[0][None])
np.testing.assert_allclose(alignment(net,probe,banks),expected.numpy(),atol=2e-6)
print("Allineamento verificato contro autograd.")

for seed in (*DEV,*TEST):
    used = set()
    for j,test in enumerate(evaluation(seed)):
        assert test.shape == (5,1024,8)
        for k,task in enumerate(test):
            used.update(check(task.numpy(),k,j==3))
    for env in REGIMES:
        visits = []
        for c,k,batch,idx in stream(seed,env):
            assert batch.shape == (512,8) and idx.shape == (24,128)
            low,high = (0.,1.)
            if env=="shift" and c in (4,5):
                high = .5
            if env=="shift" and c in (6,7):
                low = .5
            assert batch[:,:2].min() >= low and batch[:,:2].max() <= high
            assert check(batch.numpy(),k,False).isdisjoint(used)
            visits.append((c,k))
        assert sorted(visits) == [(c,k) for c in range(1,11) for k in range(5)
                                  if not (k==4 and c in (5,6,7))]
print("Verificati campioni, domini, formule e pausa su 13 semi e due ambienti.")
