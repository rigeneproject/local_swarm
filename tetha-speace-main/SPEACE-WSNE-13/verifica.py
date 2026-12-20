"""Controlli sui campioni, sui gradienti SI e sui riferimenti storici."""
import torch
import numpy as np
from esperimento13 import SEEDS, stream, evaluation, Reconsolidation, factor, run
from esperimento12 import run as previous
for s in SEEDS:
    points = set()
    assert [k for c,k,*_ in stream(s) if c==1]==[(s-1+i*(1 if s<=1605 else -1))%5 for i in range(5)]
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



def decision(g,age=1,prev=None,locked=False,mse=.02,ref=.01,h=.5,i=.5):
    return factor(g,age,prev,locked,mse,ref,h,i)

assert decision("RI")==1
assert [decision("RP",a) for a in range(1,5)]==[1/3,2/3,1,1]
assert decision("RD")==0 and decision("RD",2,.021)==1
assert decision("RD",2,.04)==0 and decision("RD",3,.1,True)==1
assert decision("RA",mse=.2,i=1)==1 and abs(decision("RA")-.52)<1e-6
torch.manual_seed(51)
lab = Reconsolidation(1601,[0],"RA")
n = lab.blocks.numel()
lab.maps[0] = (torch.rand(n),torch.randn(n))
lab.pending = {j:dict(pair=(torch.rand(n),torch.randn(n))) for j in (1,2)}
for ordinary in (True,False):
    if not ordinary:
        lab.maps.clear()
    lab.weights = {1:.3,2:.9}
    mass,target = lab.terms()
    x = torch.randn(n,requires_grad=True)
    loss = 0.
    if ordinary:
        imp,w = lab.maps[0]
        loss = .05*(lab.gain*imp*(x-w)**2).sum()/imp.mean()
    for j,q in lab.weights.items():
        imp,w = lab.pending[j]["pair"]
        loss += .01*q*(imp*(x-w)**2).sum()
    grad, = torch.autograd.grad(loss,x)
    torch.testing.assert_close(mass*x-target,grad)
print("Dati, calendario, quattro regole e gradienti SI verificati",flush=True)
for g in ("DA","FG"):
    new,old = run(1501,51,g),previous(1501,51,g)
    for row in new["rows"]:
        assert not row.pop("created") and not row.pop("bridges")
    assert new==old,g
    print("Replicato",g,flush=True)
