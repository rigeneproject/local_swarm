"""Grafico vettoriale dei cicli con scale condivise, senza dipendenze esterne."""
from pathlib import Path
import json
import math

stats = json.loads(Path("statistiche.json").read_text())
colors = {"U":"#787d89","F":"#145b91","L":"#b3421a"}
def series(env,g):
    return [stats[env][g]["ID"+str(i)]["mean"] for i in range(1,11)]

top = math.ceil(100*max(max(series(e,g)) for e in ("shift","uniform") for g in colors))/100
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="498" viewBox="0 0 1040 498" role="img">',
       '<title>Errore medio sulle cinque funzioni al termine di ciascun ciclo</title>',
       '<rect width="100%" height="100%" fill="white"/>',
       '<g font-family="Segoe UI, sans-serif" fill="#192c40">']

def text(x,y,s,size=14,anchor="start",weight=400):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{s}</text>')

def line(x,y,x2,y2,color,width=1):
    out.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')

text(30,35,"Errore sull’intero dominio dopo ciascun ciclo",24,weight=600)
text(30,61,"MSE medio su cinque funzioni e dieci semi. Le due scale sono identiche. Valori più bassi sono migliori.",15)
for x,g,name in [(32,"U","U   Miscela fissa"),(305,"F","F   Regolatore congelato"),(665,"L","L   Adattamento continuo")]:
    line(x,91,x+30,91,colors[g],3)
    text(x+40,96,name,16)
for start,env,label in [(80,"shift","Distribuzione variabile"),(590,"uniform","Controllo uniforme")]:
    text(start,137,label,18,weight=600)
    def x(i):
        return start+i*44
    def y(v):
        return 398-220*v/top
    if env=="shift":
        for i,col in [(2.5,"#e2eef6"),(4.5,"#f9e8dc")]:
            out.append(f'<rect x="{x(i)}" y="178" width="88" height="220" fill="{col}"/>')
    for j in range(5):
        val = j*top/4
        line(start,y(val),x(9),y(val),"#cfd7df")
        text(start-8,y(val)+4,f"{val:.3f}".replace(".",","),12,"end")
    for i in range(10):
        text(x(i),421,i+1,14,"middle")
    line(x(3.5),166,x(6.5),166,"#67448f",3)
    text(x(5),160,"Pausa del seno",12,"middle")
    for g,col in colors.items():
        vals = series(env,g)
        points = " ".join(f"{x(i)},{y(v):.2f}" for i,v in enumerate(vals))
        dash = 'stroke-dasharray="6 4"' if g=="U" else ""
        out.append(f'<polyline points="{points}" fill="none" stroke="{col}" stroke-width="2.6" {dash}/>')
        for i,v in enumerate(vals):
            out.append(f'<circle cx="{x(i)}" cy="{y(v)}" r="3.3" fill="{col}"><title>{g} · ciclo {i+1} · {v:.5f}</title></circle>')
text(30,456,"A sinistra gli esempi provengono da [0, 0.5]² nei cicli 4–5 e da [0.5, 1]² nei cicli 6–7.")
text(30,480,"Nei cicli 5–7 sono disponibili soltanto i ricordi del seno. Le misure includono sempre tutte e cinque le funzioni.")
out.append("</g></svg>")
Path("cicli.svg").write_text("\n".join(out)+"\n",encoding="utf-8",newline="\n")
