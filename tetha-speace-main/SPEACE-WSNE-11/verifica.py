"""Controlli sui campioni, sui gradienti SI e sui riferimenti storici."""
import torch
import numpy as np
from esperimento11 import SEEDS, stream, evaluation, Hierarchy, GROUPS, run
from esperimento10 import run as previous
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

for group in GROUPS:
    lab = Hierarchy(1401,None,group)
    assert lab.blocks.bincount().tolist()==[320,4415]+([40] if group.startswith("D") else [])
    assert lab.terms() is None
    size = lab.blocks.numel()
    lab.maps = {k:(torch.rand(size),torch.randn(size)) for k in range(3)}
    mass,anchor = lab.terms()
    code = group[1:] if group[1] not in "GL" else "111"
    params = dict(lab.net.named_parameters())
    scale = .1/sum(x for x,_ in lab.maps.values()).mean()
    offset = 0
    for name,p in params.items():
        i = 0 if "core" in name else 2 if "router" in name else 1
        factor = .1 if code[i]=="w" else float(code[i])
        sl = slice(offset,offset+p.numel())
        penalty = sum((x[sl]*(p.flatten()-w[sl]).square()).sum() for x,w in lab.maps.values())
        expected, = torch.autograd.grad(.5*scale*factor*penalty,p)
        torch.testing.assert_close(mass[sl]*p.flatten()-anchor[sl],expected.flatten())
        offset += p.numel()
print("Campioni e gradienti verificati per tutti i gruppi.",flush=True)
for new,old in [("D000","D0"),("D111","DG"),("DL","DL"),("FG","FG"),("FL","FL")]:
    a,b = run(1301,51,new),previous(1301,51,old)
    for field in ("cycles","external","probes"):
        assert a[field]==b[field],(new,field)
    print("Replicato",old,flush=True)
