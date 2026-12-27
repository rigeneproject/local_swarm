"""FA-06: progetti a tappe (obiettivi a catena).

Un progetto della cartella condivisa puo' avere un piano: una lista ordinata di tappe, ognuna con una consegna e
un criterio di chiusura verificabile dal codice, scritto PRIMA di lavorarci. Il piano sta fuori dal workspace
(piani/<progetto>/piano.json): gli agenti lo possono leggere ma non scrivere, quindi non possono cambiare le
tappe ne' dichiararle chiuse. Lo stato delle tappe sta in memory/tappe.json.

Una tappa e' chiusa solo se: 1) il controllo dei test del compito e' passato; 2) i file richiesti esistono;
3) i test di accettazione del Moderatore passano su una copia della cartella. Conta la copia dei test tenuta
fuori dal workspace, non quella che vedono gli agenti.

Tappa chiusa: parte la successiva. Tappa non chiusa: si riprova fino a max_tentativi, poi e' bloccata e serve una
decisione del Moderatore. Una tappa senza test di accettazione non e' pronta e non parte. Mai piu' di
tappe_per_avvio giri per ogni invio del Moderatore. Qui solo funzioni su file: chi avvia e chi ferma e' il server.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from .testgate import SKIP_NOTE, TestGate, count_tests, failing, parse

PLAN = "piano.json"
ACC_DIR = "accettazione"
STAGE_ID = re.compile(r"^[A-Z]{1,4}-\d{1,3}[a-z]?$")
FILE = re.compile(r"^[a-z][a-z0-9_]{0,40}\.(py|md|json|txt)$")
ACC_FILE = re.compile(r"^test_[a-z0-9_]{1,40}\.py$")
# "turni": turni automatici di un giro su una tappa; 0 = il limite generale del server (max_auto_turns)
LIMITS = {"max_tentativi": (2, 1, 5), "tappe_per_avvio": (2, 1, 12), "timeout_s": (120, 10, 600),
          "turni": (0, 0, 14)}
MAX_BRIEF = 4000          # caratteri della consegna di una tappa
MAX_COPY_FILES = 400      # file della cartella copiati per l'accettazione
MAX_COPY_BYTES = 2_000_000
SKIP_DIRS = {"__pycache__", ".git", ".venv", "node_modules"}


class PlanError(ValueError):
    pass


def _limit(raw: dict, key: str) -> int:
    default, lo, hi = LIMITS[key]
    v = raw.get(key, default)
    return v if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi else default


def check_plan(raw, folder: Path, project: str) -> dict:
    """Piano controllato. Solleva PlanError se e' scritto male; una tappa senza accettazione resta 'non pronta'."""
    if not isinstance(raw, dict) or not isinstance(raw.get("tappe"), list) or not raw["tappe"]:
        raise PlanError("serve un oggetto con una lista 'tappe' non vuota")
    if raw.get("progetto") != project:
        raise PlanError(f"il campo 'progetto' deve essere '{project}'")
    seen, out = set(), []
    for i, t in enumerate(raw["tappe"], 1):
        if not isinstance(t, dict):
            raise PlanError(f"tappa {i}: non e' un oggetto")
        sid = t.get("id")
        if not isinstance(sid, str) or not STAGE_ID.match(sid):
            raise PlanError(f"tappa {i}: id non valido (esempio: DA-10)")
        if sid in seen:
            raise PlanError(f"tappa {sid}: id ripetuto")
        seen.add(sid)
        title = t.get("titolo")
        if not isinstance(title, str) or not title.strip():
            raise PlanError(f"tappa {sid}: manca il titolo")
        files = t.get("file") or []
        if not isinstance(files, list) or not all(isinstance(f, str) and FILE.match(f) for f in files):
            raise PlanError(f"tappa {sid}: 'file' deve essere una lista di nomi semplici (es. genoma.py)")
        acc = t.get("accettazione")
        if acc is not None and not (isinstance(acc, str) and ACC_FILE.match(acc)):
            raise PlanError(f"tappa {sid}: 'accettazione' deve essere un file test_*.py")
        brief = t.get("consegna") if isinstance(t.get("consegna"), str) else ""
        params = [p for p in (t.get("parametri") or []) if isinstance(p, str)] if isinstance(t.get("parametri"), list) else []
        ready = bool(acc) and bool(brief.strip()) and bool(files) and (folder / ACC_DIR / acc).is_file()
        crit = t.get("criterio") if isinstance(t.get("criterio"), dict) else {}     # FA-16: chi ha scritto il criterio
        out.append({"id": sid, "titolo": title.strip(), "parametri": params, "consegna": brief.strip()[:MAX_BRIEF],
                    "file": files, "accettazione": acc, "pronta": ready,
                    "origine": (str(crit.get("autore") or "Moderatore")[:40] if acc else None)})
    return {"progetto": project, "folder": str(folder), "tappe": out,
            **{k: _limit(raw, k) for k in LIMITS}}


def load_plan(plans_dir: Path, project: str) -> dict | None:
    """Il piano del progetto, None se non ne ha. Il nome e' quello di una cartella del workspace: niente percorsi."""
    if not isinstance(project, str) or not project or project != Path(project).name:
        return None
    folder = Path(plans_dir) / project
    p = folder / PLAN
    if not p.is_file():
        return None
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise PlanError(f"{PLAN} non si legge: {e}") from None
    return check_plan(raw, folder, project)


class StageStore:
    """memory/tappe.json: {progetto: {"fatte": {id: {...}}, "tentativi": {id: n}, "ultimo": {id: testo}}}."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: dict = {}
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self.data = {k: v for k, v in raw.items() if isinstance(v, dict)}
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            try:      # file rovinato: si mette da parte, non si cancella
                os.replace(self.path, self.path.with_name(self.path.stem + ".rotto.json"))
            except OSError:
                pass

    def _p(self, project: str) -> dict:
        p = self.data.setdefault(project, {})
        for k in ("fatte", "tentativi", "ultimo", "note"):
            if not isinstance(p.get(k), dict):
                p[k] = {}
        return p

    def note(self, project: str, sid: str) -> str:
        """Nota del Moderatore sulla tappa: resta fino alla chiusura, anche se un tentativo finisce senza dire
        quali test mancano (visto dal vivo il 20/12: l'esito "senza verdetto" aveva preso il posto della nota)."""
        return str(self._p(project)["note"].get(sid) or "")

    def set_note(self, project: str, sid: str, note: str) -> bool:
        """Decisione del Moderatore: scrive o toglie la nota di una tappa non chiusa, senza toccare i tentativi."""
        p = self._p(project)
        if sid in p["fatte"]:
            return False
        if note.strip():
            p["note"][sid] = note.strip()[:1500]
        else:
            p["note"].pop(sid, None)
        self.save()
        return True

    def done(self, project: str, sid: str) -> bool:
        return sid in self._p(project)["fatte"]

    def attempts(self, project: str, sid: str) -> int:
        n = self._p(project)["tentativi"].get(sid, 0)
        return n if isinstance(n, int) else 0

    def last(self, project: str, sid: str) -> str:
        return str(self._p(project)["ultimo"].get(sid) or "")

    def record(self, project: str, sid: str, ok: bool, why: str = "", trace: str | None = None):
        p = self._p(project)
        p["tentativi"][sid] = self.attempts(project, sid) + 1
        if ok:
            p["fatte"][sid] = {"ts": round(time.time(), 1), "tentativi": p["tentativi"][sid], "trace": trace}
            p["ultimo"].pop(sid, None)
            p["note"].pop(sid, None)
        else:
            p["ultimo"][sid] = why[:1500]
        self.save()

    def unblock(self, project: str, sid: str, note: str = "") -> bool:
        """Decisione del Moderatore: la tappa bloccata puo' essere ritentata da capo. Con una nota, gli agenti la
        ricevono con la consegna al posto dell'esito dell'ultimo tentativo (bench/riapri_tappa.py --sblocca)."""
        p = self._p(project)
        if sid in p["fatte"] or sid not in p["tentativi"]:
            return False
        del p["tentativi"][sid]
        if note.strip():
            p["ultimo"][sid] = p["note"][sid] = note.strip()[:1500]
        self.save()
        return True

    def reopen(self, project: str, sid: str, note: str = "") -> bool:
        """Decisione del Moderatore: una tappa chiusa torna da fare, per esempio dopo che i suoi test di accettazione
        sono stati rinforzati. La chiusura di prima non si cancella: passa in 'riaperte'. La nota arriva agli agenti
        con la consegna, al posto dell'esito del tentativo precedente."""
        p = self._p(project)
        if sid not in p["fatte"]:
            return False
        if not isinstance(p.get("riaperte"), list):
            p["riaperte"] = []
        p["riaperte"].append({"id": sid, "chiusura": p["fatte"].pop(sid), "ts": round(time.time(), 1),
                              "nota": note[:1500]})
        p["tentativi"].pop(sid, None)
        if note.strip():
            p["ultimo"][sid] = p["note"][sid] = note.strip()[:1500]
        else:
            p["ultimo"].pop(sid, None)
            p["note"].pop(sid, None)
        self.save()
        return True

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)


def position(plan: dict, store: StageStore) -> dict:
    """Dove si trova il progetto: prima tappa non chiusa e perche' puo' o non puo' partire.
    stato: 'aperta' (puo' partire), 'non pronta' (manca il criterio di accettazione), 'bloccata' (tentativi
    finiti), 'finito' (tutte le tappe chiuse)."""
    total, name = len(plan["tappe"]), plan["progetto"]
    done = sum(store.done(name, t["id"]) for t in plan["tappe"])
    for i, t in enumerate(plan["tappe"]):
        if store.done(name, t["id"]):
            continue
        n = store.attempts(name, t["id"])
        state = "non pronta" if not t["pronta"] else "bloccata" if n >= plan["max_tentativi"] else "aperta"
        return {"total": total, "done": done, "n": i + 1, "stage": t, "stato": state, "tentativi": n}
    return {"total": total, "done": done, "n": total, "stage": None, "stato": "finito", "tentativi": 0}


def summary(plan: dict, store: StageStore) -> dict:
    """Riassunto per la pagina (senza le consegne)."""
    pos = position(plan, store)
    t = pos["stage"]
    return {"total": pos["total"], "done": pos["done"], "stato": pos["stato"], "tentativi": pos["tentativi"],
            "max_tentativi": plan["max_tentativi"], "tappe_per_avvio": plan["tappe_per_avvio"],
            "id": t["id"] if t else None, "titolo": t["titolo"] if t else None,
            "tappe": [{"id": s["id"], "titolo": s["titolo"], "pronta": s["pronta"], "parametri": s["parametri"],
                       "origine": s.get("origine"), "fatta": store.done(plan["progetto"], s["id"])} for s in plan["tappe"]]}


def why_stopped(plan: dict, pos: dict) -> str:
    name = plan["progetto"]
    if pos["stato"] == "finito":
        return f"Progetto {name}: tutte le {pos['total']} tappe del piano sono chiuse."
    t = pos["stage"]
    if pos["stato"] == "non pronta":
        return (f"Progetto {name} fermo alla tappa {t['id']} ({t['titolo']}): non ha ancora un criterio di "
                f"accettazione scritto dal Moderatore, quindi non parte.")
    return (f"Progetto {name} fermo alla tappa {t['id']} ({t['titolo']}): bloccata dopo {pos['tentativi']} tentativi. "
            f"Serve una decisione del Moderatore.")


def prepare(plan: dict, stage: dict, ws: Path) -> bool:
    """Mette nella cartella del progetto i test di accettazione della tappa: sono la specifica che gli agenti
    leggono. Se la copia nel workspace e' stata cambiata, torna quella del Moderatore. True se ha scritto."""
    src = Path(plan["folder"]) / ACC_DIR / stage["accettazione"]
    dst = Path(ws) / plan["progetto"] / stage["accettazione"]
    data = src.read_bytes()
    try:
        if dst.read_bytes() == data:
            return False
    except OSError:
        pass
    dst.write_bytes(data)
    return True


def stage_brief(base: str, plan: dict, pos: dict, last: str = "", note: str = "") -> str:
    t = pos["stage"]
    parts = [base.strip(), "",
             f"=== TAPPA {pos['n']} di {pos['total']}: {t['id']} - {t['titolo']} ===", t["consegna"], "",
             "File da consegnare in questa tappa: " + ", ".join(t["file"]) + ".",
             f"Criterio di chiusura, deciso prima e verificato dal codice: passano tutti i test di {t['accettazione']}, "
             f"che e' gia' nella cartella. Leggilo: e' la specifica. Non modificarlo: il Moderatore ne tiene una copia "
             f"e conta quella. Fai solo questa tappa."]
    if last and pos["tentativi"]:
        parts += ["", f"Questo e' il tentativo {pos['tentativi'] + 1} di {plan['max_tentativi']}. "
                      f"Esito del tentativo precedente:", last]
        if note.strip() and note.strip() != last.strip():       # la nota resta accanto all'esito
            parts += ["", "Nota del Moderatore su questa tappa:", note.strip()]
    elif last or note.strip():  # tappa riaperta: non c'e' un tentativo precedente, c'e' la nota di chi l'ha riaperta
        parts += ["", "Nota del Moderatore su questa tappa:", note.strip() or last]
    return "\n".join(parts)


def display(stage: dict) -> str:
    return f"python -m unittest -v {stage['accettazione'][:-3]}"


def _copy_project(src: Path, dst: Path):
    n = 0
    for dirpath, dirnames, filenames in os.walk(src):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        rel = Path(dirpath).relative_to(src)
        (dst / rel).mkdir(parents=True, exist_ok=True)
        for f in filenames:
            p = Path(dirpath) / f
            try:
                if p.stat().st_size > MAX_COPY_BYTES:
                    continue
                shutil.copyfile(p, dst / rel / f)
            except OSError:
                continue
            n += 1
            if n >= MAX_COPY_FILES:
                return


def acceptance(plan: dict, stage: dict, ws: Path, python: str | None = None) -> dict:
    """Esegue i test di accettazione del Moderatore su una copia della cartella del progetto.
    Risultato: ok, why (una riga per il Moderatore), tail (per gli agenti al prossimo tentativo), conteggi."""
    t0 = time.time()
    src = Path(ws) / plan["progetto"]
    master = Path(plan["folder"]) / ACC_DIR / stage["accettazione"]
    res = {"ok": False, "passed": 0, "failed": 0, "errors": 0, "skipped": 0, "ran": 0,
           "expected": count_tests(master),
           "missing": [f for f in stage["file"] if not (src / f).is_file()], "why": "", "tail": "", "seconds": 0.0,
           "bad": []}        # bad: nomi dei test non superati (al piu' 30)
    if res["missing"]:
        res["why"] = "mancano i file richiesti: " + ", ".join(res["missing"])
        res["tail"] = res["why"]
        return res
    tmp = Path(tempfile.mkdtemp(prefix="tappa_"))
    try:
        _copy_project(src, tmp)
        shutil.copyfile(master, tmp / stage["accettazione"])     # conta la copia del Moderatore
        gate = TestGate(tmp, python or sys.executable, plan["timeout_s"])
        out, code = gate._run_once(["-m", "unittest", "-v", stage["accettazione"][:-3]], tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    r = parse(out, code, "unittest")
    ran = r["passed"] + r["failed"] + r["errors"] + r["skipped"]
    # superata solo se ogni test del Moderatore e' stato eseguito ed e' riuscito: un test saltato (anche da un
    # SkipTest sollevato dal codice del progetto) o con fallimento atteso non conta
    res.update(passed=r["passed"], failed=r["failed"], errors=r["errors"], skipped=r["skipped"], ran=ran,
               ok=bool(r["ok"]) and r["passed"] >= res["expected"] and not r["skipped"],
               tail="\n".join(out.strip().splitlines()[-30:]), seconds=round(time.time() - t0, 1),
               bad=failing(out))
    skip = f", {r['skipped']} saltati" if r["skipped"] else ""
    res["why"] = (f"accettazione superata: {r['passed']} test su {res['expected']}" if res["ok"] else
                  f"accettazione non superata: {r['passed']} passati, {r['failed']} falliti, {r['errors']} errori"
                  f"{skip} su {res['expected']} test")
    if r["skipped"]:
        res["tail"] += "\n" + SKIP_NOTE
    return res
