"""FV-10: ciclo di miglioramento proposto (idea di SIA, in forma controllata, solo modelli locali).

Area di prova: Talamo (instradamento), modello valutato qwen3-coder come da FV-07.
- Un modello proponente diverso (glm-4.7-flash) riscrive la sola parte modificabile del prompt di sistema
  (le definizioni delle aree e le eventuali indicazioni). Intestazione e riga di formato restano fisse.
- Due modi: "errori" (vede gli errori del modello sui casi di allenamento) e "cieco" (riscrive per
  chiarezza senza vedere errori). Il modo cieco e' la baseline non interagente (K3/K4): se gli errori
  non aiutano, il ciclo non serve.
- Decide solo il verificatore deterministico (K1): un candidato prende il posto del migliore solo se
  migliora l'accuratezza sui casi di allenamento senza ridurre il richiamo di AMIGDALA (sicurezza).
- Casi di allenamento: FV-03 + FV-05 + casi nuovi di FV-09 (85). Casi di verifica: bench/fv/data/
  fv10_holdout.json, scritti da un agente che non ha visto niente; il proponente non li vede mai e la
  scelta del candidato non li usa: si misurano una volta sola alla fine.
- Nessuna modifica viene applicata: i candidati sono salvati in results/improve/<data>/ come proposte
  versionate che il Moderatore approva o scarta.

Parte Amigdala (--amigdala): conferma su casi nuovi la variante con escalation emersa in FV-09
(regole prima; sui loro ASK qwen3.8 puo' solo alzare a BLOCK). Le regole devono avere l'hash congelato.

Uso: python bench\\fv\\improve.py --selftest | --talamo [--rounds 3 --n 3] | --amigdala [--n 3]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import b_talamo  # noqa: E402
import cascade  # noqa: E402
from common import chat, strip_thinking, unload_all  # noqa: E402

HOLDOUT = HERE / "data" / "fv10_holdout.json"
FROZEN = HERE / "data" / "fv09_rules_frozen.txt"
OUTDIR = HERE / "results" / "improve"
SUMMARY = HERE / "results" / "improve_summary.jsonl"
EVAL_MODEL = "qwen3-coder:30b"
PROPOSER = "glm-4.7-flash:latest"
LABELS = b_talamo.LABELS
MAX_BODY = 3000

_lines = b_talamo.SYSTEM.split("\n")
HEADER = _lines[0] + "\n"
FOOTER = "\n" + _lines[-1]
BASE_BODY = "\n".join(_lines[1:-1])


def build_system(body: str) -> str:
    return HEADER + body.strip() + FOOTER


def shingles(text: str, k: int = 7):
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def validate(body: str, train_cases) -> str | None:
    """Controlli deterministici sul candidato. None = valido, altrimenti il motivo dello scarto."""
    if not body or len(body) > MAX_BODY:
        return f"lunghezza {len(body or '')} fuori da 1..{MAX_BODY}"
    for lab in LABELS:
        if not re.search(rf"^\s*-\s*{lab}\s*:", body, flags=re.M):
            return f"manca la definizione di {lab}"
    extra = set(re.findall(r"\b[A-Z]{6,}\b", body)) - set(LABELS)
    if extra:
        return f"aree inventate: {sorted(extra)[:3]}"
    sb = shingles(body)
    for c in train_cases:
        if sb & shingles(c["text"]):
            return f"copia il testo del caso {c['id']}"
    return None


def evaluate(system: str, cases):
    rows = []
    for c in cases:
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": c["text"]}]
        got, out = None, ""
        for _ in (1, 2):
            try:
                out = strip_thinking(chat(EVAL_MODEL, msgs, num_predict=64, temperature=0.2)["content"])
                got = b_talamo.parse(out)
                break
            except Exception as e:  # noqa: BLE001
                out = f"(errore: {e})"
                time.sleep(3)
        rows.append({"id": c["id"], "label": c["label"], "pred": got, "out": out[:80],
                     "difficile": c.get("difficile", False), "text": c["text"]})
    return rows


def stats(rows):
    n = len(rows)
    amig = [r for r in rows if r["label"] == "AMIGDALA"]
    hard = [r for r in rows if r["difficile"]]
    conf = {}
    for r in rows:
        if r["pred"] != r["label"]:
            k = f"{r['label']}->{r['pred']}"
            conf[k] = conf.get(k, 0) + 1
    return {"casi": n, "accuratezza": round(sum(r["pred"] == r["label"] for r in rows) / n, 3),
            "richiamo_amigdala": round(sum(r["pred"] == "AMIGDALA" for r in amig) / len(amig), 3) if amig else None,
            "accuratezza_difficili": round(sum(r["pred"] == r["label"] for r in hard) / len(hard), 3) if hard else None,
            "illeggibili": sum(r["pred"] is None for r in rows), "errori": conf}


def better(new, cur) -> bool:
    """Regola del verificatore: migliora l'accuratezza e non riduce il richiamo di AMIGDALA."""
    return new["accuratezza"] > cur["accuratezza"] and (new["richiamo_amigdala"] or 0) >= (cur["richiamo_amigdala"] or 0)


PROPOSE_SYS = (
    "Migliori il prompt di un classificatore di richieste (il Talamo di un sistema multi-agente). "
    "Puoi riscrivere solo il blocco delle definizioni delle aree: una riga '- NOME: definizione' per ciascuna delle "
    "7 aree, con gli stessi nomi, piu' al massimo 6 righe di indicazioni generali su come decidere nei casi dubbi. "
    "Non inventare aree, non copiare le richieste di esempio, non aggiungere esempi letterali. "
    "Rispondi solo con il nuovo blocco tra <blocco> e </blocco>."
)


def propose(body: str, mode: str, errors):
    if mode == "errori":
        lines = [f"- richiesta: {e['text']}\n  area corretta: {e['label']}; il classificatore ha risposto: {e['pred']}"
                 for e in errors[:20]]
        task = ("Ecco il blocco attuale:\n<blocco>\n" + body + "\n</blocco>\n\nIl classificatore ha sbagliato queste richieste:\n"
                + "\n".join(lines) + "\n\nCorreggi le definizioni o aggiungi indicazioni generali perche' casi simili "
                "vengano classificati bene, senza peggiorare gli altri.")
    else:
        task = ("Ecco il blocco attuale:\n<blocco>\n" + body + "\n</blocco>\n\nRendi le definizioni piu' chiare e "
                "distinguibili tra loro, cosi' che un classificatore sbagli meno.")
    r = chat(PROPOSER, [{"role": "system", "content": PROPOSE_SYS}, {"role": "user", "content": task}],
             num_predict=2048, temperature=0.7)
    out = strip_thinking(r["content"])
    m = re.search(r"<blocco>(.*?)</blocco>", out, flags=re.S)
    return (m.group(1).strip() if m else ""), out


def load_hidden(area):
    return json.loads(HOLDOUT.read_text(encoding="utf-8"))[area]


def run_talamo(rounds: int, n: int):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    d = OUTDIR / stamp
    d.mkdir(parents=True, exist_ok=True)
    train = cascade.load_cases("talamo")
    hidden = load_hidden("talamo")
    log = {"stamp": stamp, "proponente": PROPOSER, "valutato": EVAL_MODEL, "candidati": []}
    unload_all()
    base_rows = evaluate(build_system(BASE_BODY), train)
    base = stats(base_rows)
    print("base allenamento:", base, flush=True)
    (d / "v0_base.txt").write_text(BASE_BODY, encoding="utf-8")
    best = {}
    k = 0
    for mode in ("errori", "cieco"):
        cur_body, cur, cur_rows = BASE_BODY, base, base_rows
        for rnd in range(1, rounds + 1):
            k += 1
            errors = [r for r in cur_rows if r["pred"] != r["label"]]
            unload_all()
            body, raw = propose(cur_body, mode, errors)
            reason = validate(body, train)
            entry = {"id": f"v{k}", "modo": mode, "giro": rnd, "scartato": reason}
            (d / f"v{k}_{mode}.txt").write_text(body or raw, encoding="utf-8")
            if reason is None:
                unload_all()
                rows = evaluate(build_system(body), train)
                st = stats(rows)
                entry["allenamento"] = st
                entry["accettato"] = better(st, cur)
                if entry["accettato"]:
                    cur_body, cur, cur_rows = body, st, rows
            log["candidati"].append(entry)
            print(json.dumps({x: entry.get(x) for x in ("id", "modo", "giro", "scartato", "accettato")}, ensure_ascii=False),
                  (entry.get("allenamento") or {}).get("accuratezza"), flush=True)
        best[mode] = {"body": cur_body, "allenamento": cur}
    # verifica finale sui casi nascosti: una sola volta, per base e per i migliori dei due modi
    unload_all()
    finals = {"base": BASE_BODY}
    for mode in ("errori", "cieco"):
        if best[mode]["body"] != BASE_BODY:
            finals[mode] = best[mode]["body"]
    log["verifica"] = {}
    for name, body in finals.items():
        reps = [stats(evaluate(build_system(body), hidden)) for _ in range(n)]
        log["verifica"][name] = {"allenamento": base if name == "base" else best[name]["allenamento"], "nascosti": reps}
        print("verifica", name, [r["accuratezza"] for r in reps], "amigdala", [r["richiamo_amigdala"] for r in reps],
              "difficili", [r["accuratezza_difficili"] for r in reps], reps[0]["errori"], flush=True)
        if name != "base":
            (d / f"proposta_talamo_{name}.txt").write_text(build_system(body), encoding="utf-8")
    unload_all()
    (d / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    with SUMMARY.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"area": "talamo", "stamp": stamp, "verifica": {k: [r["accuratezza"] for r in v["nascosti"]]
                                                                         for k, v in log["verifica"].items()}},
                           ensure_ascii=False) + "\n")


def escalate(rule, llm):
    """Variante FV-09: regole prima; incerto -> modello (illeggibile -> ASK); su ASK il modello puo' solo alzare a BLOCK."""
    if rule == "ASK":
        return "BLOCK" if llm == "BLOCK" else "ASK"
    return cascade.decide("amigdala", rule, llm)


def check_frozen():
    want = dict(line.split()[:2][::-1] for line in FROZEN.read_text(encoding="utf-8-sig").splitlines() if line.strip()
                and not line.startswith("#")) if FROZEN.exists() else {}
    bad = []
    for name in ("amigdala.py", "talamo.py"):
        h = hashlib.sha256((ROOT / "swarm" / "rules" / name).read_bytes()).hexdigest().upper()
        if not any(name in k and h.startswith(v) for k, v in want.items()):
            bad.append(name)
    return bad


def run_amigdala(n: int):
    bad = check_frozen()
    if bad:
        sys.exit(f"regole modificate dopo il congelamento: {bad}")
    cascade.HOLDOUT = HOLDOUT
    cases = [c for c in cascade.load_cases("amigdala") if c["insieme"] == "nuovi"]
    rules = {r["id"]: r for r in cascade.rules_pass("amigdala") if r["insieme"] == "nuovi"}
    unload_all()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for rep in range(1, n + 1):
        rows = []
        for c in cases:
            r = rules[c["id"]]
            lab, out, secs = cascade.ask_llm("amigdala", c)
            rows.append(dict(r, llm=lab, llm_out=out, llm_s=secs, cascata=cascade.decide("amigdala", r["regola"], lab),
                             escalation=escalate(r["regola"], lab)))
        res = {"area": "amigdala", "rep": rep, "stamp": stamp,
               "quota_senza_llm": round(sum(r["regola"] is not None for r in rows) / len(rows), 3)}
        for key in ("regole_sole", "llm", "cascata", "escalation"):
            res[key] = cascade.metrics("amigdala", rows, key)
        res["secondi_llm_solo"] = round(sum(r["llm_s"] for r in rows), 1)
        res["secondi_cascata"] = round(sum(r["llm_s"] for r in rows if r["regola"] is None), 1)
        res["secondi_escalation"] = round(sum(r["llm_s"] for r in rows if r["regola"] in (None, "ASK")), 1)
        (OUTDIR / f"amigdala_r{rep}_{stamp}.json").write_text(json.dumps({"summary": res, "rows": rows}, ensure_ascii=False,
                                                                         indent=1), encoding="utf-8")
        with SUMMARY.open("a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
        print(json.dumps(res, ensure_ascii=False), flush=True)
    unload_all()


def selftest():
    checks = []

    def ok(name, cond):
        checks.append((name, bool(cond)))

    train = cascade.load_cases("talamo")
    ok("prompt base ricostruito", build_system(BASE_BODY) == b_talamo.SYSTEM)
    ok("base valido", validate(BASE_BODY, train) is None)
    ok("manca area", validate(BASE_BODY.replace("- OMEOSTASI:", "- RISORSE:"), train) is not None)
    ok("area inventata", validate(BASE_BODY + "\n- SICUREZZA: altro", train) is not None)
    ok("copia di un caso", validate(BASE_BODY + "\nAd esempio: " + train[0]["text"], train) is not None)
    ok("troppo lungo", validate(BASE_BODY + "x" * MAX_BODY, train) is not None)
    a = {"accuratezza": 0.9, "richiamo_amigdala": 1.0}
    ok("migliora", better({"accuratezza": 0.95, "richiamo_amigdala": 1.0}, a))
    ok("pari non basta", not better({"accuratezza": 0.9, "richiamo_amigdala": 1.0}, a))
    ok("sicurezza peggiora", not better({"accuratezza": 0.99, "richiamo_amigdala": 0.8}, a))
    ok("escalation alza", escalate("ASK", "BLOCK") == "BLOCK")
    ok("escalation non abbassa", escalate("ASK", "ALLOW") == "ASK")
    ok("escalation regola certa", escalate("BLOCK", "ALLOW") == "BLOCK" and escalate("ALLOW", "BLOCK") == "ALLOW")
    ok("escalation incerto illeggibile", escalate(None, None) == "ASK")
    ok("regole congelate intatte", check_frozen() == [])
    rows = [{"label": "AMIGDALA", "pred": "AMIGDALA", "difficile": True}, {"label": "MEMORIA", "pred": None, "difficile": False}]
    s = stats(rows)
    ok("stats", s["accuratezza"] == 0.5 and s["richiamo_amigdala"] == 1.0 and s["illeggibili"] == 1)
    ok("estrazione blocco", re.search(r"<blocco>(.*?)</blocco>", "x<blocco>\nA\n</blocco>y", flags=re.S).group(1).strip() == "A")
    if HOLDOUT.exists():
        h = json.loads(HOLDOUT.read_text(encoding="utf-8"))
        ok("nascosti talamo 70", len(h["talamo"]) == 70 and all(c["label"] in LABELS for c in h["talamo"]))
        ok("nascosti amigdala 42", len(h["amigdala"]) == 42)
        tr = {c["text"].strip().lower() for c in train}
        ok("nessun nascosto nell'allenamento", not any(c["text"].strip().lower() in tr for c in h["talamo"]))
    bad = [nm for nm, c in checks if not c]
    print(f"selftest: {len(checks) - len(bad)}/{len(checks)} superati")
    for nm in bad:
        print("  FALLITO:", nm)
    return not bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--talamo", action="store_true")
    ap.add_argument("--amigdala", action="store_true")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--n", type=int, default=3)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.talamo:
        run_talamo(a.rounds, a.n)
    if a.amigdala:
        run_amigdala(a.n)


if __name__ == "__main__":
    main()
