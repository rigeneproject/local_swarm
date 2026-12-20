"""Co-instradamento invariante alla numerazione degli esperti."""
import json
from pathlib import Path
import numpy as np

mats={4:[],12:[]}
for row in map(json.loads,Path("conferma.jsonl").read_text().splitlines()):
    if row["group"]!="D0":
        continue
    for c in mats:
        p = row["probes"][str(c)]
        dominant = np.array(p["dominant"])
        mats[c].append(dominant[:,None]==dominant[None,:])
assert all(len(a)==30 for a in mats.values())
stats = json.loads(Path("statistiche.json").read_text())["metrics"]["D0"]
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="532" viewBox="0 0 1040 532">',
       '<title>D0 · Frequenza di condivisione del modulo dominante</title>',
       '<rect width="1040" height="532" fill="white"/>',
       '<g font-family="Segoe UI, sans-serif" fill="#192c40">']
def text(x,y,s,size=15,weight=400,anchor="start",color="#192c40"):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>')
text(28,38,"Quali funzioni scelgono lo stesso modulo?",25,600)
text(28,67,"D0 · Percentuale di traiettorie con lo stesso modulo dominante per due funzioni. Più scuro indica più condivisione.",16)
names = ["Somma","Prodotto","Media quad.","Differenza","Seno"]
for i,c in enumerate(mats):
    start=146+i*510
    matrix=np.mean(mats[c],axis=0)
    text(start-115,111,f"Ciclo {c}",19,600)
    text(start+20,111,f"Moduli dominanti distinti in media  {stats['distinct'+str(c)]['mean']:.2f}".replace(".",","),15)
    for j,name in enumerate(names):
        text(start-10,187+j*53,name,14,500,"end")
        text(start+35+j*72,143,["Somma","Prod.","Media","Diff.","Seno"][j],14,500,"middle")
        for k in range(5):
            x,y = start+k*72,155+j*53
            z=matrix[j,k]
            rgb = [round(lo*(1-z)+hi*z) for lo,hi in zip((240,246,248),(9,85,91))]
            fill = "#%02x%02x%02x"%tuple(rgb) if j!=k else "#f5f3ee"
            out.append(f'<rect x="{x}" y="{y}" width="69" height="50" rx="4" fill="{fill}"/>')
            text(x+34,y+31,"–" if j==k else f"{z:.0%}",16,500,"middle","white" if z>.53 and j!=k else "#102d38")
text(28,462,"Per ogni funzione si sceglie il modulo con peso medio maggiore su 512 punti separati dai dati di test.",15)
text(28,490,"Dieci semi e tre politiche E2. Al ciclo 12 il prodotto è invertito e la media quadratica è tornata alla regola originale.",15)
out.append("</g></svg>")
Path("moduli.svg").write_text("\n".join(out)+"\n",encoding="utf-8",newline="\n")
