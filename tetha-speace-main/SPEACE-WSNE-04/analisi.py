"""Verifica della selezione e analisi appaiata WSNE-04."""
import json
from pathlib import Path
import numpy as np
from esperimento import GROUPS, TEST, counts, metrics


def load(name):
    return [json.loads(line) for line in Path(name + ".jsonl").read_text().splitlines()]


dev = load("sviluppo")
policy = json.loads(Path("politiche.json").read_text())
assert len(dev) == 48
for g in "SEQ":
    rows = [r for r in dev if r["group"] == g]
    assert [r["candidate"] for r in rows] == list(range(16))
    for r in rows:
        assert len(r["metrics"]) == 5
        assert np.isclose(r["J"], np.mean([x["J"] for x in r["metrics"]]))
    best = min(rows, key=lambda x:x["J"])
    assert all(best[k] == policy[g][k] for k in ("candidate","genome","J"))
assert all(dev[i]["metrics"] == dev[i+16]["metrics"] for i in range(16,20))

raw = load("conferma")
runs = {(r["seed"],r["group"]): r for r in raw}
assert len(raw) == len(runs) == 80
values = {}
for s in TEST:
    for g in GROUPS:
        run = runs[s,g]
        base = runs[s,"A"]
        blocks = run["blocks"]
        assert run["initial"] == base["initial"] and blocks[0]["end"] == base["blocks"][0]["end"]
        assert len(blocks) == 15
        windows = []
        prev = run["initial"]
        forget = [[] for _ in range(5)]
        for i,b in enumerate(blocks):
            k = b["task"]
            assert k == (s-1+(-i if s>=506 else i))%5 and b["before"] == prev[k]
            assert len(b["windows"]) == 4 and len(b["end"]) == 10
            assert b["history"] == base["blocks"][i]["history"]
            assert sum(b["history"]) == 128 and not any(b["history"][i//5+1:])
            if i>=5:
                forget[k].append(prev[k]-blocks[i-5]["end"][k])
            prev = b["end"]
            for d,*q in b["windows"]:
                assert 0 <= d <= 1 and min(q) >= 0
                if i == 0 or g=="A":
                    assert sum(q)==0
                else:
                    assert sum(q)==32 and q==counts(g,policy.get(g,{}).get("genome"),d)
                if i:
                    windows.append(q)
        x = metrics(blocks)
        assert x == run["metrics"]
        assert np.isclose(x["oblio"],np.mean(forget))
        assert np.isclose(x["J"],np.mean(prev[:5])+np.mean(prev[5:])/5+max(0,np.mean(forget)))
        x.update(zip("RCH",np.mean(windows,axis=0)))
        x["mix"] = len(set(map(tuple,windows)))
        for c in range(3):
            x[f"ciclo{c+1}"] = np.mean(blocks[c*5+4]["end"][:5])
        for k in range(5):
            x[f"ID{k}"],x[f"OOD{k}"],x[f"oblio{k}"] = prev[k],prev[k+5],np.mean(forget[k])
        values[s,g] = x

boot = np.random.default_rng(2026).integers(0,10,(10000,10))


def stats(a):
    assert np.isfinite(a).all()
    lo,hi = np.quantile(a[boot].mean(1),[.025,.975])
    return dict(mean=float(a.mean()), low=float(lo), high=float(hi), paired=a.tolist())


v = {g:{k:np.array([values[s,g][k] for s in TEST]) for k in values[501,g]} for g in GROUPS}
data = {g:{k:stats(a) for k,a in val.items()} for g,val in v.items()}
lines = ["# WSNE-04 · Risultati sui dieci semi di conferma", "",
         "Medie sui semi. Valori più bassi sono migliori per J, MSE e oblio. "
         "Ogni intervallo è descrittivo, al 95%, con ricampionamento appaiato.", ""]


def table(title, header, rows):
    lines.extend(["## "+title,"","| "+" | ".join(header)+" |","|"+"---|"*len(header)])
    for row in rows:
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")


def show(title, keys, fmt=".5f"):
    table(title,["Gruppo"]+keys,[[g]+[format(v[g][k].mean(),fmt) for k in keys] for g in GROUPS])


show("Punteggio e componenti",["J","ID","OOD","oblio"])
show("ID dopo i cicli e durante i ritorni",["ciclo1","ciclo2","ciclo3","prima","ritorno","passo8","passo32"])
show("Esempi medi per lotto e numero medio di miscele distinte per traiettoria",["R","C","H","mix"],".2f")
checks = []
for g in GROUPS:
    x = {k:a.mean() for k,a in v[g].items()}
    gain = 1-x["passo32"]/x["ritorno"]
    checks.append([g,f"{gain:.1%}"]+["sì" if b else "no" for b in
                  (gain>=.25,x["oblio"]<=.01 and x["prima"]<=.05,x["ID"]<=.03,x["OOD"]<=.15)])
table("Soglie",["Gruppo","Calo ai ritorni","Recupero","Conservazione","ID","OOD"],checks)
contrasts, rows = {}, []
for a,b in ("ER","EU","ES","EQ","EH","EC","HR","CR","UR","SR","RA"):
    diff = {k:stats(v[a][k]-v[b][k]) for k in ("J","ID","OOD","oblio")}
    gain = 1-v[a]["J"].mean()/v[b]["J"].mean()
    wins = int(sum(v[a]["J"]<v[b]["J"]))
    contrasts[a+b] = dict(diff=diff, reduction=gain, wins=wins, passed=bool(gain>=.05 and wins>=7))
    j = diff["J"]
    rows.append([a+"−"+b,f"{gain:.1%}",wins,f"{j['mean']:.5f} [{j['low']:.5f}, {j['high']:.5f}]"]+
                [f"{diff[k]['mean']:.5f}" for k in ("ID","OOD","oblio")])
table("Contrasti appaiati",["Gruppi","Riduzione J","Vittorie su 10","Δ J","Δ ID","Δ OOD","Δ oblio"],rows)
for key in ("ID","OOD","oblio"):
    table(key+" per funzione",["Gruppo","Somma","Prodotto","Media quadratica","Differenza","Seno"],
          [[g]+[f"{v[g][key+str(k)].mean():.5f}" for k in range(5)] for g in GROUPS])
table("Sviluppo e conferma",["Gruppo","Candidato","J sviluppo","J conferma","R/C/H con d=0","R/C/H con d=1"],
      [[g,p["candidate"],f'{p["J"]:.5f}',f'{v[g]["J"].mean():.5f}']+
       ["/".join(map(str,counts(g,p["genome"],d))) for d in (0,1)] for g,p in policy.items()])
table("J per seme",["Gruppo"]+list(map(str,TEST)),[[g]+[f"{a:.5f}" for a in v[g]["J"]] for g in GROUPS])
Path("misure.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
Path("statistiche.json").write_text(json.dumps(dict(metrics=data,contrasts=contrasts),indent=2,
                                   allow_nan=False)+"\n",newline="\n")
print("Verificati 48 candidati e 80 traiettorie. Criterio primario:",all(contrasts[k]["passed"] for k in ("ER","EU","ES","EQ")))
