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


for seed in range(301, 306):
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
print("Dati verificati per 5 semi, 75 blocchi e 50 insiemi di test.")
