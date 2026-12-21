"""F2-13: il genoma dello swarm da riga di comando.

  python bench/genoma.py stato                      versione in vigore, impronta e ultime voci del registro
  python bench/genoma.py verifica                   controlla config.json e brain.json (tipi, intervalli, contratti)
  python bench/genoma.py parametri                  i parametri che una promozione puo' cambiare, con il valore di ora
  python bench/genoma.py promuovi --campagna NOME --motivo "..." percorso=valore [percorso=valore ...] [--prova]
  python bench/genoma.py ripristina [--impronta PREFISSO] [--motivo "..."]

Promozione: solo parametri regolabili e solo con una campagna F2-12 registrata che ha un'analisi con una decisione.
--prova controlla tutto e non scrive niente. Ripristino: senza --impronta torna alla versione prima dell'attuale.
Promozione e ripristino si rifiutano di scrivere se il server e' acceso: il server tiene la configurazione in
memoria e la riscriverebbe. Le impostazioni di sicurezza (workspace, percorsi, approvazione dei comandi, guardie,
autonomia) non fanno parte del genoma e questi comandi non le toccano.
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "swarm"))

from core import genome  # noqa: E402


def server_up(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def port_of(paths: genome.Paths) -> int:
    try:
        return int(json.loads(paths.config.read_text(encoding="utf-8")).get("port", 8765))
    except (OSError, ValueError, TypeError, AttributeError):
        return 8765


def show(rec: dict) -> str:
    camp = f", campagna {rec['campagna']['nome']}" if rec.get("campagna") else ""
    return (f"v{rec.get('n')}  {rec.get('data')}  {rec['impronta'][:12]}  {rec.get('origine')}{camp}"
            f"  {len(rec.get('cambi') or [])} cambi" + (f"  - {rec['motivo']}" if rec.get("motivo") else ""))


def parse_change(text: str) -> tuple[str, object]:
    if "=" not in text:
        raise genome.GenomeError(f"'{text}': serve percorso=valore")
    path, raw = text.split("=", 1)
    try:
        value = json.loads(raw)          # numeri, true/false/null, "testo tra virgolette"
    except ValueError:
        value = raw                      # testo semplice, per esempio il nome di un modello
    return path.strip(), value


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Genoma dello swarm (F2-13)")
    ap.add_argument("--root", default=str(ROOT), help="cartella dello swarm (per le prove)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stato")
    sub.add_parser("verifica")
    sub.add_parser("parametri")
    pr = sub.add_parser("promuovi")
    pr.add_argument("--campagna", required=True)
    pr.add_argument("--motivo", default="")
    pr.add_argument("--prova", action="store_true", help="controlla e non scrive")
    pr.add_argument("cambi", nargs="+", metavar="percorso=valore")
    rs = sub.add_parser("ripristina")
    rs.add_argument("--impronta", default=None)
    rs.add_argument("--motivo", default="")
    args = ap.parse_args(argv)
    root = Path(args.root)
    paths = genome.Paths.of(root)
    reg = genome.Registry(paths.store)
    try:
        if args.cmd == "verifica":
            cfg = json.loads(paths.config.read_text(encoding="utf-8"))
            brain = json.loads(paths.brain.read_text(encoding="utf-8"))
            errs = genome.validate(cfg, brain)
            for e in errs:
                print("ERRORE:", e)
            print("genoma valido, impronta " + genome.fingerprint(cfg, brain) if not errs
                  else f"genoma NON valido: {len(errs)} errori")
            return 1 if errs else 0
        if args.cmd == "stato":
            cfg, brain, _ = genome.load(paths)
            fp = genome.fingerprint(cfg, brain)
            last = reg.last()
            print(f"impronta dei file: {fp}")
            if last is None:
                print("registro vuoto: il genoma viene registrato al primo avvio del server")
            else:
                print("in registro: " + ("la stessa, " if last["impronta"] == fp else "DIVERSA (file cambiati dopo "
                      "l'ultima registrazione), ultima voce ") + show(last))
                for rec in reg.entries()[-8:]:
                    print("  " + show(rec))
            return 0
        if args.cmd == "parametri":
            cfg, brain, _ = genome.load(paths)
            for path in genome.adjustable(cfg, brain):
                holder, key, _, _ = genome.resolve(cfg, brain, path)
                print(f"{path} = {json.dumps(holder.get(key), ensure_ascii=False)}")
            return 0
        changes = dict(parse_change(c) for c in getattr(args, "cambi", []))
        if args.cmd == "promuovi" and args.prova:
            plan = genome.prepare(paths, changes, args.campagna, root)       # gli stessi controlli della promozione
            print(f"prova riuscita, niente scritto. Campagna {plan['proof']['nome']}: {plan['proof']['decisione']}")
            for d in plan["cambi"]:
                print(f"  {d['parametro']}: {json.dumps(d['da'], ensure_ascii=False)} -> "
                      f"{json.dumps(d['a'], ensure_ascii=False)}")
            return 0
        if server_up(port_of(paths)):
            print("RIFIUTATO: il server dello swarm e' acceso. Fermalo, ripeti il comando e riavvialo.")
            return 2
        if args.cmd == "promuovi":
            rec = genome.promote(paths, changes, args.campagna, args.motivo, root)
        else:
            rec = genome.restore(paths, args.impronta, args.motivo)
        print(("promosso: " if args.cmd == "promuovi" else "ripristinato: ") + show(rec))
        for d in rec.get("cambi") or []:
            print(f"  {d['parametro']}: {json.dumps(d['da'], ensure_ascii=False)} -> "
                  f"{json.dumps(d['a'], ensure_ascii=False)}")
        return 0
    except genome.GenomeError as e:
        print("RIFIUTATO:", e)
        return 1
    except (OSError, ValueError) as e:
        print("ERRORE:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
