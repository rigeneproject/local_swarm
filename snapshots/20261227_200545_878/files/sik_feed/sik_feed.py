"""Strumento del nodo per la bacheca tra nodi SIK. NON MODIFICARE QUESTO FILE.

Uso, dalla cartella sik_feed:
    python sik_feed.py stato       che cosa c'e' e che cosa manca
    python sik_feed.py leggi       scarica il feed e mette le note nuove in arrivi/ (elenco in ARRIVI.md)
    python sik_feed.py controlla   controlla bozza/nota.json
    python sik_feed.py pubblica    solo con il nulla osta del Moderatore: invia la nota e verifica che sia nel feed
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sik_registrazione" / "strumenti"))
import sik_feed_core  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(sik_feed_core.main(sys.argv[1:]))
