"""Prova indipendente su GPU del rifiuto forzato rispetto alla visita SEL."""
from copy import deepcopy
import json
from unittest.mock import patch
import torch
import esperimento23 as exp


def result(bank,k,batch,idx,check,diagnosis):
    bank = deepcopy(bank)
    record = bank.start(k,batch[:16])
    bank.model.anchors.pop(k,None)
    if diagnosis:
        record.update(candidate=True)
        with patch.object(exp,"decide",return_value="SEL"):
            bank.model = exp.intervene("REV",bank.model,k,batch,idx,check,True,record,
                                       {"effective":.6},.56,999999)
        assert record["experiment"]["verified"] and record["action"]=="SEL"
    else:
        record.update(bank.model.train_budget(k,batch,idx,"AUTO",check.cuda(),min(record["scores"])))
    bank.finish(k,batch,record)
    return bank,record


if __name__=="__main__":
    seed = 2670
    genome = json.loads((exp.BASE/"politiche.json").read_text())["51"]["genome"]
    bank = exp.Controller(exp.Preventive(seed,genome,"FG"),"CAL24")
    bank.trust = exp.Arbitration()
    exp.hw.lab.alignment = exp.hw.alignment
    exp.hw.move(bank)
    gen = torch.Generator().manual_seed(91372)
    for c,k,batch,idx,tasks in exp.stream(seed,"STR"):
        batch = batch.cuda()
        if c==4 and k==3:
            break
        row = bank.start(k,batch[:16])
        row.update(bank.model.train_budget(k,batch,idx,"FULL",None,min(row["scores"])))
        bank.finish(k,batch,row)
        if c==3 and k==4:
            bank.model.protect(k,batch)
        if k==tasks[-1]:
            bank.close_cycle()
    assert c==4 and bank.model.maps and bank.model.anchors
    check = exp.controls(gen,k)
    for force_window in (False,True):
        if force_window:
            # Controllo sintetico per esercitare anche il percorso con passi Adam.
            check[0,:,7] += 1
        ref,a = result(bank,k,batch,idx,check,False)
        trial,b = result(bank,k,batch,idx,check,True)
        assert a["steps"]==b["steps"]
        assert a["steps"]>=8 if force_window else a["steps"]<24
        # strength è telemetria di torch.bincount su CUDA, mai letta per gli aggiornamenti.
        def persistent(state):
            item = vars(state).copy()
            item["model"] = {k:v for k,v in vars(state.model).items() if k!="strength"}
            return item
        err = max(abs(x-y) for x,y in zip(ref.model.strength,trial.model.strength))
        assert err<=1e-6
        assert exp.same(persistent(ref),persistent(trial))
        assert all(exp.same(v,b[key]) for key,v in a.items())
        trial.model.memory[k]["probe"][0,0] += .125
        assert not exp.same(persistent(ref),persistent(trial))
        print("Stato operativo identico dopo rifiuto. Passi",a["steps"],"scarto telemetria",err)
