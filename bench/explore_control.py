"""F2-14: controllo casuale a pari costo per le prove in differita (F2-09). Simulazione, nessun modello usato.

Domanda: a pari numero di prove, scegliere le prove con la regola VOI di F2-09 porta a scelte finali migliori
che assegnare le stesse prove a caso fra le coppie area-modello candidate?

E' un calcolo di progetto, non un esperimento: le qualita' vere delle coppie sono ipotesi scritte qui sotto,
prima di eseguire. Tre scenari, ciascuno con 2 e con 3 modelli candidati:
  misurato     - l'alternativa e' peggiore in ogni area (ordine di grandezza degli esiti F2-09 e p01);
  nascosto     - in un'area l'alternativa e' migliore del modello in uso (il caso in cui esplorare serve);
  tutti_uguali - nessuna differenza: controllo nullo, nessuna regola puo' guadagnare.
Per ogni replica: 9 esiti reali per il modello in uso in ogni area (come oggi), poi fino a MAX_PROVE prove.
  VOI  = core.explore.decide, stessa scelta di bench/explore.py (meno esiti, poi VOI piu' alto); si ferma da
         sola quando nessuna coppia ha VOI > costo;
  CASO = lo stesso numero di prove usato da VOI in quella replica, su coppie candidate estratte a caso.
Scelta finale per area: il modello con la stima ridge piu' alta fra quelli provati nell'area.
Misure: qualita' vera media delle scelte finali, quota di aree con la scelta migliore, prove usate.
Regola di lettura fissata prima: una differenza VOI - CASO conta se supera 3 errori standard ed e' almeno 0,02.

Verifica dell'arresto (I-37). F2-14 ha mostrato che la regola VOI usava sempre tutte le prove permesse.
--regola vecchia carica la regola com'era registrata per p02 (archive/protocolli/p02_cpm01_contro_caso/sorgenti),
--regola nuova usa swarm/core/explore.py. --tetto 0 toglie il tetto totale: resta il tetto per coppia (120 prove),
che serve solo a riconoscere una regola che non si ferma.
Regole di lettura fissate prima di eseguire la regola nuova (gli scenari sono quelli di F2-14, gia' visti):
  1. si ferma da sola  = in ogni scenario le repliche che arrivano al tetto per coppia sono al massimo l'1%;
  2. non peggiora      = in ogni scenario la qualita' finale della regola nuova e' almeno quella della vecchia
                         (18 prove, come in F2-14) meno 0,02; migliora = la supera di 0,02 e di 3 errori standard;
  3. contro il caso    = come sopra (3 errori standard e almeno 0,02), a pari numero di prove.

Uso: python bench\\explore_control.py [--scenario nome] [--repliche N] [--regola nuova|vecchia] [--tetto N]
(risultati in bench/results/)
"""
import argparse
import importlib.util
import json
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from core import explore  # noqa: E402

AREAS = ["Esecutivo", "Esecuzione", "Cervelletto"]
INCUMBENT = {"Esecutivo": "qwen", "Esecuzione": "qwen", "Cervelletto": "glm"}
REF = {"Esecutivo": 22.0, "Esecuzione": 140.0, "Cervelletto": 63.0}      # secondi di riferimento (F2-10)
TRIAL = {"Esecuzione": 160.0, "Cervelletto": 83.0, "Esecutivo": 202.0}   # come in bench/explore.py, cambio 20 s
REAL_OUTCOMES, MAX_PROVE, SEED = 9, 18, 20261219
MAX_COPPIA = 120     # tetto per coppia: sopra il caso peggiore stimato della regola nuova (scarto zero: circa 105 prove)
OUT = ROOT / "bench" / "results" / "f2_14_voi_contro_caso.jsonl"
PRIMA_DI_I37 = ROOT / "archive" / "protocolli" / "p02_cpm01_contro_caso" / "sorgenti" / "swarm" / "core" / "explore.py"


def regola(nome):
    """Modulo con decide() e Ridge: quello attuale o quello registrato per p02 (prima di I-37)."""
    if nome == "nuova":
        return explore
    spec = importlib.util.spec_from_file_location("explore_prima_di_i37", PRIMA_DI_I37)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

# qualita' vera per (modello, area); "terzo" c'e' solo nella variante a 3 modelli
SCENARI = {
    "misurato": {("qwen", "Esecutivo"): 0.9, ("qwen", "Esecuzione"): 0.9, ("qwen", "Cervelletto"): 0.85,
                 ("glm", "Esecutivo"): 0.35, ("glm", "Esecuzione"): 0.55, ("glm", "Cervelletto"): 0.9,
                 ("terzo", "Esecutivo"): 0.6, ("terzo", "Esecuzione"): 0.5, ("terzo", "Cervelletto"): 0.7},
    "nascosto": {("qwen", "Esecutivo"): 0.75, ("qwen", "Esecuzione"): 0.8, ("qwen", "Cervelletto"): 0.95,
                 ("glm", "Esecutivo"): 0.45, ("glm", "Esecuzione"): 0.55, ("glm", "Cervelletto"): 0.7,
                 ("terzo", "Esecutivo"): 0.95, ("terzo", "Esecuzione"): 0.6, ("terzo", "Cervelletto"): 0.6},
    "tutti_uguali": {(m, a): 0.7 for m in ("qwen", "glm", "terzo") for a in AREAS},
}


def final_quality(rows, models, truth, mod):
    fit = mod.Ridge(rows, models, AREAS)
    tried = {(m, a) for m, a, _ in rows}
    q, best = [], 0
    for a in AREAS:
        cands = [m for m in models if (m, a) in tried]
        pick = max(cands, key=lambda m: (fit.predict(m, a)[0], m == INCUMBENT[a]))
        q.append(truth[(pick, a)])
        best += truth[(pick, a)] >= max(truth[(m, a)] for m in models) - 1e-9
    return statistics.fmean(q), best / len(AREAS)


def one(truth, models, rnd, mod, tetto):
    start = [(INCUMBENT[a], a, 1.0 if rnd.random() < truth[(INCUMBENT[a], a)] else 0.0)
             for a in AREAS for _ in range(REAL_OUTCOMES)]
    pairs = [(m, a) for a in AREAS for m in models if m != INCUMBENT[a]]

    def draw(m, a):
        return m, a, 1.0 if rnd.random() < truth[(m, a)] else 0.0

    rows = list(start)
    used, per, al_tetto = 0, {}, False
    while not tetto or used < tetto:
        todo = [d for d in mod.decide(rows, models, AREAS, REF, TRIAL, None, INCUMBENT) if d["explore"]]
        fermi = [d for d in todo if per.get((d["model"], d["area"]), 0) >= MAX_COPPIA]
        al_tetto = al_tetto or bool(fermi)
        todo = [d for d in todo if d not in fermi]
        if not todo:
            break
        d = min(todo, key=lambda x: (x["n"], -x["voi"]))
        rows.append(draw(d["model"], d["area"]))
        per[(d["model"], d["area"])] = per.get((d["model"], d["area"]), 0) + 1
        used += 1
    else:
        al_tetto = True     # finite le prove permesse senza che la regola si fermasse
    voi = final_quality(rows, models, truth, mod)
    caso = final_quality(start + [draw(*rnd.choice(pairs)) for _ in range(used)], models, truth, mod)
    return used, voi, caso, al_tetto


def run(name, n_models, reps, nome_regola="nuova", tetto=MAX_PROVE):
    truth = SCENARI[name]
    models = ["qwen", "glm", "terzo"][:n_models]
    mod = regola(nome_regola)
    rnd = random.Random(f"{SEED}:{name}:{n_models}")
    t0 = time.time()
    res = [one(truth, models, rnd, mod, tetto) for _ in range(reps)]
    dq = [v[0] - c[0] for _, v, c, _ in res]
    se = statistics.stdev(dq) / len(dq) ** 0.5
    diff = statistics.fmean(dq)
    prove = sorted(u for u, _, _, _ in res)
    qv = [v[0] for _, v, _, _ in res]
    out = {"scenario": name, "modelli": n_models, "repliche": reps, "regola": nome_regola,
           "tetto": tetto or None, "tetto_coppia": MAX_COPPIA,
           "prove_medie": round(statistics.fmean(prove), 2),
           "prove_mediana": prove[len(prove) // 2], "prove_p90": prove[int(len(prove) * 0.9)], "prove_max": prove[-1],
           "al_tetto": round(statistics.fmean(1.0 if t else 0.0 for _, _, _, t in res), 4),
           "qualita_in_uso": round(statistics.fmean(truth[(INCUMBENT[a], a)] for a in AREAS), 4),
           "qualita_massima": round(statistics.fmean(max(truth[(m, a)] for m in models) for a in AREAS), 4),
           "qualita_voi": round(statistics.fmean(qv), 4),
           "es_qualita_voi": round(statistics.stdev(qv) / len(qv) ** 0.5, 4),
           "qualita_caso": round(statistics.fmean(c[0] for _, _, c, _ in res), 4),
           "scelta_migliore_voi": round(statistics.fmean(v[1] for _, v, _, _ in res), 3),
           "scelta_migliore_caso": round(statistics.fmean(c[1] for _, _, c, _ in res), 3),
           "diff": round(diff, 4), "errore_standard": round(se, 4),
           "conta": bool(abs(diff) > 3 * se and abs(diff) >= 0.02), "secondi": round(time.time() - t0, 1),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False) + "\n")
    print(json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default=",".join(SCENARI))
    ap.add_argument("--modelli", default="2,3")
    ap.add_argument("--repliche", type=int, default=600)
    ap.add_argument("--out", default=None, help="file dei risultati (per prove di durata)")
    ap.add_argument("--regola", choices=["nuova", "vecchia"], default="nuova")
    ap.add_argument("--tetto", type=int, default=MAX_PROVE, help="prove totali permesse; 0 = solo il tetto per coppia")
    a = ap.parse_args()
    if a.out:
        OUT = Path(a.out)
    for s in a.scenario.split(","):
        for k in a.modelli.split(","):
            run(s, int(k), a.repliche, a.regola, a.tetto)
