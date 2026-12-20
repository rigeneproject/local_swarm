"""Verifiche indipendenti di dati, instradamento, gradienti, maschere e repliche."""
import torch
import numpy as np
from esperimento10 import (Modular, alignment, SEEDS, stream, evaluation,
                           run, COUNTS, ablate, examples, flat)
from esperimento09 import run as previous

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

test = evaluation(1301)[0]
for kind in "IFUD":
    net = Modular(1301,kind)
    assert sum(p.numel() for p in net.parameters())==COUNTS[kind]
    x = test[:,:40,:7]
    outs = []
    for a in range(5):
        h = (x@net.input_w[a]+net.input_b[a]).tanh() if kind=="I" else net.core(x).tanh()
        hidden = (h@net.w[a]+net.b[a]).tanh()
        outs.append(hidden@net.out[a]+net.bias[a])
    parts = torch.stack(outs,-1)
    p = net.route(x)
    torch.testing.assert_close(p.sum(-1),torch.ones_like(p[...,0]))
    y = (p*parts).sum(-1)
    torch.testing.assert_close(net(x).squeeze(-1),y,atol=2e-6,rtol=1e-5)
    masks = torch.stack([net.local_mask(a) for a in range(5)])
    assert masks.sum(0).max()==1
    assert (masks.sum(1)==(937 if kind=="I" else 883)).all()
    for a in range(5):
        for (name,param),mask in zip(net.named_parameters(),masks[a].split([v.numel() for v in net.parameters()])):
            if name.startswith(("core.","router.")):
                assert not mask.any()
            else:
                assert mask.view_as(param)[a].all()
    chunks = [test[:4,:4],test[:4,4:10],test[:4,10:15],test[:4,15:20]]
    grads = []
    for batch in chunks:
        loss = (net(batch[:,:,:7])[:,:,0]-batch[:,:,7]).square().mean()
        grads.append(flat(torch.autograd.grad(loss,(net.out,net.bias))))
    expected = torch.nn.functional.cosine_similarity(torch.stack(grads[1:]),grads[0][None])
    np.testing.assert_allclose(alignment(net,chunks[0],chunks[1:]),expected.numpy(),atol=2e-6)
    if kind=="D":
        assert torch.autograd.grad(net(x).sum(),net.router.weight)[0].norm()>0
    probe = ablate(net,x,test[:,:40],4)
    for a in range(5):
        disabled = parts.clone()
        disabled[:,:,a] = 0
        err = ((disabled*p).sum(-1)-test[:,:40,7]).square().mean(1)
        np.testing.assert_allclose(err.detach().numpy(),np.array(probe["damage"])[:,a]+probe["base"],atol=2e-6)
    if kind in "IF":
        grad = flat(torch.autograd.grad(net(x[2]).sum(),tuple(net.parameters())))
        assert all((grad*masks[b]).norm()==0 for b in (0,1,3,4))
    if kind in "UD":
        ref = dict(Modular(1301,"F").named_parameters())
        for name,param in net.named_parameters():
            if name in ref:
                assert torch.equal(param,ref[name])
print("Verificati campioni, calcolo dei moduli, selettore, gradienti, ablazioni e maschere SI.")
for g,old in [("S0","B"),("SG","M3-D")]:
    a = run(1201,51,g)
    b = previous(1201,51,old)
    assert a["cycles"]==b["cycles"] and a["external"]==b["external"]
    assert [r["events"] for r in a["rows"]]==[r["events"] for r in b["rows"]]
print("Replicati S0 e SG contro WSNE-09.")
