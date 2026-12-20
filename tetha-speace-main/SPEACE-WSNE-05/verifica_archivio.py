"""Verifica indipendente delle 20 posizioni per funzione e del campione storico."""
from esperimento import network, store
import torch

net = network(98)
for k in range(5):
    old = None
    ref = []
    for c in range(10):
        gen = torch.Generator().manual_seed(7000+100*k+c)
        data = torch.rand(512,8,generator=gen)
        # Etichette univoche per identificare gli esempi sopravvissuti.
        data[:,7] = torch.arange(512)+512*c
        actual = store(net,data,old,torch.Generator().manual_seed(100*k+c))
        rng = torch.Generator().manual_seed(100*k+c)
        order = torch.randperm(512,generator=rng)
        assert torch.equal(actual["probe"],data[order[:4]])
        recent, hard, hist = actual["banks"]
        assert torch.equal(recent,data[order[4:10]])
        pool = data[order[10:]]
        with torch.no_grad():
            mse = (net(pool[:,:7])[:,0]-pool[:,7])**2
        assert torch.equal(hard,pool[mse.argsort(descending=True)[:5]])
        keys = torch.rand(508,generator=rng,dtype=torch.float64)
        ref.extend(zip(keys.tolist(),data[order[4:],7].tolist()))
        assert hist[:,7].tolist()==[x for _,x in sorted(ref,reverse=True)[:5]]
        assert sum(len(a) for a in (actual["probe"],recent,hard,hist))==20
        assert set(actual["probe"][:,7].tolist()).isdisjoint(torch.cat(actual["banks"])[:,7].tolist())
        old = actual
print("Archivio verificato su cinque funzioni e dieci visite sintetiche.")
