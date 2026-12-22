#!/bin/sh
# Avvio dello swarm cerebrale su Linux e macOS: sh avvia.sh   (le opzioni sono quelle di avvia.py)
cd "$(dirname "$0")" || exit 1
command -v python3 >/dev/null 2>&1 || { echo "Python 3 non trovato: serve la versione 3.10 o piu' recente."; exit 1; }
exec python3 avvia.py "$@"
