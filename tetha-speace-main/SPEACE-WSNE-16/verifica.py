"""Verifica degli ingressi, delle scelte a parità di budget e della lettura."""
import torch
import numpy as np
from esperimento16 import (Adaptive,Economy,SEEDS,stream,probes,evaluation,exam,
                           value,run,GROUPS,FLOWS)
from esperimento15 import run as previous

for s in SEEDS:
    tests = evaluation(s)
    held = {tuple(p) for test in tests for p in test[0,:,:2].tolist()}
    cal,episodes = probes(s)
    assert held.isdisjoint(map(tuple,cal.tolist()))
    held.update(map(tuple,cal.tolist()))
    for k,b,support in episodes:
        coords = list(map(tuple,support[:,:2].tolist()))
        assert held.isdisjoint(coords)
        held.update(coords)
        u,v = support[:,:2].numpy().T
        y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2)][k]
        np.testing.assert_allclose(support[:,7],1-y if b else y,atol=1e-6)
    for flow in FLOWS:
        changes = {0:{7,12,15},1:{5,8,11,14},2:{6,10,13,16}}
        if flow=="MP":
            changes[1],changes[2] = changes[2],changes[1]
        inverse = set()
        for c,k,batch,idx,last in stream(s,flow):
            if c in changes.get(k,set()):
                inverse.symmetric_difference_update([k])
            assert held.isdisjoint(map(tuple,batch[:,:2].tolist()))
            assert (batch[:,k+2]==1).all()
            u,v = batch[:,:2].numpy().T
            y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
            np.testing.assert_allclose(batch[:,7],1-y if k in inverse else y,atol=1e-6)

assert value("LRU",(5,1),10,.1,.1,0)>value("LRU",(4,3),10,.1,.1,0)
assert value("LFU",(5,1),10,.1,.1,0)<value("LFU",(4,3),10,.1,.1,0)
assert value("MIX",(4,2),10,.9,.1,0)>value("MIX",(4,2),10,.1,.9,0)
assert value("MIX",(4,2),10,.9,.1,1)<value("MIX",(4,2),10,.1,.9,1)

# Versioni con storie distinte per controllare espulsione e rifiuto.
for policy,want in zip(GROUPS,[2,0,1,1,2,1]):
    model = Adaptive(1901,[0],"FG")
    bank = Economy(model,policy)
    model.visit = 10
    model.last = {k:.01 for k in range(3)}
    bank.mature = [2]*5
    bank.recent = [0]*10
    bank.cost[:3] = [.9,.01,.9]
    bank.utility[:3] = [.9,.8,.2]
    bank.current[2] = (9,5)
    bank.saved = {0:(1,4),1:(5,1)}
    bank.spare = {k:tuple(p.detach().clone() for p in bank.head(k)) for k in (0,1)}
    bank.active[:2] = [1,1]
    bank.seen = {0,1,2}
    support = evaluation(1901)[0][2,:16].clone()
    support[:,7] = 8.
    row = bank.start(2,support)
    assert row["contest"]["loser"]==want and set(bank.spare)=={0,1,2}-{want}
    assert set(bank.spare)==set(bank.saved) and bank.active[want]==0
    before = [p.detach().clone() for p in model.net.parameters()]
    saved = {k:[p.clone() for p in head] for k,head in bank.spare.items()}
    exam(bank,1901,evaluation(1901))
    assert all(torch.equal(x,y) for x,y in zip(before,model.net.parameters()))
    assert all(torch.equal(x,y) for k in saved for x,y in zip(saved[k],bank.spare[k]))
print("Dati, valori, espulsioni, rifiuti e congelamento verificati.",flush=True)
# PM riproduce il flusso F2 fino al sesto ciclo incluso sul seme di controllo.
a,b = run(1801,51,"PM","KEEP"),previous(1801,51,"F2")
assert a["cycles"][:6]==b["cycles"][:6]
for left,right in zip(a["rows"],b["rows"]):
    if left["c"]>6:
        break
    assert all(left[k]==v for k,v in right.items())
print("Replicato il tratto comune di WSNE-15.")
