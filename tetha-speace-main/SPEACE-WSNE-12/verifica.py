"""Controlli sui campioni, sui gradienti SI e sui riferimenti storici."""
import torch
import numpy as np
from esperimento12 import SEEDS, stream, evaluation, Adaptive, policy, run
from esperimento11 import run as previous
for s in SEEDS:
    points = set()
    for test in evaluation(s):
        points.update(map(tuple,test[0,:,:2].tolist()))
    cal = torch.rand(512,2,generator=torch.Generator().manual_seed(s+50000))
    assert points.isdisjoint(map(tuple,cal.tolist()))
    points.update(map(tuple,cal.tolist()))
    for c,k,batch,idx,last in stream(s):
        assert points.isdisjoint(map(tuple,batch[:,:2].tolist()))
        assert (batch[:,k+2]==1).all()
        u,v = batch[:,:2].numpy().T
        y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
        if (k==1 and c>=5) or (k==2 and c in range(6,10)):
            y = 1-y
        np.testing.assert_allclose(batch[:,7],y,atol=1e-6)


for group in ("DA","FA"):
    lab = Adaptive(1501,[0],group)
    _,k,batch,_,_ = next(stream(1501))
    # Una sonda con residui opposti genera un conflitto unitario su tutti i blocchi.
    mirror = batch[:128].clone()
    with torch.no_grad():
        mirror[:,7] = 2*lab.net(mirror[:,:7]).flatten()-mirror[:,7]
    lab.memory[(k+1)%5] = dict(probe=mirror)
    np.testing.assert_allclose(lab.conflict(batch,[(k+1)%5]),1.,atol=2e-6)
    lab.memory[(k+1)%5]["probe"] = batch[:128]
    assert not any(lab.conflict(batch,[(k+1)%5]))
    lab.memory.clear()
    n = len(lab.blocks)
    lab.maps = {k:(torch.rand(n),torch.randn(n))}
    lab.begin((k+1)%5,batch)
    mass,target = lab.terms()
    x = torch.randn(n,requires_grad=True)
    imp,anchor = lab.maps[k]
    coeff = torch.tensor(lab.gains)[lab.blocks]
    loss = .05*(coeff*imp*(x-anchor)**2).sum()/imp.mean()
    grad, = torch.autograd.grad(loss,x)
    torch.testing.assert_close(mass*x-target,grad)

args = [.3,[.2,.3,.4],.75]
for i,ablation in enumerate(("DE","DI","DH")):
    modified = args.copy()
    modified[i] = [.9,[1.,1.,1.],.1][i]
    assert policy(ablation,*args)==policy(ablation,*modified)
    assert policy("DA",*args)!=policy("DA",*modified)
print("Dati, conflitto, ablazioni e gradienti verificati",flush=True)
for g in ("D111","Dwww","D1ww","FG","F1w"):
    new,old = run(1401,51,g),previous(1401,51,g)
    for row in new["rows"]:
        row.pop("gains")
    assert new==old,g
    print("Replicato",g,flush=True)
