"""Verifica di regressione, attenuazione e ripristino senza ricaricare la rete."""
import numpy as np
import torch
from esperimento09 import Mature, SEEDS, stream, evaluation, run, flat
import esperimento08 as old

for seed in SEEDS:
    points = set()
    for test in evaluation(seed):
        points.update(map(tuple,test[0,:,:2].tolist()))
    visits = 0
    for c,k,batch,idx,last in stream(seed):
        visits += 1
        assert points.isdisjoint(map(tuple,batch[:,:2].tolist()))
        assert (batch[:,k+2]==1).all()
        u,v = batch[:,:2].numpy().T
        y = [(u+v)/2,u*v,np.hypot(u,v)/np.sqrt(2),np.abs(u-v),np.sin(np.pi*u*v)][k]
        if (k==1 and c in range(5,13)) or (k==2 and c in range(6,10)):
            y = 1-y
        np.testing.assert_allclose(batch[:,7],y,atol=1e-6)
    assert visits==54

for key,prior in (("B","B"),("M1-K","G"),("M1-D","A")):
    a = old.run(1101,51,"variabile","E2",prior)
    b = run(1101,51,key)
    assert a["cycles"]==b["cycles"] and a["external"]==b["external"]
    assert [r["events"] for r in a["rows"]]==[r["events"] for r in b["rows"]]
print("Replicate le tre configurazioni di riferimento di WSNE-08.")

for rule in ("P","R"):
    model = Mature(42,[0]*6,"M2-"+rule)
    w = flat(model.net.parameters())
    pair = (torch.ones_like(w)*3,w)
    model.last[0] = .01
    model.maps[0] = pair
    data = torch.zeros(512,8)
    data[:,2] = 1
    with torch.no_grad():
        data[:,7] = model.net(data[:,:7])[:,0]
        if rule=="R":
            model.snap[0] = {n:p.detach().clone() for n,p in model.net.named_parameters()}
        model.net.critic.bias.add_(1)
    before = flat(model.net.parameters())
    assert model.begin(0,data)["release"]
    assert not model.maps
    if rule=="R":
        assert model.begin(0,data)["restore"]
        assert model.maps[0] is pair and not model.shadow
        assert torch.equal(before,flat(model.net.parameters()))
    else:
        for i in range(1,5):
            if i>1:
                model.begin(0,data)
            m,b = model.terms()
            torch.testing.assert_close(m,torch.full_like(w,.1*.5**i))
            torch.testing.assert_close(b,m*w)
        model.begin(0,data)
        assert not model.shadow and model.terms() is None
print("Verificati campioni, dimezzamenti, scadenza, ripristino e invarianza dei pesi.")
