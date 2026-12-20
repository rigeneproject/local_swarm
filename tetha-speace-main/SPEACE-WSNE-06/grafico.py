"""Intervalli appaiati per la misura primaria, su una scala simmetrica."""
import json
from pathlib import Path
import math

stats = json.loads(Path("statistiche.json").read_text())
pairs = ["E2-L","E2-I","E2-P","E2-F","E2-E0","E2-E5","L+-L","I+-I","E2+-E2"]
envs = ("libera","esclusa")
def result(e,k):
    return stats[e]["contrasts"][k]["score"]
mx = max(abs(result(e,k)[p]) for e in envs for k in pairs for p in ("low","high"))
limit = math.ceil(mx*1000)/1000
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="605" viewBox="0 0 1000 605">',
       '<title>Differenze di errore sui cicli 4–10</title>',
       '<rect width="1000" height="605" fill="white"/>',
       '<g font-family="Segoe UI, sans-serif" fill="#192c40">']
def text(x,y,s,size=15,anchor="start",weight=400):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{s}</text>')
def line(x,y,end,v,color,width=1):
    out.append(f'<line x1="{x}" y1="{y}" x2="{end}" y2="{v}" stroke="{color}" stroke-width="{width}"/>')
text(28,38,"Quanto cambia l’errore medio nei cicli 4–10?",25,weight=600)
text(28,68,"Differenze appaiate e intervalli bootstrap al 95%. A sinistra dello zero è migliore il primo gruppo.",16)
for j,k in enumerate(pairs):
    y = 149+j*45
    text(28,y+5,k.replace("-"," − "),16,weight=600)
    line(116,y+22,965,y+22,"#dfe5ec")
for e,middle,heading,color in zip(envs,(315,765),("Ripasso del seno consentito","Seno escluso dalla memoria attiva"),("#175d8e","#98461c")):
    text(middle,105,heading,18,"middle",600)
    def x(v):
        return middle+177*v/limit
    for v in (-limit,0,limit):
        line(x(v),123,x(v),531,"#58687b" if v==0 else "#ccd4dd")
        text(x(v),554,f"{v:.3f}".replace(".",","),14,"middle")
    for j,k in enumerate(pairs):
        data = result(e,k)
        y = 149+j*45
        line(x(data["low"]),y,x(data["high"]),y,color,3)
        out.append(f'<circle cx="{x(data["mean"])}" cy="{y}" r="5" fill="{color}"/>')
text(28,589,"L continuo   ·   I intermittente   ·   P permutato   ·   F congelato   ·   E evento con 0, 2 o 5 finestre di pausa   ·   + consolidamento",14)
out.append("</g></svg>")
Path("contrasti.svg").write_text("\n".join(out)+"\n",encoding="utf-8",newline="\n")
