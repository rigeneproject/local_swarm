"""Verifiche indipendenti di dati e SI cumulativa."""
import torch
import numpy as np
from esperimento08 import (SEEDS,ENVS,stream,evaluation,update_map,penalty_terms,Learner)

for seed in SEEDS:
    tests = set()
    for test in evaluation(seed):
        tests.update(map(tuple,test[0,:,:2].tolist()))
    for left,right in zip(stream(seed,ENVS[0]),stream(seed,ENVS[1]),strict=True):
        c,k,batch,idx,last = left
        assert (c,k,last)==(right[0],right[1],right[-1])
        assert torch.equal(idx,right[3]) and torch.equal(batch[:,:7],right[2][:,:7])
        assert tests.isdisjoint(map(tuple,batch[:,:2].tolist()))
        assert batch.shape==(512,8) and (batch[:,k+2]==1).all()
        u,v = batch[:,:2].numpy().T
        y = [(u+v)*.5,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
        np.testing.assert_allclose(batch[:,7],y,atol=1e-6)
        if (k==1 and c in range(5,13)) or (k==2 and c in range(6,10)):
            y = 1-y
        np.testing.assert_allclose(right[2][:,7],y,atol=1e-6)
print("Dati appaiati ed etichette verificati sui dieci semi.")

torch.manual_seed(8)
maps, history = {},{}
for j in range(40):
    k = j%5
    importance = torch.rand(250).relu()
    importance[::10] = 0
    importance /= importance.mean()
    anchor = torch.randn(250)
    maps[k] = update_map(maps.get(k),importance,anchor)
    history.setdefault(k,[]).append((importance,anchor))
    if j in (20,27):
        del maps[k],history[k]
    x = torch.randn(250,requires_grad=True)
    total = sum(.8**i*a.mean() for past in history.values() for i,(a,w) in enumerate(reversed(past)))
    loss = sum(.05*.8**i*(a*(x-w).square()).sum() for past in history.values()
               for i,(a,w) in enumerate(reversed(past)))/total
    loss.backward()
    m,z = penalty_terms(maps)
    torch.testing.assert_close(x.grad,m*x-z,rtol=1e-5,atol=2e-6)
print("Gradiente cumulativo verificato contro autograd e storia esplicita.")

# Un allarme deve rimuovere soltanto la protezione corrente in A.
for st in "BSGA":
    model = Learner(1,[0]*6,"F",st)
    model.maps = {0:0,1:1}
    model.memory = {0:0,1:1}
    model.last = {0:.002}
    data = torch.zeros(512,8)
    data[:,7] = 10
    record = model.begin(0,data)
    assert record["alarm"] and record["release"]==(st=="A")
    assert set(model.memory)=={1} and set(model.maps)==({1} if st=="A" else {0,1})
print("Rilascio selettivo verificato.")
