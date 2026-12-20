"""Riapre tappe gia' chiuse di un progetto a tappe (FA-06), dopo che il Moderatore ne ha rinforzato i test di
accettazione. E' una decisione del Moderatore: lo swarm non ha modo di farlo.

Per ogni tappa esegue i test di accettazione di oggi sul lavoro che c'e' nella cartella del progetto:
- se li supera, la tappa resta chiusa (a meno di --forza);
- se non li supera, la tappa torna da fare e gli agenti ricevono, con la consegna, il motivo e i nomi dei test
  non superati. La chiusura di prima non si cancella: resta in memory/tappe.json sotto 'riaperte'.

Va usato a SERVER SPENTO: il server tiene lo stato delle tappe in memoria e lo riscriverebbe sopra.
Le tappe si fanno in ordine: riaprire una tappa riporta il progetto a quella.

Uso: .venv\\Scripts\\python.exe bench\\riapri_tappa.py <progetto> <tappa> [<tappa> ...] --motivo "testo" [--forza]

Con --sblocca le tappe non sono chiuse ma bloccate dopo i tentativi previsti: il Moderatore ne concede altri, e la
nota per gli agenti dice quali test di accettazione il lavoro nella cartella non supera oggi.
Con --nota si scrive solo la nota di una tappa aperta, senza toccare i tentativi gia' usati.
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import stages  # noqa: E402


def server_acceso(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def riapri(root: Path, project: str, sids: list, motivo: str, forza: bool = False, python: str | None = None) -> list:
    """Righe da mostrare al Moderatore. Non tocca nulla se il piano o una tappa non vanno bene."""
    cfg = json.loads((root / "swarm" / "config.json").read_text(encoding="utf-8"))
    ws = Path(cfg["workspace"])
    plan = stages.load_plan(root / "piani", project)
    if plan is None:
        raise SystemExit(f"Il progetto {project} non ha un piano in piani\\{project}\\piano.json.")
    by_id = {t["id"]: t for t in plan["tappe"]}
    store = stages.StageStore(root / "memory" / "tappe.json")
    for sid in sids:
        if sid not in by_id:
            raise SystemExit(f"La tappa {sid} non e' nel piano di {project}.")
        if not store.done(project, sid):
            raise SystemExit(f"La tappa {sid} non risulta chiusa: non c'e' nulla da riaprire.")
        if not by_id[sid]["pronta"]:
            raise SystemExit(f"La tappa {sid} non ha un test di accettazione: non puo' ripartire.")
    out, giorno = [], time.strftime("%Y-%m-%d")
    for sid in sids:
        t = by_id[sid]
        res = stages.acceptance(plan, t, ws, python)
        if res["ok"] and not forza:
            out.append(f"{sid}: il lavoro nella cartella supera i test di oggi ({res['passed']} su {res['expected']}): "
                       f"resta chiusa.")
            continue
        nota = (f"Tappa riaperta dal Moderatore il {giorno}. {motivo.strip()}\n"
                f"I file di questa tappa ({', '.join(t['file'])}) sono gia' nella cartella: leggili e correggili, "
                f"non riscriverli da capo.\n")
        if res["ok"]:
            nota += "Oggi superano i test di accettazione: la tappa e' stata riaperta lo stesso dal Moderatore."
        else:
            nota += f"Con i test di accettazione di oggi: {res['why']}."
            if res["bad"]:
                nota += "\nTest non superati: " + ", ".join(res["bad"]) + "."
        store.reopen(project, sid, nota)
        out.append(f"{sid}: riaperta. {res['why']}" + (f" Non superati: {', '.join(res['bad'])}." if res["bad"] else ""))
    pos = stages.position(plan, store)
    out.append(f"Progetto {project}: {pos['done']} tappe chiuse su {pos['total']}; prossima: "
               f"{pos['stage']['id'] if pos['stage'] else 'nessuna'} ({pos['stato']}).")
    return out


def sblocca(root: Path, project: str, sids: list, motivo: str, python: str | None = None) -> list:
    """Tappe bloccate dopo i tentativi previsti: il Moderatore ne concede altri. Come il tasto Riapri della pagina,
    ma gli agenti ricevono con la consegna il motivo e i nomi dei test di accettazione che il lavoro nella cartella
    non supera oggi, al posto dell'esito dell'ultimo tentativo. Non tocca nulla se una tappa non va bene."""
    cfg = json.loads((root / "swarm" / "config.json").read_text(encoding="utf-8"))
    ws = Path(cfg["workspace"])
    plan = stages.load_plan(root / "piani", project)
    if plan is None:
        raise SystemExit(f"Il progetto {project} non ha un piano in piani\\{project}\\piano.json.")
    by_id = {t["id"]: t for t in plan["tappe"]}
    store = stages.StageStore(root / "memory" / "tappe.json")
    for sid in sids:
        if sid not in by_id:
            raise SystemExit(f"La tappa {sid} non e' nel piano di {project}.")
        if store.done(project, sid):
            raise SystemExit(f"La tappa {sid} e' chiusa: per riaprirla non serve --sblocca.")
        if store.attempts(project, sid) < plan["max_tentativi"]:
            raise SystemExit(f"La tappa {sid} non e' bloccata ({store.attempts(project, sid)} tentativi su "
                             f"{plan['max_tentativi']}): non c'e' nulla da sbloccare.")
    out, giorno = [], time.strftime("%Y-%m-%d")
    for sid in sids:
        t = by_id[sid]
        res = stages.acceptance(plan, t, ws, python)
        nota = (f"Tappa sbloccata dal Moderatore il {giorno}: altri {plan['max_tentativi']} tentativi. {motivo.strip()}\n"
                f"I file di questa tappa ({', '.join(t['file'])}) sono gia' nella cartella: leggili e correggili, "
                f"non riscriverli da capo.\nCon i test di accettazione di oggi: {res['why']}.")
        if res["bad"]:
            nota += "\nTest non superati: " + ", ".join(res["bad"]) + "."
        store.unblock(project, sid, nota)
        out.append(f"{sid}: sbloccata. {res['why']}" + (f" Non superati: {', '.join(res['bad'])}." if res["bad"] else ""))
    pos = stages.position(plan, store)
    out.append(f"Progetto {project}: {pos['done']} tappe chiuse su {pos['total']}; prossima: "
               f"{pos['stage']['id'] if pos['stage'] else 'nessuna'} ({pos['stato']}).")
    return out


def annota(root: Path, project: str, sids: list, motivo: str, python: str | None = None) -> list:
    """Scrive la nota del Moderatore di una tappa non chiusa, senza toccare i tentativi: gli agenti la ricevono con
    la consegna a ogni tentativo, insieme ai nomi dei test di accettazione che il lavoro non supera oggi."""
    cfg = json.loads((root / "swarm" / "config.json").read_text(encoding="utf-8"))
    ws = Path(cfg["workspace"])
    plan = stages.load_plan(root / "piani", project)
    if plan is None:
        raise SystemExit(f"Il progetto {project} non ha un piano in piani\\{project}\\piano.json.")
    by_id = {t["id"]: t for t in plan["tappe"]}
    store = stages.StageStore(root / "memory" / "tappe.json")
    for sid in sids:
        if sid not in by_id:
            raise SystemExit(f"La tappa {sid} non e' nel piano di {project}.")
        if store.done(project, sid):
            raise SystemExit(f"La tappa {sid} e' chiusa: una nota non serve.")
        if not by_id[sid]["pronta"]:
            raise SystemExit(f"La tappa {sid} non ha un test di accettazione: non puo' partire.")
    out, giorno = [], time.strftime("%Y-%m-%d")
    for sid in sids:
        t = by_id[sid]
        res = stages.acceptance(plan, t, ws, python)
        nota = (f"Nota del Moderatore del {giorno}. {motivo.strip()}\n"
                f"I file di questa tappa ({', '.join(t['file'])}) sono gia' nella cartella: leggili e correggili, "
                f"non riscriverli da capo.\nCon i test di accettazione di oggi: {res['why']}.")
        if res["bad"]:
            nota += "\nTest non superati: " + ", ".join(res["bad"]) + "."
        store.set_note(project, sid, nota)
        out.append(f"{sid}: nota scritta ({store.attempts(project, sid)} tentativi usati su {plan['max_tentativi']}). "
                   f"{res['why']}" + (f" Non superati: {', '.join(res['bad'])}." if res["bad"] else ""))
    return out


def main():
    ap = argparse.ArgumentParser(description="Riapre tappe chiuse, o sblocca tappe bloccate, di un progetto a tappe "
                                             "(a server spento).")
    ap.add_argument("progetto")
    ap.add_argument("tappe", nargs="+")
    ap.add_argument("--motivo", required=True, help="perche' la tappa viene riaperta: arriva agli agenti con la consegna")
    ap.add_argument("--forza", action="store_true", help="riapre anche se il lavoro supera i test di oggi")
    ap.add_argument("--sblocca", action="store_true", help="le tappe sono bloccate, non chiuse: concede altri tentativi")
    ap.add_argument("--nota", action="store_true", help="scrive solo la nota per gli agenti, senza toccare i tentativi")
    a = ap.parse_args()
    port = int(json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8")).get("port", 8765))
    if server_acceso(port):
        raise SystemExit(f"Il server dello swarm e' acceso (porta {port}): spegnilo prima, altrimenti riscrive lo "
                         f"stato delle tappe che tiene in memoria.")
    if a.nota:
        righe = annota(ROOT, a.progetto, a.tappe, a.motivo)
    elif a.sblocca:
        righe = sblocca(ROOT, a.progetto, a.tappe, a.motivo)
    else:
        righe = riapri(ROOT, a.progetto, a.tappe, a.motivo, a.forza)
    for riga in righe:
        print(riga)


if __name__ == "__main__":
    main()
