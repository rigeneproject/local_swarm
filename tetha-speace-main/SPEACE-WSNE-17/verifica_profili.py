"""Audit dei contatori NVML e delle proposte locali, separato dal benchmark CPU."""
from pathlib import Path
import math
import json
from statistics import mean

records = [json.loads(line) for line in Path("blocchi.jsonl").read_text().splitlines()]
info = json.loads(Path("profili.json").read_text())
profiles = info["profiles"]
assert len(records)==70
assert {(r["task"],r["steps"],r["block"]) for r in records}=={
    (k,h,i) for k in range(5) for h in (8,24) for i in range(7)}
assert all(r["end_mJ"]>r["start_mJ"] and r["elapsed"]>0 and
           len(r["initial"])==len(r["final"])==12 for r in records)
assert all(a["end_mJ"]<=b["start_mJ"] for a,b in zip(records,records[1:]))
names = ("Somma","Prodotto","Media quadratica","Differenza","Seno")
lines = ["# CPM01 · Misure locali di riapprendimento", "",
         info["gpu"]+" · PyTorch "+info["torch"]+" · CUDA "+info["cuda"],"",
         "Le colonne riportano calibrazione / validazione. Ogni condizione usa 60 prove di calibrazione e 24 indipendenti di validazione. "
         "Il successo richiede MSE ≤ 0,05 su 1024 punti nuovi. L’asterisco segnala il profilo scelto dal confronto dei punteggi CPM01.","",
         "| Funzione | Passi | Durata media (ms) | Energia GPU media (J) | Successi | Picco allocato (MiB)¹ | R scelto |",
         "|---|---:|---:|---:|---:|---:|---:|"]
timing,energy,quality = [],[],[]
for k,item in profiles.items():
    ranking = {}
    for option in item["options"]:
        h = option["steps"]
        profile = option["profile"]
        validation = option["validation"]
        subset = [r for r in records if r["task"]==int(k) and r["steps"]==h]
        for is_train,stats in [(True,profile),(False,validation)]:
            rows = [r for r in subset if (r["block"]<5)==is_train]
            assert len(rows)==(5 if is_train else 2)
            assert math.isclose(stats["seconds"],mean(r["elapsed"] for r in rows)/12)
            assert math.isclose(stats["joules"],mean(r["end_mJ"]-r["start_mJ"] for r in rows)/12000)
            assert math.isclose(stats["quality"],mean(x<=.05 for r in rows for x in r["final"]))
        ranking[h] = profile["quality"]/(1+profile["seconds"]/30+profile["joules"]/3000)
        advice = option["advice"]
        assert advice["candidate"]=="RTX-local" and advice["mode"]=="adaptive"
        assert math.isclose(advice["ranking"][0]["score"],ranking[h])
        assert option["job"]["extra_mib"]==max(r["peak_bytes"] for r in subset if r["block"]<5)/2**20
        chosen = item["steps"]==h
        if chosen:
            assert item["profile"]==profile
        timing.append(abs(profile["seconds"]/validation["seconds"]-1))
        energy.append(abs(profile["joules"]/validation["joules"]-1))
        quality.append(abs(profile["quality"]-validation["quality"]))
        marker = " *" if chosen else ""
        index = f"{item['R']:.4f}" if chosen else "—"
        lines.append(f"| {names[int(k)]} | {h}{marker} | {1000*profile['seconds']:.2f} / {1000*validation['seconds']:.2f} "
                     f"| {profile['joules']:.3f} / {validation['joules']:.3f} | {profile['quality']:.1%} / {validation['quality']:.1%} "
                     f"| {option['job']['extra_mib']:.2f} | {index} |")
    assert item["steps"]==max(ranking,key=ranking.get)
    expected = (1-item["profile"]["quality"]+sum(item["profile"][m]/max(v["profile"][m] for v in profiles.values())
                                                  for m in ("seconds","joules")))/3
    assert math.isclose(expected,item["R"])
lines.extend(["","¹ Massimo di calibrazione per blocco di dodici modelli residenti. Il dato PyTorch esclude il contesto CUDA e la memoria riservata ma non allocata.","",
              f"Rispetto alla validazione, lo scarto assoluto medio sulle dieci configurazioni è pari a {mean(timing):.2%} per il tempo, "
              f"{mean(energy):.2%} per l’energia e {mean(quality)*100:.2f} punti percentuali per i successi.","",
              "Ogni replica parte da 48 passi sulla regola opposta. Si alternano i due versi. I due budget usano gli stessi semi "
              "in blocchi con ordine randomizzato. Cronometro monotono delimitato da sincronizzazioni CUDA e differenza del contatore "
              "cumulativo NVML in millijoule. Medie per replica ottenute dividendo i totali dei blocchi per dodici. "
              "Le finestre includono il consumo complessivo della GPU durante gli aggiornamenti, senza sottrazione del fondo. "
              "Sono esclusi preriscaldamento, costruzione dei dati, preaddestramento, trasferimento iniziale e valutazione. "
              "Le prove misurano il modello FG isolato con Adam, senza ripasso E2 o penalità SI. Non misurano il consumo del sistema completo.","",
              "Per ogni funzione il programma interroga CPM01 separatamente su due durate di addestramento sullo stesso dispositivo "
              "e seleziona il punteggio maggiore. Il confronto usa solo i cinque blocchi di calibrazione. "
              "R media quota di insuccessi, tempo e joule, normalizzando ciascuno degli ultimi due con il massimo scelto sulle cinque funzioni.","",
              "[Profili e risposte CPM01](profili.json) · [Contatori e risultati dei blocchi](blocchi.jsonl)",""])
Path("calibrazione.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")
