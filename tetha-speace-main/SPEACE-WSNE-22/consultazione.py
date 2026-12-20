"""Consultazione a posteriori sui costi delle intere traiettorie FG."""
import json
from pathlib import Path
from filtro import feasible
from esperimento22 import GROUPS,propose,hw


def consult():
    report = json.loads(Path('risultati.json').read_text())
    data = report['ALL']
    result = {}
    for group in GROUPS:
        m = data[group]["mean"]
        a = propose("WSNE22-"+group,m)
        item = a["ranking"][0]
        assert item["expected_s"]==m["seconds"] and item["estimated_j"]==m["joules"]
        expected = m["quality"]/(1+m["seconds"]/30+m["joules"]/3000)
        assert abs(item["score"]-expected)<1e-10
        result[group] = a
    direct = max(GROUPS,key=lambda g:result[g]["ranking"][0]["score"])
    safe = feasible(report)
    filtered = min(safe,default=None,key=lambda g:result[g]["ranking"][0]["estimated_j"])
    return dict(digest=hw.digest,advice=result,direct=direct,safe=safe,filtered=filtered)


if __name__=="__main__":
    result = consult()
    print(result["direct"],result["filtered"])
    Path("cpm22.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",newline="\n")
