"""Verifiche indipendenti su segnali, archivio, campioni e continuità con WSNE-05."""
import json
import numpy as np
import torch
from esperimento06 import Gate, archive, network, TEST, stream, evaluation, BASE, run
import esperimento as prev

for r in (0,2,5):
    gate = Gate("E"+str(r))
    trace = [gate.step(x) for x in [1.]*40+[0.]*30+[1.,0.]*15]
    fired = np.flatnonzero([t[0] for t in trace])
    assert fired[0]==1 and min(np.diff(fired))>=r+1 and max(fired)<40
    assert all(.15<=w[5]<=.75 for _,w in trace)
    assert all(not w[2] for f,w in trace if f)
assert sum(Gate("F").step(1.)[0] for _ in range(10))==0

net = network(4)
old = None
for i in range(10):
    batch = prev.examples(torch.rand(512,2),i%5)
    old = archive(net,batch,old,torch.Generator().manual_seed(i),True)
    assert [len(x) for x in old["banks"]]==[6,5,5]
    for b,(y,mask) in zip(old["banks"],old["targets"]):
        pred = net(b[:,:7])[:,0].detach()
        assert torch.equal((pred-b[:,7]).abs()<=.1,mask)
        torch.testing.assert_close(y,b[:,7]+.25*(pred-b[:,7])*mask)
        assert not (old["probe"][:,None]==b[None]).all(-1).any()
for s in TEST:
    test = evaluation(s)
    points = set()
    for x in test:
        assert x.shape==(5,1024,8)
        points.update(map(tuple,x[0,:,:2].tolist()))
    visits = []
    for c,k,batch,idx,last in stream(s):
        visits.append((c,k))
        assert points.isdisjoint(map(tuple,batch[:,:2].tolist()))
        assert idx.shape==(24,128)
        u,v = batch[:,:2].numpy().T
        y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
        np.testing.assert_allclose(y,batch[:,7].numpy(),atol=1e-6)
        assert batch[:,:2].min()>=0 and batch[:,:2].max()<=1
        if c in (4,5):
            assert batch[:,:2].max()<=.5
        if c in (6,7):
            assert batch[:,:2].min()>=.5
    assert len(visits)==47 and len(set(visits))==47
# Ripetere una traiettoria già misurata nella prova precedente, stesso ordine.
genome = json.loads((BASE/"politiche.json").read_text())["51"]["genome"]
for g in ("L","F"):
    a = prev.run(701,"shift",g,genome,51)
    b = run(701,"libera",g,51,genome)
    assert [c["ID"] for c in a["cycles"]]==b["cycles"]
    assert a["OOD"]==b["OOD"]
print("Superati i controlli su calendario, consolidamento, dati e repliche F/L di WSNE-05.")
