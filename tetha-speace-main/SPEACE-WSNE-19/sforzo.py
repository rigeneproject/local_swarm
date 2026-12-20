"""FG di WSNE-10 con controllo prima di ciascuna finestra E2."""
import sys
from pathlib import Path
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"SPEACE-WSNE-18"))
from esperimento18 import Adaptive, examples
import esperimento10 as lab
from esperimento10 import flat,errors,regulate,SIZES,store,update_map


def controls(rng,k,inverted=False):
    data = examples(torch.rand(192,2,generator=rng),k)
    if inverted:
        data[:,7] = 1-data[:,7]
    return data.reshape(3,64,8)


def recovery(bank,k,batch,idx,checks,mode,test=None):
    known = k in bank.seen
    row = bank.start(k,batch[:16])
    if test is not None:
        row["before"] = bank.read(k,test)
    eligible = known and (row["signal"]>.08 or (row["changed"] and not row["created"]))
    row["eligible"] = eligible
    row.update(bank.model.train_budget(k,batch,idx,mode if eligible else "FULL",
                                       checks,min(row["scores"])))
    bank.finish(k,batch,row)
    return row


class Effort(Adaptive):
    def train_budget(self,k,batch,idx,mode,checks,support_mse):
        row = self.begin(k,batch)
        net = self.net
        params = list(net.parameters())
        opt = torch.optim.Adam(params,lr=.01)
        others = sorted(set(self.memory)-{k})
        row.update(active=others,events=[],protected=sorted(self.maps))
        if others:
            banks = [torch.stack([self.memory[j]["banks"][a] for j in others]) for a in range(3)]
            probe = torch.stack([self.memory[j]["probe"] for j in others])
            ref = torch.stack([self.memory[j]["ref"] for j in others])
        use_si = self.strategy!="B"
        if use_si:
            start = flat(params)
            path = torch.zeros_like(start)
        terms = self.terms()
        sizes = [p.numel() for p in params]
        used = 0
        row["checks"] = []
        for h in range(3):
            if mode=="SIMPLE" and h==0 and support_mse<=.05:
                break
            if mode=="AUTO":
                z = errors(net,checks[h])
                avg,se = float(z.mean()),float(z.std())/8
                row["checks"].append([avg,se])
                if avg+2*se<=.01:
                    break
            used += 8
            current = batch[idx[h*8:h*8+8]]
            if others:
                d = float(((errors(net,probe).mean(1)-ref).max()/.05).clamp(0,1))
                fire,record = self.gate.step(d)
                cos = lab.alignment(net,probe,banks) if fire else None
                q,self.offset = regulate(self.genome,self.offset,d,cos)
                rg = torch.Generator().manual_seed(self.seed*1000+self.visit*3+h)
                t = torch.randint(len(others),(8,32),generator=rg)
                u = torch.rand(8,32,generator=rg)
                pos = 0
                for a,n in enumerate(q):
                    sl = slice(pos,pos+n)
                    current[:,96+pos:96+pos+n] = banks[a][t[:,sl],(u[:,sl]*SIZES[a]).long()]
                    pos += n
                row["events"].append(record+q)
                assert set(current[:,96:,2:7].argmax(2).unique().tolist())<=set(others)
            for data in current:
                opt.zero_grad(set_to_none=True)
                losses = (net(data[:,:7]).squeeze(1)-data[:,7]).square()
                if use_si:
                    before = flat(params)
                    grad = flat(torch.autograd.grad(losses[:96].mean(),params,retain_graph=True)) if others else None
                losses.mean().backward()
                if use_si and grad is None:
                    grad = flat(p.grad for p in params)
                if terms is not None:
                    penalty = terms[0]*before-terms[1]
                    for p,z in zip(params,penalty.split(sizes)):
                        p.grad.add_(z.view_as(p))
                opt.step()
                if use_si:
                    path -= grad*(flat(params)-before)
            if h==0:
                row["train8"] = float(errors(net,batch).mean())
        mse = errors(net,batch).mean().item()
        self.last[k] = mse
        self.streak[k] = self.streak[k]+1 if mse<=self.tau else 0
        row["streak"] = self.streak[k]
        save = used>0 and use_si and self.streak[k]>=self.n
        if save:
            w = flat(params)
            imp = path.relu()/((w-start).square()+.001)
            if self.protection in ("L","R"):
                with torch.no_grad():
                    dominant = int(net.route(batch[:,:7]).mean(0).argmax())
                    mask = net.local_mask(dominant)
                    row["selected"] = dominant
                    row["fraction"] = (imp@mask/imp.sum()).item()
                    imp = imp*mask
            assert imp.mean()>0
            self.maps[k] = update_map(self.maps.get(k),imp/imp.mean(),w)
            if self.rule=="R":
                self.snap[k] = {n:p.detach().clone() for n,p in net.named_parameters()}
        rg = torch.Generator().manual_seed(90000+self.seed*100+self.visit)
        self.memory[k] = store(net,batch,self.memory.get(k),rg)
        self.visit += 1
        row.update(train_after=mse,save=save,maps=sorted(self.maps),
                   mass={a:float(v[0].mean()) for a,v in self.maps.items()})
        row.setdefault('train8',mse)
        row['steps'] = used
        return row
