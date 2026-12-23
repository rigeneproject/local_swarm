"""Il sonno: propone una modifica alla volta al fenotipo, la prova sulle sentinelle e la tiene solo se passa la soglia.

Prepara anche i dati per l'addestramento LoRA: le soluzioni verificate del modello esperto diventano lezioni per
quello rapido, cosi' il lavoro si sposta dal modello costoso a quello economico."""
from __future__ import annotations

import copy
import json
import random

from .compiti import crea
from .organismo import SISTEMA, domanda


def mutazioni(fen: dict, episodi: list[dict]) -> list[tuple[str, dict]]:
    """Proposte ordinate, ognuna diversa dal fenotipo attuale. Le famiglie silenziate vengono solo dall'esperienza."""
    out = []

    def p(nome, **camb):
        n = copy.deepcopy(fen)
        for k, v in camb.items():
            n[k] = n[k] | v if isinstance(v, dict) and k != "silenziati" else v
        if n != fen:
            out.append((nome, n))
    per_fam: dict[str, list[bool]] = {}
    for e in episodi:
        per_fam.setdefault(e["famiglia"], []).append(any(t["livello"] == "rapido" and t["nascosti_ok"] for t in e["tentativi"]))
    muti = {f: ["rapido"] for f, v in sorted(per_fam.items()) if len(v) >= 3 and not any(v)}
    p("un esempio simile dalla memoria", esempi=1)
    p("due esempi simili dalla memoria", esempi=2)
    p("modello rapido silenziato dove non riesce mai", silenziati=muti)
    p("un secondo tentativo del rapido con l'errore", tentativi={"rapido": 2})
    p("un secondo tentativo dell'esperto con l'errore", tentativi={"esperto": 2})
    p("ragionamento breve del rapido", pensiero={"rapido": 250})
    p("ragionamento lungo del rapido", pensiero={"rapido": 1500})
    return out


def confronto(prima: dict, dopo: dict, giri: int = 20000) -> dict:
    """Confronto a coppie per compito (media delle ripetizioni): differenza di quota risolta e p a una coda per scambio di segno."""
    def quote(r):
        d: dict[str, list[bool]] = {}
        for e in r["esiti"]:
            d.setdefault(e["id"].split("#")[0], []).append(e["risolto"])
        return {k: sum(v) / len(v) for k, v in d.items()}
    a, b = quote(prima), quote(dopo)
    if a.keys() != b.keys():
        raise ValueError("i due lotti hanno compiti diversi")
    d = [b[k] - a[k] for k in a]
    oss, r, non_nulle = sum(d), random.Random(0), [x for x in d if x]
    alti = sum(sum(x if r.random() < 0.5 else -x for x in non_nulle) >= oss - 1e-9 for _ in range(giri))
    ea, eb = prima["misure"]["energia_netta_j"], dopo["misure"]["energia_netta_j"]
    return {"differenza": round(oss / len(d), 3), "p": round((alti + 1) / (giri + 1), 4), "energia": round(eb / ea - 1, 3) if ea and eb is not None else None}


def accetta(prima: dict, dopo: dict, soglie: dict) -> tuple[bool, str]:
    """Passa chi risolve di piu' in modo credibile, oppure chi risolve almeno altrettanto con meno energia."""
    c = confronto(prima, dopo)
    testo = f"risolti {100 * c['differenza']:+.1f} punti (p {c['p']:.3f}), energia {100 * (c['energia'] or 0):+.0f}%"
    meglio = c["differenza"] >= soglie["guadagno_min"] and c["p"] <= soglie["p_max"]
    economico = c["differenza"] >= 0 and c["energia"] is not None and c["energia"] <= -soglie["guadagno_min_energia"]
    return meglio or economico, testo


def dati_lora(episodi: list[dict], per: str = "rapido") -> tuple[list[dict], list[dict]]:
    """(esempi per l'addestramento, coppie sbagliato/giusto). Solo esperienza e solo codice che ha superato i test nascosti."""
    sft, coppie = [], []
    for e in episodi:
        fam, v = e["id"].rsplit("-", 1)
        c = crea(fam, int(v))
        if c.insieme != "esperienza" or not e["risolto"]:
            continue
        msg = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": domanda(c)}]
        giusto = f"```python\n{e['codice']}\n```"
        sft.append({"messages": msg + [{"role": "assistant", "content": giusto}], "origine": e["livello"], "id": e["id"]})
        coppie += [{"prompt": msg, "chosen": giusto, "rejected": f"```python\n{t['codice']}\n```", "id": e["id"]}
                   for t in e["tentativi"] if t["livello"] == per and not t["nascosti_ok"] and t["codice"].strip()]
    return sft, coppie


def dormi(org, sentinelle: list, base: dict | None = None) -> list[dict]:
    """Un ciclo: ogni proposta si confronta con il fenotipo in vigore in quel momento. Restituisce il diario."""
    soglie, diario, provate = org.genoma["sentinelle"], [], set()
    prima = base or org.lotto(sentinelle, titolo="Sentinelle: fenotipo in vigore")
    while True:
        nuove = [(n, f) for n, f in mutazioni(org.epi.fenotipo, org.epi.episodi) if n not in provate]
        if not nuove:
            break
        nome, fen = nuove[0]
        provate.add(nome)
        dopo = org.lotto(sentinelle, fen, titolo=f"Sentinelle: {nome}")
        ok, perche = accetta(prima, dopo, soglie)
        diario.append({"proposta": nome, "accettata": ok, "motivo": perche, "risolti": dopo["risolti"], "su": dopo["compiti"],
                       "energia_netta_j": dopo["misure"]["energia_netta_j"], "secondi": dopo["misure"]["secondi"]})
        org.evento("sonno", proposta=nome, accettata=ok, motivo=perche)
        if ok:
            org.epi.promuovi(fen, f"{nome}: {perche}", {"risolti": dopo["risolti"], "su": dopo["compiti"], **dopo["misure"]})
            prima = dopo
    return diario


def scrivi_dati(org) -> dict:
    d = org.radice / "epigenoma" / "dati_lora"
    d.mkdir(parents=True, exist_ok=True)
    sft, coppie = dati_lora(org.epi.episodi)
    for nome, righe in (("rapido_sft", sft), ("rapido_coppie", coppie)):
        (d / f"{nome}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in righe), "utf-8", newline="\n")
    return {"sft": len(sft), "coppie": len(coppie)}
