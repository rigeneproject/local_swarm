"""Verifica degli ingressi, delle scelte a parità di budget e della lettura."""
import torch
import numpy as np
from esperimento17 import (Adaptive,Predictive,SEEDS,stream,schedule,evaluation,exam,
                           weights,profiles,run,GROUPS,FLOWS)
from esperimento16 import probes, run as previous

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
        events = schedule(s,flow)
        assert sorted(events)==list(range(5,21))
        assert set(events[c] for c in (5,6,7))=={0,1,2}
        inverse = set()
        for c,k,batch,idx,last in stream(s,flow):
            if events.get(c)==k:
                inverse.symmetric_difference_update([k])
            assert held.isdisjoint(map(tuple,batch[:,:2].tolist()))
            assert (batch[:,k+2]==1).all()
            u,v = batch[:,:2].numpy().T
            y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
            np.testing.assert_allclose(batch[:,7],1-y if k in inverse else y,atol=1e-6)



assert weights([0]*4)==[.25]*4
assert weights([1,0,0,0])[0]<.05
resources = profiles()
assert all(0<=r<=1 for r in resources)
# Con le stesse osservazioni e risorse costanti META e MCP devono coincidere.
for name in GROUPS:
    model = Adaptive(2001,[0],"FG")
    bank = Predictive(model,name,[.5]*5)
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
    bank.losses = [.4,.8,.1,.2]
    support = evaluation(2001)[0][2,:16].clone()
    support[:,7] = 8.
    row = bank.start(2,support)
    contest = row["contest"]
    if name=="META":
        reference = contest
    if name=="MCP":
        assert reference==contest
    assert len(bank.spare)==2 and contest["loser"] not in bank.spare
    before = [p.detach().clone() for p in model.net.parameters()]
    saved = {k:[p.clone() for p in head] for k,head in bank.spare.items()}
    exam(bank,2001,evaluation(2001))
    assert all(torch.equal(x,y) for x,y in zip(before,model.net.parameters()))
    assert all(torch.equal(x,y) for k in saved for x,y in zip(saved[k],bank.spare[k]))
print("Campioni, calendario, pesi, tetto e congelamento verificati.",flush=True)
# Riproduzione dei risultati prima del primo cambio.
a,b = run(1901,51,"REV","UTIL"),previous(1901,51,"PM","UTIL")
assert a["cycles"][:4]==b["cycles"][:4]
print("Replicati i quattro cicli comuni di WSNE-16.")
