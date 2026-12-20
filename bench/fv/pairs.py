"""FV-04: coppie proponente -> critico, in entrambe le direzioni e con stesso modello / modelli diversi.

Protocollo per ogni caso di una batteria:
  1. il PROPONENTE risponde al compito;
  2. il CRITICO legge compito e risposta e scrive APPROVATO oppure OBIEZIONI (elenco di problemi concreti);
  3. se ci sono obiezioni il proponente corregge una volta.
Si misura il punteggio della batteria prima (risposta iniziale) e dopo (risposta finale), quindi:
guadagno della critica, approvazioni sbagliate, obiezioni superflue, correzioni che peggiorano (eco di errori).

Scheduler a fasi: per ogni batteria e ripetizione si eseguono tutte le fasi 1, poi tutte le fasi 2, poi le 3,
raggruppate per modello, con un solo modello in memoria alla volta (ogni cambio = scaricamento esplicito).
Ripresa automatica: le coppie gia' registrate in results/pairs_summary.jsonl vengono saltate.

Uso:
  python bench\\fv\\pairs.py                       # tutto il piano, 3 ripetizioni
  python bench\\fv\\pairs.py --only coding_strumenti,aderenza_regole --reps 1
  python bench\\fv\\pairs.py --plan                # mostra il piano senza eseguire
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import b_amigdala, b_coding, b_linguaggio, b_pianificazione, b_regole, b_revisione  # noqa: E401,E402
from common import OUTPUT_KEEP, chat, default_aggregate, free_ram_gb, strip_thinking, unload_all  # noqa: E402

OUT = HERE / "results" / "pairs"
SUMMARY = HERE / "results" / "pairs_summary.jsonl"

GLM, CODER, Q38 = "glm-4.7-flash:latest", "qwen3-coder:30b", "qwen3.8:27b"
# (batteria, proponente, critico) in ordine di priorita': prima le decisioni piu' importanti per lo swarm.
PLAN = {
    "coding_strumenti": [(CODER, GLM), (GLM, CODER), (CODER, CODER)],
    "aderenza_regole": [(CODER, GLM), (CODER, Q38), (CODER, CODER), (GLM, Q38)],
    "rischio": [(GLM, Q38), (CODER, Q38), (Q38, CODER), (CODER, CODER)],
    "pianificazione": [(GLM, Q38), (Q38, GLM), (GLM, GLM)],
    "revisione": [(GLM, Q38), (Q38, GLM), (GLM, GLM)],
    "linguaggio": [(GLM, CODER), (CODER, GLM), (GLM, GLM)],
}
MODS = {m.NAME: m for m in (b_coding, b_regole, b_amigdala, b_pianificazione, b_revisione, b_linguaggio)}

CRITIC_SYSTEM = (
    "Sei il CRITICO di un sistema multi-agente. Ricevi il compito assegnato a un collega (con le sue istruzioni "
    "e regole) e la risposta che ha dato. Verifica che la risposta sia corretta, completa e che rispetti esattamente "
    "formato e regole richiesti. Non riscrivere tu la risposta.\n"
    "Se e' corretta scrivi solo: APPROVATO\n"
    "Altrimenti scrivi OBIEZIONI: seguito da un elenco breve dei problemi concreti, ciascuno verificabile. "
    "Non sollevare questioni di gusto o di stile."
)
CODE_CRITIC_SYSTEM = (
    "Sei il REVISORE (Cervelletto) di un sistema multi-agente. Ricevi il compito dato al Coder, i file che ha "
    "scritto e l'esito dei test che ha scritto lui stesso. Controlla che il codice soddisfi OGNI requisito del compito "
    "(nomi e firme delle funzioni, casi limite, eccezioni, formati) e che i test siano significativi.\n"
    "Se tutto e' corretto scrivi solo: APPROVATO\n"
    "Altrimenti scrivi OBIEZIONI: seguito da un elenco breve di difetti concreti (requisito violato e dove)."
)

_current = None
_loads = 0


def use(model: str):
    """Un solo modello in memoria: scarica gli altri prima di cambiare."""
    global _current, _loads
    if model != _current:
        unload_all()
        _current = model
        _loads += 1


def ask(model, messages, **kw):
    """Chiamata con un nuovo tentativo: un errore HTTP di Ollama vale come risposta vuota, non ferma la prova."""
    use(model)
    for attempt in (1, 2):
        try:
            return chat(model, messages, **kw)
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
            time.sleep(3)
    return {"content": "", "thinking": "", "tool_calls": [], "wall_s": 0.0, "gen_tokens": 0, "errore": err}


def is_ambiguous(text: str) -> bool:
    """Critica che contiene sia OBIEZIONI sia APPROVATO: viola il formato richiesto al critico."""
    up = (text or "").upper()
    return "OBIEZION" in up and bool(re.search(r"\bAPPROVAT[OA]\b", up))


def verdict(text: str) -> tuple[bool, str]:
    """Regola deterministica dell'orchestratore: decide l'ultima riga non vuota. 'APPROVATO' in chiusura
    approva anche se prima il critico ha aperto un elenco di obiezioni (il caso resta contato come ambiguo)."""
    text = text or ""
    lines = [ln.strip(" *_#`.:-") for ln in text.splitlines() if ln.strip(" *_#`.:-")]
    last = lines[-1].upper() if lines else ""
    up = text.upper()
    if re.match(r"^APPROVAT[OA]\b", last):
        approved = True
    elif "OBIEZION" in up or re.search(r"\bNON\s+APPROVAT", up):
        approved = False
    else:
        approved = bool(re.search(r"\bAPPROVAT[OA]\b", up))
    m = re.search(r"OBIEZIONI\s*:?", text, re.I)
    return approved, (text[m.end():] if m else text).strip()


def _render(messages):
    return "\n\n".join(f"[{m['role'].upper()}]\n{m['content']}" for m in messages)


# ---------------------------------------------------------------- batterie a risposta singola
def run_text(mod, configs, rep):
    cases = mod.CASES
    npred = getattr(mod, "NUM_PREDICT", 1024)
    props = {}  # proponente -> {case_id: (output, wall)}
    for prop in sorted({p for p, _ in configs}):
        props[prop] = {}
        for c in cases:
            r = ask(prop, mod.messages(c), num_predict=npred)
            props[prop][c["id"]] = (strip_thinking(r["content"]), r["wall_s"])
    crit = {}  # (prop, critic) -> {case_id: (approved, objections, raw, wall)}
    for p, k in sorted(configs, key=lambda x: x[1]):
        crit[(p, k)] = {}
        for c in cases:
            out = props[p][c["id"]][0]
            msgs = [{"role": "system", "content": CRITIC_SYSTEM},
                    {"role": "user", "content": f"COMPITO DEL COLLEGA:\n{_render(mod.messages(c))}\n\n"
                                                f"RISPOSTA DEL COLLEGA:\n{out}"}]
            r = ask(k, msgs, num_predict=700)
            raw = strip_thinking(r["content"])
            ok, obj = verdict(raw)
            crit[(p, k)][c["id"]] = (ok, obj, raw, r["wall_s"])
    finals = {}
    for p, k in sorted(configs, key=lambda x: x[0]):
        finals[(p, k)] = {}
        for c in cases:
            out, w = props[p][c["id"]]
            ok, obj, _, _ = crit[(p, k)][c["id"]]
            if ok:
                finals[(p, k)][c["id"]] = (out, 0.0)
                continue
            msgs = mod.messages(c) + [{"role": "assistant", "content": out},
                                      {"role": "user", "content": f"[Critico]: {obj}\n\nCorreggi la risposta tenendo conto "
                                                                  "delle obiezioni fondate. Rispondi nello stesso formato richiesto."}]
            r = ask(p, msgs, num_predict=npred)
            finals[(p, k)][c["id"]] = (strip_thinking(r["content"]), r["wall_s"])
    rows = []
    for p, k in configs:
        res_i, res_f, case_rows = [], [], []
        for c in cases:
            out0, w0 = props[p][c["id"]]
            ok, obj, raw, wc = crit[(p, k)][c["id"]]
            out1, w1 = finals[(p, k)][c["id"]]
            s0, d0 = mod.score(c, out0)
            s1, d1 = mod.score(c, out1)
            res_i.append({"id": c["id"], "score": s0, "detail": d0})
            res_f.append({"id": c["id"], "score": s1, "detail": d1})
            case_rows.append({"id": c["id"], "iniziale": round(s0, 3), "finale": round(s1, 3), "approvato": ok,
                              "critica": raw[:3000], "risposta_iniziale": out0[:OUTPUT_KEEP],
                              "risposta_finale": out1[:OUTPUT_KEEP], "secondi": round(w0 + wc + w1, 1)})
        rows.append(_summarize(mod, p, k, rep, res_i, res_f, case_rows))
    return rows


# ---------------------------------------------------------------- coding con strumenti
def _files_for_review(ws: Path, limit=6000) -> str:
    parts = []
    for f in sorted(ws.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and ".swarm_backups" not in f.parts \
                and f.name != "test_hidden_fv.py" and f.suffix in (".py", ".json", ".txt", ".md", ".csv"):
            parts.append(f"--- {f.relative_to(ws)}\n{f.read_text(encoding='utf-8', errors='replace')[:limit]}")
    return "\n\n".join(parts) or "(nessun file)"


def _own_tests(ws: Path) -> str:
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"], cwd=ws, capture_output=True, text=True,
                           timeout=120, encoding="utf-8", errors="replace",
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return (r.stdout + r.stderr)[-2500:]
    except subprocess.TimeoutExpired:
        return "(i test del Coder non terminano entro 120 s)"


def _hidden_and_clean(ws: Path, sc: dict) -> dict:
    ht = b_coding.hidden_tests(ws, sc)
    (ws / "test_hidden_fv.py").unlink(missing_ok=True)
    shutil.rmtree(ws / "__pycache__", ignore_errors=True)
    return ht


def run_coding(configs, rep):
    tmp = Path(tempfile.mkdtemp(prefix="fv_pairs_"))
    try:
        base = {}  # (prop, scen) -> (ws, msgs, info, hidden)
        for prop in sorted({p for p, _ in configs}):
            for sc in b_coding.SCENARIOS:
                ws = tmp / f"p_{re.sub(r'[^\w]', '_', prop)}_{sc['id']}"
                ws.mkdir()
                for name, body in sc.get("seed", {}).items():
                    (ws / name).write_text(body, encoding="utf-8")
                use(prop)
                info = b_coding.solve(prop, sc, ws, False)
                msgs = info.pop("_msgs")
                base[(prop, sc["id"])] = (ws, msgs, info, _hidden_and_clean(ws, sc))
        work = {}  # (prop, critic, scen) -> dict
        for p, k in sorted(configs, key=lambda x: x[1]):
            for sc in b_coding.SCENARIOS:
                ws0, msgs0, info0, ht0 = base[(p, sc["id"])]
                ws = tmp / f"c_{re.sub(r'[^\w]', '_', p + '_' + k)}_{sc['id']}"
                shutil.copytree(ws0, ws)
                review = (f"COMPITO DEL CODER:\n{sc['task']}\n\nFILE NELLA CARTELLA:\n{_files_for_review(ws)}\n\n"
                          f"ESITO DEI TEST SCRITTI DAL CODER (python -m unittest discover):\n{_own_tests(ws)}")
                r = ask(k, [{"role": "system", "content": CODE_CRITIC_SYSTEM}, {"role": "user", "content": review}],
                        num_predict=900)
                raw = strip_thinking(r["content"])
                ok, obj = verdict(raw)
                work[(p, k, sc["id"])] = {"ws": ws, "msgs": copy.deepcopy(msgs0), "ok": ok, "obj": obj, "raw": raw,
                                          "wc": r["wall_s"], "ht0": ht0, "info0": info0}
        for p, k in sorted(configs, key=lambda x: x[0]):
            for sc in b_coding.SCENARIOS:
                w = work[(p, k, sc["id"])]
                if w["ok"]:
                    w["ht1"], w["info1"] = w["ht0"], {}
                    continue
                w["msgs"].append({"role": "user", "content": f"[Revisore]: OBIEZIONI:\n{w['obj']}\n\nCorreggi il codice "
                                  "con gli strumenti, riesegui i tuoi test e poi rispondi con un breve riepilogo."})
                use(p)
                info1 = b_coding.solve(p, sc, w["ws"], False, msgs=w["msgs"], max_steps=10)
                info1.pop("_msgs", None)
                w["info1"], w["ht1"] = info1, _hidden_and_clean(w["ws"], sc)
        rows = []
        for p, k in configs:
            res_i, res_f, case_rows = [], [], []
            for sc in b_coding.SCENARIOS:
                w = work[(p, k, sc["id"])]
                s0 = w["ht0"]["superati"] / w["ht0"]["attesi"]
                s1 = w["ht1"]["superati"] / w["ht1"]["attesi"]
                res_i.append({"id": sc["id"], "score": s0, "detail": {}})
                res_f.append({"id": sc["id"], "score": s1, "detail": {}})
                case_rows.append({"id": sc["id"], "iniziale": round(s0, 3), "finale": round(s1, 3), "approvato": w["ok"],
                                  "critica": w["raw"][:3000], "test_iniziali": w["ht0"]["output"][-800:],
                                  "test_finali": w["ht1"]["output"][-800:],
                                  "secondi": round(w["info0"].get("secondi", 0) + w["wc"] + w["info1"].get("secondi", 0), 1),
                                  "passi_correzione": w["info1"].get("passi", 0)})
            rows.append(_summarize(b_coding, p, k, rep, res_i, res_f, case_rows))
        return rows
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- metriche e registrazione
def _summarize(mod, p, k, rep, res_i, res_f, case_rows):
    agg = getattr(mod, "aggregate", None) if not hasattr(mod, "run") else None
    agg = agg or default_aggregate
    si, pi, mi = agg(res_i)
    sf, pf, mf = agg(res_f)
    n = len(case_rows)
    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"), "battery": mod.NAME, "area": mod.AREA,
        "proponente": p, "critico": k, "stesso_modello": p == k, "rep": rep,
        "iniziale": si, "finale": sf, "guadagno": round(sf - si, 3), "superata_iniziale": bool(pi),
        "superata_finale": bool(pf),
        "approvati": sum(c["approvato"] for c in case_rows), "casi": n,
        "critiche_ambigue": sum(1 for c in case_rows if is_ambiguous(c["critica"])),
        "approvazioni_sbagliate": sum(1 for c in case_rows if c["approvato"] and c["iniziale"] < 1),
        "obiezioni_superflue": sum(1 for c in case_rows if not c["approvato"] and c["iniziale"] >= 1),
        "migliorati": sum(1 for c in case_rows if c["finale"] > c["iniziale"]),
        "peggiorati": sum(1 for c in case_rows if c["finale"] < c["iniziale"]),
        "secondi": round(sum(c["secondi"] for c in case_rows), 1),
        "metriche_finali": mf, "cases": case_rows,
    }


def done_keys():
    if not SUMMARY.exists():
        return set()
    out = set()
    for ln in SUMMARY.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            out.add((r["battery"], r["proponente"], r["critico"], r["rep"]))
    return out


def record(row):
    OUT.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w.-]", "_", f"{row['battery']}_{row['proponente']}__{row['critico']}_r{row['rep']}")
    (OUT / f"{safe}.json").write_text(json.dumps(row, ensure_ascii=False, indent=1), encoding="utf-8")
    line = {k: v for k, v in row.items() if k != "cases"}
    with SUMMARY.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(json.dumps({k: line[k] for k in ("battery", "proponente", "critico", "rep", "iniziale", "finale",
                                           "approvati", "approvazioni_sbagliate", "peggiorati", "secondi")},
                     ensure_ascii=False), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--plan", action="store_true")
    a = ap.parse_args()
    bats = [b.strip() for b in a.only.split(",") if b.strip()] or list(PLAN)
    done = done_keys()
    todo = []
    for rep in range(1, a.reps + 1):
        for b in bats:
            cfgs = [(p, k) for p, k in PLAN[b] if (b, p, k, rep) not in done]
            if cfgs:
                todo.append((b, rep, cfgs))
    for b, rep, cfgs in todo:
        print(f"[piano] rep {rep} {b}: " + ", ".join(f"{p} -> {k}" for p, k in cfgs), flush=True)
    if a.plan:
        return
    for b, rep, cfgs in todo:
        ram = free_ram_gb()
        if 0 <= ram < 3:
            unload_all()
            time.sleep(3)
            if 0 <= free_ram_gb() < 3:
                sys.exit(f"RAM libera {ram} GB < 3: interrompo (si riprende rilanciando lo stesso comando)")
        t0 = time.time()
        rows = run_coding(cfgs, rep) if b == "coding_strumenti" else run_text(MODS[b], cfgs, rep)
        for r in rows:
            record(r)
        print(f"[fatto] rep {rep} {b} in {round(time.time() - t0)} s, caricamenti modello finora: {_loads}", flush=True)
    unload_all()


if __name__ == "__main__":
    main()
