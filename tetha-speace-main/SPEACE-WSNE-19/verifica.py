"""Verifica degli ingressi, delle scelte a parità di budget e della lettura."""
import torch
import numpy as np
from esperimento19 import (Effort,Controller,controls,SEEDS,stream,schedule,evaluation,exam,
                           forecast,run,GROUPS,FLOWS)
from esperimento16 import probes
from esperimento18 import run as previous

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
        assert sorted(events)==list(range(5,38))
        assert set(events[c] for c in (5,6,7))=={0,1,2}
        rng = torch.Generator().manual_seed(920000+s)
        inverse = set()
        for c,k,batch,idx,last in stream(s,flow):
            if events.get(c)==k:
                inverse.symmetric_difference_update([k])
            assert held.isdisjoint(map(tuple,batch[:,:2].tolist()))
            check = controls(rng,k,k in inverse).reshape(192,8)
            points = set(map(tuple,check[:,:2].tolist()))
            assert len(points)==192 and points.isdisjoint(held)
            assert points.isdisjoint(map(tuple,batch[:,:2].tolist()))
            batch = torch.cat((batch,check))
            assert (batch[:,k+2]==1).all()
            u,v = batch[:,:2].numpy().T
            y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
            np.testing.assert_allclose(batch[:,7],1-y if k in inverse else y,atol=1e-6)


for seq,lag,target in [([1]*3,1,1),([0,2]*2,2,0),([2,0,1]*2,3,2),
                       ([1,2,1,0]*2,4,1),([0,2,1,1,2]*2,5,0)]:
    period,table = forecast(seq)
    assert period==lag and table["REG"][target]==.9
    for v in table.values():
        np.testing.assert_allclose(sum(v),1.)
for seq in ([],[0,1,2],[None]*8,[2,0,None,2,0,None]):
    assert forecast(seq)[0]==0
for name in GROUPS:
    bank = Controller(Effort(2101,[0],"FG"),name)
    bank.history = [0,1,2]*2
    before = bank.prediction()
    bank.signals = {0:.0,1:.5,2:.04}
    assert bank.prediction()==before
    assert bank.close_cycle()==1 and bank.prediction()!=before
    initial = [p.detach().clone() for p in bank.model.net.parameters()]
    exam(bank,2101,evaluation(2101))
    assert all(torch.equal(x,y) for x,y in zip(initial,bank.model.net.parameters()))
print("Calendari, etichette, causalità, ricorrenze e congelamento verificati.",flush=True)

for i in range(10):
    for k in range(3):
        rng = torch.Generator().manual_seed(94000+100*i+k)
        check_rng = torch.Generator().manual_seed(850000+10*i+k)
        test = evaluation(4301+i)[0][k]
        held = set(map(tuple,test[:,:2].tolist()))
        for j in range(9):
            batch = torch.rand(512,2,generator=rng)
            torch.randint(512,(24,128),generator=rng)
            assert held.isdisjoint(map(tuple,batch.tolist()))
            if j>=3:
                check = controls(check_rng,k).reshape(192,8)
                points = set(map(tuple,check[:,:2].tolist()))
                assert len(points)==192 and points.isdisjoint(held)
                assert points.isdisjoint(map(tuple,batch.tolist()))
print("Separazione dei controlli GPU verificata.",flush=True)
a,b = run(2101,51,"STR","REG24"),previous(2101,51,"STR","REG")
assert a["cycles"]==b["cycles"] and a["exam"]==b["exam"]
for x,y in zip(a["rows"],b["rows"]):
    assert all(x[k]==v for k,v in y.items() if k!="early")
print("REG24 replica i 37 cicli WSNE-18, seme 2101, politica 51, STR.")
