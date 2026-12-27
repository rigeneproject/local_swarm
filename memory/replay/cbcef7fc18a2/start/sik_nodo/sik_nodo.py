"""Strumento di registrazione del nodo SIK. NON MODIFICARE QUESTO FILE.

Uso, dalla cartella sik_nodo:
    python sik_nodo.py stato       che cosa c'e' e che cosa manca
    python sik_nodo.py verifica    controlla record e scheda di bozza/ e prova i tre file nel clone del SIK
    python sik_nodo.py pubblica    (fase 2, solo con il nulla osta del Moderatore) invia il ramo al SIK
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sik_registrazione" / "strumenti"))
import sik_nodo_core  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(sik_nodo_core.main(sys.argv[1:]))
