"""Verifica degli ingressi, delle scelte a parità di budget e della lettura."""
import torch
import numpy as np
from esperimento18 import (Adaptive,Temporal,SEEDS,stream,schedule,evaluation,exam,
                           forecast,run,GROUPS,FLOWS)
from esperimento16 import probes
from esperimento17 import run as previous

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
        inverse = set()
        for c,k,batch,idx,last in stream(s,flow):
            if events.get(c)==k:
                inverse.symmetric_difference_update([k])
            assert held.isdisjoint(map(tuple,batch[:,:2].tolist()))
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
    bank = Temporal(Adaptive(2101,[0],"FG"),name)
    bank.history = [0,1,2]*2
    before = bank.prediction()
    bank.signals = {0:.0,1:.5,2:.04}
    assert bank.prediction()==before
    assert bank.close_cycle()==1 and bank.prediction()!=before
    initial = [p.detach().clone() for p in bank.model.net.parameters()]
    exam(bank,2101,evaluation(2101))
    assert all(torch.equal(x,y) for x,y in zip(initial,bank.model.net.parameters()))
print("Calendari, etichette, causalità, ricorrenze e congelamento verificati.",flush=True)
# Esecuzione del riferimento senza dipendere dai profili della cartella corrente.
import esperimento17
esperimento17.profiles = lambda:[.5]*5
for name in ("MIX","PRED"):
    a,b = run(2001,51,"STR",name),previous(2001,51,"REV",name)
    assert a["cycles"][:7]==b["cycles"][:7]
    print("Replicati i sette cicli comuni di WSNE-17 per",name,flush=True)
