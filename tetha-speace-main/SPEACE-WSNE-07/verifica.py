"""Verifiche indipendenti di importanze, aggiornamenti, dati e base E2."""
import torch
import numpy as np
from copy import deepcopy
from esperimento07 import (network, flat, fisher, normalise, permute, Protection,
                           stream, evaluation, DEV, TEST, TASKS, State, errors)
import esperimento06 as old

net = network(42)
params = list(net.parameters())
x = torch.rand(20,7)
jac = torch.stack([flat(torch.autograd.grad(net(row).sum(),params)) for row in x])
torch.testing.assert_close(fisher(net,x),jac.square().mean(0),atol=2e-7,rtol=2e-5)
imp = normalise(fisher(net,x))
shuffled = permute(imp,params,123)
assert not torch.equal(shuffled,imp)
sizes = [p.numel() for p in params]
for a,b in zip(imp.split(sizes),shuffled.split(sizes)):
    assert torch.equal(a.sort().values,b.sort().values)

for g in ("EWC","SI","LOC","LOC-U"):
    model = deepcopy(net)
    ps = list(model.parameters())
    reg = Protection(model,g,.1,{"EWC":imp,"SI":imp},123)
    ref = flat(ps)
    with torch.no_grad():
        for p in ps:
            p.add_(.01)
    oracle = deepcopy(model)
    vals = list(oracle.parameters())
    opt = torch.optim.Adam(ps,lr=.01)
    other = torch.optim.Adam(vals,lr=.01)
    for _ in range(3):
        opt.zero_grad()
        other.zero_grad()
        model(x).square().mean().backward()
        reg.step(ps,opt)
        loss = oracle(x).square().mean()
        start = flat(vals)
        if g in ("EWC","SI"):
            loss = loss+.05*(imp*(torch.cat([p.flatten() for p in vals])-ref).square()).sum()
        loss.backward()
        other.step()
        if g.startswith("LOC"):
            scale = 1/(1+.1*imp)
            if g=="LOC-U":
                scale = scale.mean()
            expected = start+(flat(vals)-start)*scale
            with torch.no_grad():
                for p,v in zip(vals,expected.split(sizes)):
                    p.copy_(v.view_as(p))
        torch.testing.assert_close(flat(ps),flat(vals),rtol=2e-5,atol=1e-6)

for s in (*DEV,*TEST):
    points = set()
    for data in evaluation(s):
        points.update(map(tuple,data[0,:,:2].tolist()))
    for k in TASKS:
        blocks = list(stream(s,k))
        assert len(blocks)==47
        for i,c,t,batch,idx,last in blocks:
            assert not (5<=c<=7 and t==k)
            assert points.isdisjoint(map(tuple,batch[:,:2].tolist()))
            assert (batch[:,2+t]==1).all()
            u,v = batch[:,:2].numpy().T
            y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][t]
            np.testing.assert_allclose(batch[:,7].numpy(),y,atol=1e-6)
# Identico ordine crescente e compito di WSNE-06, senza protezione.
state = State(801,51,4)
test = evaluation(801)
old_run = old.run(801,"esclusa","E2",51,state.genome)
for item in stream(801,4):
    i,c,k = item[:3]
    if (c,k)==(8,4):
        assert old_run["blocks"][i]["before"]==errors(state.net,test[0][4]).mean().item()
        break
    state.block(item,test,suspend=(c,k)==(4,4))
    assert state.rows[-1]["after"]==old_run["blocks"][i]["after"]
print("Superati controlli su Fisher, penalità, passi locali, dati e replica di E2.")

# Verifica SI con accumulo indipendente per tensore e due passaggi distinti.
state = State(901,51,3)
for item in stream(901,3):
    i,c,k,batch,idx,last = item
    if (c,k)==(4,3):
        break
    state.block(item,evaluation(901))
replica = deepcopy(state.net)
seen = []
def capture(module,args):
    if module.training and args[0].shape==(128,7):
        seen.append(args[0].clone())
handle = state.net.register_forward_pre_hook(capture)
imp = state.block(item,evaluation(901),suspend=True)
handle.remove()
assert len(seen)==24
ps = list(replica.parameters())
initial = [p.detach().clone() for p in ps]
omega = [torch.zeros_like(p) for p in ps]
opt = torch.optim.Adam(ps,lr=.01)
# Ricostruire i bersagli con una tabella esatta dei dati di addestramento.
lookup = {}
for visit in stream(901,3):
    for row in visit[3]:
        lookup[tuple(row[:7].tolist())]=row[7].item()
    if visit[0]==i:
        break
for x in seen:
    y = torch.tensor([lookup[tuple(row.tolist())] for row in x])
    before = [p.detach().clone() for p in ps]
    opt.zero_grad()
    (replica(x[:96])[:,0]-y[:96]).square().mean().backward()
    grads = [p.grad.clone() for p in ps]
    opt.zero_grad()
    (replica(x)[:,0]-y).square().mean().backward()
    opt.step()
    for w,a,p,g in zip(omega,before,ps,grads):
        w.add_((a-p.detach())*g)
result = flat([w.relu()/((a-p.detach())**2+.001) for a,p,w in zip(initial,ps,omega)])
torch.testing.assert_close(result/result.mean(),imp["SI"],atol=1e-4,rtol=1e-4)
print("Verificata SI su una visita di sviluppo con 24 aggiornamenti.")
