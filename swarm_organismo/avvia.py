"""Comandi dello swarm organismo (si lanciano dalla cartella principale del progetto):

  .venv\\Scripts\\python.exe -X utf8 swarm_organismo\\avvia.py misura INSIEME [--solo rapido|esperto] [--iniziale] [--volte 3]
  ...                                                       esperienza   risolve i compiti di esperienza e impara
  ...                                                       sonno        prova le modifiche sulle sentinelle e tiene le migliori
  ...                                                       ripristina GENERAZIONE
  ...                                                       vista        interfaccia su http://127.0.0.1:9093
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nucleo import compiti, sonno  # noqa: E402
from nucleo.epigenoma import INIZIALE, RADICE, scrivi  # noqa: E402
from nucleo.organismo import Organismo  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cosa", choices=["misura", "esperienza", "sonno", "ripristina", "vista"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--solo")
    ap.add_argument("--iniziale", action="store_true", help="usa il fenotipo di partenza, senza memoria")
    ap.add_argument("--volte", type=int, default=1, help="ripetizioni di ogni compito")
    ap.add_argument("--nome")
    a = ap.parse_args()
    if a.cosa == "vista":
        from interfaccia.server import servi
        return servi()
    org = Organismo()
    if a.cosa == "ripristina":
        org.epi.ripristina(int(a.arg))
        print("generazione in vigore:", org.epi.stato["generazione"])
        return 0
    if a.cosa == "misura":
        fen = json.loads(json.dumps(INIZIALE)) if a.iniziale or a.solo else org.epi.fenotipo
        if a.solo:
            fen["rotta"] = [a.solo]
        if a.iniziale or a.solo:
            fen["riflesso"] = False
        r = org.lotto(compiti.insieme(a.arg, a.volte), fen, titolo=f"Misura {a.arg}" + (f": solo {a.solo}" if a.solo else ": partenza" if a.iniziale else ""))
    elif a.cosa == "esperienza":
        r = org.lotto(compiti.insieme("esperienza"), titolo="Esperienza", impara=True)
        r["dati_lora"] = sonno.scrivi_dati(org)
    else:
        r = {"diario": sonno.dormi(org, compiti.insieme("sentinelle", org.genoma["sentinelle"]["volte"])), "generazione": org.epi.stato["generazione"], "fenotipo": org.epi.fenotipo}
    nome = a.nome or f"{a.cosa}_{a.arg or ''}{'_' + a.solo if a.solo else ''}_{time.strftime('%Y%m%d_%H%M%S')}"
    scrivi(RADICE / "risultati" / f"{nome}.json", r)
    print(json.dumps({k: v for k, v in r.items() if k not in ("esiti", "fenotipo")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
