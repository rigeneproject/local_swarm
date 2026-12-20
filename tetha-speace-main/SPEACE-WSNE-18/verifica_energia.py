"""Audit dei contatori, degli stati appaiati e dei pareri CPM01."""
import json
from pathlib import Path
import numpy as np

lines = ["# Recuperi completi FG sulla RTX 3060 Laptop","",
         "Tempi ed energia media per recupero. Ogni cella indica calibrazione / validazione "
         "con quattro blocchi da sei visite per la prima e due blocchi da sei per la seconda. "
         "Si eseguono sempre 24 aggiornamenti anche quando il richiamo è già accurato.",""]
for path,title in [("energia.json","Con simulazione CPU concorrente"),
                   ("isolata/energia.json","Con simulazione CPU conclusa")]:
    info = json.loads(Path(path).read_text())
    rows = info["blocks"]
    assert len(rows)==36 and len(info["profiles"])==6
    assert len(set((a["block"],a["task"],a["available"]) for a in rows))==36
    assert all(a["end_mJ"]<=b["start_mJ"] for a,b in zip(rows,rows[1:]))
    for r in rows:
        assert r["end_mJ"]>r["start_mJ"] and r["elapsed"]>0 and len(r["usage"])==6
        for u in r["usage"]:
            assert len(u["memory"])==3 and all(sum(q)==32 for q in u["memory"])
            assert abs(u["si"]-.1)<1e-5 and u["reuse"]==r["available"] and u["created"]!=u["reuse"]
    lines.extend(["## "+title,"","| Funzione | Copia | ms | J GPU | Successo | Impulsi E2 |",
                  "|---|---|---:|---:|---:|---:|"])
    for item in info["profiles"]:
        k,available = item["task"],item["available"]
        filtered = [a for a in rows if a["task"]==k and a["available"]==available]
        assert item["advice"]["candidate"]=="RTX-local"
        a,b = item["profile"],item["validation"]
        for prior,stats in [(True,a),(False,b)]:
            selected = [z for z in filtered if (z["block"]<4)==prior]
            assert len(selected)==(4 if prior else 2)
            np.testing.assert_allclose(stats["seconds"],np.mean([z["elapsed"]/6 for z in selected]))
            np.testing.assert_allclose(stats["joules"],np.mean([(z["end_mJ"]-z["start_mJ"])/6000 for z in selected]))
            np.testing.assert_allclose(stats["quality"],np.mean([u["error"]<=.05 for z in selected for u in z["usage"]]))
        score = a["quality"]/(1+a["seconds"]/30+a["joules"]/3000)
        np.testing.assert_allclose(item["advice"]["ranking"][0]["score"],score)
        fires = sum(u["fires"] for z in filtered for u in z["usage"])
        task = ["Somma","Prodotto","Media quadratica"][k]
        label = "disponibile" if available else "rimossa"
        lines.append(f"| {task} | {label} | {1000*a['seconds']:.2f} / {1000*b['seconds']:.2f} | "
                     f"{a['joules']:.3f} / {b['joules']:.3f} | {a['quality']:.1%} / {b['quality']:.1%} | {fires} |")
    lines.append("")
    for flag in (False,True):
        subset = [z for z in rows if z["available"]==flag]
        mean_s = np.mean([r["elapsed"] for r in subset])/6
        mean_j = np.mean([r["end_mJ"]-r["start_mJ"] for r in subset])/6000
        lines.append(("Con copia" if flag else "Senza copia")+f" su 108 visite si misurano {mean_s*1000:.2f} ms e {mean_j:.3f} J per visita.\n")
    def cost(i,flag):
        return np.mean([(r["end_mJ"]-r["start_mJ"])/6000 for r in rows
                        if r["block"]==i and r["available"]==flag])
    delta = np.array([cost(i,True)-cost(i,False) for i in range(6)])
    boot = np.random.default_rng(2026).integers(0,6,(10000,6))
    lo,hi = np.quantile(delta[boot].mean(1),[.025,.975])
    lines.append(f"Differenza con copia meno senza copia {delta.mean():+.4f} J "
                 f"[{lo:+.4f}, {hi:+.4f}]. Intervallo descrittivo al 95% da 10000 ricampionamenti "
                 "appaiati dei sei stati iniziali dopo la media sulle tre funzioni.\n")
    lines.append(f"[Dati e profili CPM01]({path})\n")
lines.extend(["Il contatore NVML misura l’intera GPU, incluso il fondo. Il cronometro include la parte host e le sincronizzazioni. "
              "Il valore SI registra la massa della penalità applicata. Gli impulsi sono attivazioni del regolatore E2, "
              "mentre il ripasso usa 32 esempi per passo in tutte le visite. I profili CPM01 sono consultivi e non modificano il benchmark.",""])
Path("calibrazione.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
