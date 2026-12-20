"""Replica delle verifiche in una nuova directory, senza alterare i registri."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

src = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--cpm",type=Path,help="Directory CPM01 per nuove misure GPU e simulazioni CPU")
args = parser.parse_args()
out = Path(tempfile.mkdtemp(prefix="WSNE19-"))
print(out,flush=True)


def run(script,*params):
    subprocess.run([sys.executable,src/script,*params],cwd=out,check=True)


if args.cpm:
    run("calibra19.py",args.cpm.resolve())
    run("esperimento19.py")
else:
    for name in ("conferma.jsonl","blocchi.jsonl","profili.json"):
        shutil.copyfile(src/name,out/name)
for name in ("verifica.py","verifica_energia.py","analisi.py","grafico.py"):
    run(name)
if not args.cpm:
    for name in ("energia.json","statistiche.json","recuperi.svg"):
        if (src/name).read_bytes()!=(out/name).read_bytes():
            raise ValueError(f"Risultati diversi in {name}")
    print("Replica identica.")
