#!/usr/bin/env bash
# FA-15: carica in un registro le immagini gia' provate (immagine-<arch>.tar.gz) e le unisce sotto un solo nome.
# Uso: pubblica_immagine.sh <nome locale> <nome nel registro> <versione>
# Lo usano sia la prova (registro locale) sia la pubblicazione (ghcr.io): stesso percorso, stessi comandi.
set -euo pipefail
log=$(mktemp)
trap 'if [ $? -ne 0 ]; then echo "::error::pubblicazione immagine: $(tail -c 2500 "$log" | sed "s/%/%25/g" | sed ":a;N;\$!ba;s/\n/%0A/g")"; fi' EXIT
locale=$1 remoto=$2 versione=$3
passo() { echo "+ $*" | tee -a "$log"; "$@" 2>&1 | tee -a "$log"; }
for arch in amd64 arm64; do
  gunzip -f -k "immagine-$arch.tar.gz"
  passo docker load -i "immagine-$arch.tar"
  passo docker tag "$locale" "$remoto:$versione-$arch"
  passo docker push "$remoto:$versione-$arch"
done
passo docker buildx imagetools create -t "$remoto:$versione" -t "$remoto:latest" "$remoto:$versione-amd64" "$remoto:$versione-arm64"
passo docker buildx imagetools inspect "$remoto:$versione"
grep -q "linux/amd64" "$log"
grep -q "linux/arm64" "$log"
