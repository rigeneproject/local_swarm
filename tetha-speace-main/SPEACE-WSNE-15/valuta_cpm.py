"""Valutazione opzionale e offline di CPM01. Nessun invio o prenotazione."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
def run(*args):
    return subprocess.run([sys.executable,"-B",*args],cwd=root,text=True,
                          capture_output=True,check=True)

tests = run("-m","unittest","-q")
benchmark = run("benchmark.py").stdout.splitlines()
assert benchmark==(root/"results.csv").read_text().splitlines()
sys.dont_write_bytecode = True
sys.path.insert(0,str(root))
import cpm

example = json.loads((root/"example.json").read_text())
normal = cpm.run(example,1000)
stale = cpm.run(example,now=1100)
assert normal["candidate"]=="notebook" and stale["status"]=="DEFER"
# Caso sintetico che separa memoria libera del nodo e budget dei pesi.
job = {"role":"wsne","private":True,"max_eta_s":30,"extra_mib":883*4/2**20}
node = dict(id="fixture",model="FG",local=True,veto=False,timestamp=1000,
            free_mib=1,wait_s=0,profiles={"wsne":dict(seconds=1,quality=1,joules=1)})
def proposal():
    return cpm.propose(job,[node],{("fixture","FG","wsne")},{},now=1000,mode="bounded")
rows = []
for occupied in range(3):
    decision = proposal()
    assert decision["status"]=="PROPOSAL"
    rows.append(dict(occupied=occupied,cpm=decision["status"],fits_F2=4735+883*(occupied+1)<=6501))
node["free_mib"] = .001
assert proposal()["excluded"]=={"fixture":"memory"}
output = dict(sha256=hashlib.sha256((root/"cpm.py").read_bytes()).hexdigest(),
              unittest=tests.stderr.strip().splitlines()[-1],benchmark=benchmark,
              demo=normal["candidate"],stale=stale["status"],synthetic=rows,
              low_memory=proposal()["status"])
Path("cpm_verifica.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8",newline="\n")
