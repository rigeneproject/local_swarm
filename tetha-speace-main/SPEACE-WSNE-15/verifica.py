"""Controlli sui campioni, sui gradienti SI e sui riferimenti storici."""
import torch
import numpy as np
from esperimento15 import SEEDS, stream, evaluation, Adaptive, Limited, exam, run
from esperimento14 import Archive, probes, run as previous

for s in SEEDS:
    points = set()
    assert [k for c,k,*_ in stream(s) if c==1]==[(s-1+i*(1 if s<=1805 else -1))%5 for i in range(5)]
    for test in evaluation(s):
        points.update(map(tuple,test[0,:,:2].tolist()))
    cal,episodes = probes(s)
    for k,b,support in episodes:
        coords = list(map(tuple,support[:,:2].tolist()))
        assert points.isdisjoint(coords)
        points.update(coords)
        u,v = support[:,:2].numpy().T
        y = u*v if k==1 else np.hypot(u,v)/np.sqrt(2)
        np.testing.assert_allclose(support[:,7],1-y if b else y,atol=1e-6)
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




model = Adaptive(1801,[0],"FG")
archive = Archive(model,"E")
_,k,data,_,_ = list(stream(1801))[1]
original = model.net(data[:,:7]).detach().flatten()
archive.route(k,data,1)
assert sum(t.numel() for t in archive.spare[k])==883
with torch.no_grad():
    model.net.bias[k].add_(.5)
for b in (1,0,1,0):
    archive.route(k,data,b)
    torch.testing.assert_close(model.net(data[:,:7]).flatten(),original+.5*b)
    torch.testing.assert_close(archive.outputs(k,data)[b],original+.5*b)
archive.group = "A16"
snapshot = [p.detach().clone() for p in model.net.parameters()]
spare = [p.clone() for p in archive.spare[k]]
exam(archive,1801,evaluation(1801))
assert all(torch.equal(x,y) for x,y in zip(snapshot,model.net.parameters()))
assert all(torch.equal(x,y) for x,y in zip(spare,archive.spare[k]))
assert archive.active==[0]*5 and set(archive.spare)=={k}
print("Campioni, scambi e congelamento verificati.",flush=True)

lab = Adaptive(1801,[0],"FG")
bank = Limited(lab,"F1")
assert sum(p.numel() for p in lab.net.parameters())==4735
_,j,other,_,_ = next(stream(1801))
for task,batch in ((k,data),(j,other)):
    with torch.no_grad():
        batch[:,7] = lab.net(batch[:,:7]).flatten()
        batch[:16,7] += .5
    lab.last[task] = .01
assert bank.start(k,data)["denied"]=="immature"
bank.mature[k] = bank.mature[j] = 2
assert bank.start(k,data)["created"]
assert bank.start(j,other)["denied"]=="full"
lab.memory[k] = dict(probe=data[-4:])
lab.maps[k] = (None,None)
row = dict(train_after=.01)
saved = bank.spare[k][-1]
saved.add_(.5)
bank.finish(k,data,row)
assert not row["fusion"]["accept"] and k in bank.spare
saved.sub_(.46)
bias = lab.net.bias[k].detach().clone()
bank.finish(k,data,row)
assert row["fusion"]["accept"] and not bank.spare and not lab.maps
torch.testing.assert_close(lab.net.bias[k],bias+.02)
assert bank.start(j,other)["created"]
print("Maturazione, limite, rifiuto, fusione e riutilizzo dello spazio verificati.",flush=True)
new,old = run(1701,51,"U5"),previous(1701,51,"A16")
for field in ("cycles","archive","exam"):
    assert new[field]==old[field]
for a,b in zip(new["rows"],old["rows"],strict=True):
    assert all(a[key]==value for key,value in b.items())
print("Replicato A16 sul seme 1701 con politica 51.")
