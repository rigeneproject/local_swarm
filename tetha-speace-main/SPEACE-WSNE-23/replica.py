"""Replica locale a partire dalle misure o da una nuova esecuzione."""
import argparse
import json
from pathlib import Path
from filtro import feasible
import shutil
import subprocess
import sys
import tempfile

src = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--cpm",type=Path,help="Directory CPM01 per una nuova esecuzione CUDA")
args = parser.parse_args()
out = Path(tempfile.mkdtemp(prefix="WSNE23-"))
print(out,flush=True)


def run(script,*params):
    subprocess.run([sys.executable,src/script,*params],cwd=out,check=True)


if args.cpm:
    run("esperimento23.py",args.cpm.resolve())
else:
    for name in ("sequenze.jsonl","hardware.json","cpm23.json"):
        shutil.copyfile(src/name,out/name)
run("analisi.py")
run("grafico.py")
if args.cpm:
    run("consultazione.py",args.cpm.resolve())
    run("verifica_rifiuto.py",args.cpm.resolve())
else:
    for name in ("risultati.json","cicli.csv","assenze.csv","previsioni.csv","diagnosi.csv","costi.svg"):
        if (src/name).read_bytes()!=(out/name).read_bytes():
            raise ValueError(f"Risultati diversi in {name}")
    print("Replica identica.")
results = json.loads((out/"risultati.json").read_text())["ALL"]
advice = json.loads((out/"cpm23.json").read_text())
assert advice["digest"]==json.loads((out/"hardware.json").read_text())["cpm_sha256"]
for g,item in results.items():
    p = item["mean"]
    a = advice["advice"][g]["ranking"][0]
    assert a["expected_s"]==p["seconds"] and a["estimated_j"]==p["joules"]
    assert abs(a["score"]-p["quality"]/(1+p["seconds"]/30+p["joules"]/3000))<1e-10
assert advice["direct"]==max(results,key=lambda g:advice["advice"][g]["ranking"][0]["score"])
safe = feasible(json.loads((out/'risultati.json').read_text()))
assert safe==advice['safe']
assert advice["filtered"]==min(safe,default=None,key=lambda g:results[g]["mean"]["joules"])
print("Controllo dei profili CPM01 superato.")
