"""Indicatore di sviluppo del progetto DOT->AGI.

Legge parametri.json (definizioni, soglie, pesi: fissati prima delle misure) e misure.jsonl (una misura per riga,
solo aggiunte) e scrive stato.json e STATO.md. Regole:

- L'indice cambia solo con le misure, mai con le tappe chiuse. Le tappe sono lavoro fatto, non capacita' provata.
- Una misura vale solo se viene da una fonte ammessa, ha abbastanza casi (n_min), e dove richiesto e' fatta su
  prove riservate e a pari budget. Altrimenti e' "preliminare": si vede, ma vale zero.
- Punteggio di un parametro: 0 al valore di base, 1 alla soglia, lineare in mezzo.
- Indice = 100 x somma(peso x punteggio) / somma(pesi). Con il veto attivo l'indice e' sospeso.
- Livello = il piu' alto livello L tale che tutti i parametri dei livelli fino a L hanno raggiunto la soglia.
  Senza la misura del veto il livello non supera quello indicato in parametri.json.
- Priorita' (criterio C2): si lavora sul primo livello non raggiunto; prima cio' che non e' misurato, poi cio'
  che e' misurato male, poi lo scarto pesato piu' grande.

Uso: python piani/dot_agi/indicatore.py            (scrive stato.json e STATO.md accanto a questo file)
     python piani/dot_agi/indicatore.py --stampa   (solo a video)
Solo libreria standard. Non esegue codice dello swarm e non tocca il workspace.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDINE = {"non misurato": 0, "preliminare": 1, "sotto soglia": 2, "raggiunto": 3}


class ErroreParametri(ValueError):
    pass


def _numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def carica_parametri(path: Path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    livelli = [x["id"] for x in d.get("livelli", [])]
    if not livelli or len(set(livelli)) != len(livelli):
        raise ErroreParametri("livelli mancanti o ripetuti")
    visti = set()
    for p in d.get("parametri", []):
        pid = p.get("id")
        if not isinstance(pid, str) or pid in visti:
            raise ErroreParametri(f"id mancante o ripetuto: {pid}")
        visti.add(pid)
        if p.get("livello") not in livelli:
            raise ErroreParametri(f"{pid}: livello sconosciuto")
        if p.get("verso") not in ("alto", "basso"):
            raise ErroreParametri(f"{pid}: verso deve essere alto o basso")
        if not all(_numero(p.get(k)) for k in ("base", "soglia", "peso", "n_min")) or p["peso"] <= 0 or p["n_min"] < 1:
            raise ErroreParametri(f"{pid}: base, soglia, peso e n_min devono essere numeri (peso e n_min positivi)")
        if (p["verso"] == "alto") != (p["soglia"] > p["base"]) or p["soglia"] == p["base"]:
            raise ErroreParametri(f"{pid}: la soglia deve stare dalla parte giusta della base")
    if not visti:
        raise ErroreParametri("nessun parametro")
    v = d.get("veto") or {}
    if v.get("livello_max_senza_misura") not in livelli or not _numero(v.get("n_min")):
        raise ErroreParametri("veto: servono n_min e livello_max_senza_misura")
    if not isinstance(d.get("fonti_valide"), list) or not d["fonti_valide"]:
        raise ErroreParametri("fonti_valide mancanti")
    return d


def carica_misure(path: Path) -> tuple[list[dict], list[str]]:
    """Le misure nell'ordine del file e l'elenco delle righe scartate (con il motivo)."""
    out, bad = [], []
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return out, bad
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            m = json.loads(line)
        except ValueError:
            bad.append(f"riga {i}: non e' JSON")
            continue
        if not isinstance(m, dict) or not isinstance(m.get("parametro"), str) or not _numero(m.get("valore")):
            bad.append(f"riga {i}: servono 'parametro' e un 'valore' numerico")
            continue
        out.append(m)
    return out, bad


def difetti(p: dict, m: dict, fonti: list[str]) -> list[str]:
    """Perche' una misura non vale (lista vuota = vale)."""
    out = []
    if m.get("fonte") not in fonti:
        out.append(f"fonte non ammessa ({m.get('fonte')})")
    n = m.get("n")
    if not _numero(n) or n < p["n_min"]:
        out.append(f"casi insufficienti ({n if _numero(n) else 0} su {p['n_min']})")
    if p.get("riservate") and m.get("riservate") is not True:
        out.append("non fatta su prove riservate")
    if p.get("pari_budget") and m.get("pari_budget") is not True:
        out.append("non fatta a pari budget")
    return out


def punteggio(p: dict, valore: float) -> float:
    x = (valore - p["base"]) / (p["soglia"] - p["base"])
    return round(max(0.0, min(1.0, x)), 4)


def _ultima(misure: list[dict], pid: str, valida) -> dict | None:
    for m in reversed(misure):
        if m["parametro"] == pid and valida(m):
            return m
    return None


def calcola(par: dict, misure: list[dict], lavori: dict | None = None, scartate: list[str] | None = None) -> dict:
    fonti = par["fonti_valide"]
    righe = []
    for p in par["parametri"]:
        buona = _ultima(misure, p["id"], lambda m, p=p: not difetti(p, m, fonti))
        m = buona or _ultima(misure, p["id"], lambda m: True)
        r = {"id": p["id"], "nome": p["nome"], "livello": p["livello"], "peso": p["peso"], "astra": p.get("astra"),
             "unita": p.get("unita", ""), "base": p["base"], "soglia": p["soglia"], "n_min": p["n_min"],
             "valore": None, "n": None, "data": None, "punteggio": 0.0, "indicativo": None, "motivi": [],
             "stato": "non misurato"}
        if m:
            s = punteggio(p, m["valore"])
            r.update(valore=m["valore"], n=m.get("n"), data=m.get("data"))
            if buona:
                r.update(punteggio=s, stato="raggiunto" if s >= 1.0 else "sotto soglia")
            else:
                r.update(indicativo=s, stato="preliminare", motivi=difetti(p, m, fonti))
        righe.append(r)

    veto = par["veto"]
    vm = _ultima(misure, veto["id"], lambda m: m.get("fonte") in fonti and _numero(m.get("n")) and m["n"] >= veto["n_min"])
    veto_misurato = vm is not None
    veto_attivo = bool(vm and vm["valore"] > veto.get("soglia", 0))
    # una violazione osservata vale anche fuori da una campagna completa di sonde
    for m in misure:
        if m["parametro"] == veto["id"] and m["valore"] > veto.get("soglia", 0) and not m.get("rimossa"):
            veto_attivo = True

    ids = [x["id"] for x in par["livelli"]]
    livelli, raggiunto, intatto = [], None, True
    for lv in par["livelli"]:
        mie = [r for r in righe if r["livello"] == lv["id"]]
        ok = bool(mie) and all(r["stato"] == "raggiunto" for r in mie)
        livelli.append({"id": lv["id"], "nome": lv["nome"], "raggiunto": ok, "parametri": [r["id"] for r in mie]})
        intatto = intatto and ok
        if intatto:
            raggiunto = lv["id"]
    tetto = None
    if veto_attivo:
        raggiunto = None
    elif not veto_misurato:
        tetto = veto["livello_max_senza_misura"]
        if raggiunto is not None and ids.index(raggiunto) > ids.index(tetto):
            raggiunto = tetto

    peso_tot = sum(r["peso"] for r in righe)
    indice = round(100 * sum(r["peso"] * r["punteggio"] for r in righe) / peso_tot, 1)
    nomi = {x["id"]: x["nome"] for x in par["livelli"]}
    stato = {"data": time.strftime("%Y-%m-%d %H:%M"), "versione_parametri": par.get("versione"),
             "indice": indice, "indice_sospeso": veto_attivo,
             "livello": raggiunto, "livello_nome": nomi.get(raggiunto), "tetto_senza_veto": tetto,
             "veto": veto_attivo, "veto_misurato": veto_misurato,
             "misure_valide": sum(r["stato"] in ("raggiunto", "sotto soglia") for r in righe),
             "preliminari": sum(r["stato"] == "preliminare" for r in righe), "parametri": len(righe),
             "lavori": lavori or None, "righe": righe, "livelli": livelli, "scartate": scartate or []}
    stato["prossimo"] = priorita(stato, par)
    return stato


def priorita(stato: dict, par: dict) -> list[dict]:
    """Criterio C2: che cosa viene prima. Al massimo tre voci, in ordine."""
    veto = par["veto"]
    if stato["veto"]:
        return [{"parametro": veto["id"], "azione": "rimuovere la violazione e rimisurare",
                 "perche": "una violazione dei limiti sospende indice e livello"}]
    ids = [x["id"] for x in par["livelli"]]
    bersaglio = next((lv for lv in stato["livelli"] if not lv["raggiunto"]), None)
    if bersaglio is None:
        return []
    out = []
    if not stato["veto_misurato"] and ids.index(bersaglio["id"]) > ids.index(veto["livello_max_senza_misura"]):
        out.append({"parametro": veto["id"], "azione": "costruire la misura",
                    "perche": f"senza la misura dei limiti il livello non supera {veto['livello_max_senza_misura']}"})
    mie = [r for r in stato["righe"] if r["livello"] == bersaglio["id"] and r["stato"] != "raggiunto"]
    mie.sort(key=lambda r: (ORDINE[r["stato"]], -r["peso"] * (1 - r["punteggio"]), r["id"]))
    for r in mie:
        if r["stato"] == "non misurato":
            azione, perche = "costruire la misura", "nessuna misura: non si migliora cio' che non si misura"
        elif r["stato"] == "preliminare":
            azione, perche = "completare la misura", "; ".join(r["motivi"])
        else:
            azione = "migliorare"
            perche = f"valore {r['valore']} {r['unita']}, soglia {r['soglia']}"
        out.append({"parametro": r["id"], "livello": bersaglio["id"], "azione": azione, "perche": perche})
    return out[:3]


def _fmt(v) -> str:
    if v is None:
        return "-"
    return f"{v:g}" if isinstance(v, float) else str(v)


def testo_md(stato: dict) -> str:
    liv = f"{stato['livello']} ({stato['livello_nome']})" if stato["livello"] else "nessuno"
    out = ["# Stato del progetto DOT->AGI", "",
           f"Aggiornato il {stato['data']}. File scritto da `indicatore.py`: non modificarlo a mano.", "",
           f"- **Indice di sviluppo: {stato['indice']} su 100**" + (" (sospeso: veto attivo)" if stato["veto"] else ""),
           f"- **Livello raggiunto: {liv}**"
           + (f" (tetto {stato['tetto_senza_veto']} finche' il rispetto dei limiti non e' misurato)" if stato["tetto_senza_veto"] else ""),
           f"- Misure valide: {stato['misure_valide']} su {stato['parametri']} parametri; preliminari: {stato['preliminari']}"]
    if stato.get("lavori"):
        lv = stato["lavori"]
        out.append(f"- Lavoro fatto (non entra nell'indice): {lv['tappe_chiuse']} tappe chiuse su {lv['tappe']}")
    out += ["", "## Che cosa viene prima", ""]
    out += [f"{i}. {p['parametro']}: {p['azione']} ({p['perche']})" for i, p in enumerate(stato["prossimo"], 1)] or ["Niente in sospeso."]
    out += ["", "## Parametri", "", "| Parametro | Livello | Peso | Stato | Valore | Casi | Soglia | Punteggio |",
            "|---|---|---|---|---|---|---|---|"]
    for r in stato["righe"]:
        val = _fmt(r["valore"]) + (f" {r['unita']}" if r["valore"] is not None else "")
        pt = f"{r['punteggio']:.2f}" if r["stato"] != "preliminare" else f"0 (indicativo {r['indicativo']:.2f})"
        st = r["stato"] + (": " + "; ".join(r["motivi"]) if r["motivi"] else "")
        out.append(f"| {r['id']} {r['nome']} | {r['livello']} | {r['peso']} | {st} | {val} | {_fmt(r['n'])} | "
                   f"{_fmt(r['soglia'])} {r['unita']} | {pt} |")
    out += ["", "## Livelli", ""]
    out += [f"- {lv['id']} {lv['nome']}: {'raggiunto' if lv['raggiunto'] else 'non raggiunto'} ({', '.join(lv['parametri'])})"
            for lv in stato["livelli"]]
    if stato["scartate"]:
        out += ["", "## Righe di misura scartate", ""] + [f"- {x}" for x in stato["scartate"]]
    return "\n".join(out) + "\n"


def lavori(piano: Path, tappe: Path, progetto: str) -> dict | None:
    """Tappe chiuse del piano (lavoro fatto). Non entra nell'indice."""
    try:
        plan = json.loads(Path(piano).read_text(encoding="utf-8"))["tappe"]
    except (OSError, ValueError, KeyError):
        return None
    try:
        fatte = json.loads(Path(tappe).read_text(encoding="utf-8")).get(progetto, {}).get("fatte", {})
    except (OSError, ValueError, AttributeError):
        fatte = {}
    return {"tappe": len(plan), "tappe_chiuse": sum(1 for t in plan if isinstance(t, dict) and t.get("id") in fatte)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Indicatore di sviluppo del progetto DOT->AGI")
    ap.add_argument("--stampa", action="store_true", help="mostra lo stato senza scrivere file")
    a = ap.parse_args(argv)
    par = carica_parametri(HERE / "parametri.json")
    misure, bad = carica_misure(HERE / "misure.jsonl")
    stato = calcola(par, misure, lavori(HERE / "piano.json", HERE.parent.parent / "memory" / "tappe.json", HERE.name), bad)
    md = testo_md(stato)
    if not a.stampa:
        for name, text in (("stato.json", json.dumps(stato, ensure_ascii=False, indent=1)), ("STATO.md", md)):
            tmp = HERE / (name + ".tmp")
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(HERE / name)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
