"""Grafico degli errori prima e dopo la sospensione."""
from pathlib import Path
import json

data = json.loads(Path("statistiche.json").read_text())["Media"]["metrics"]
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="950" height="510" viewBox="0 0 950 510">',
       '<title>Errore al rientro e intervalli bootstrap al 95%</title>',
       '<rect width="950" height="510" fill="white"/>',
       '<g font-family="Segoe UI, sans-serif" fill="#192c40">']
def text(x,y,s,size=15,weight=400,anchor="start"):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{s}</text>')
def line(x,y,end,v,color,width=1):
    out.append(f'<line x1="{x}" y1="{y}" x2="{end}" y2="{v}" stroke="{color}" stroke-width="{width}"/>')
def x(a):
    return 222+5300*a
text(30,36,"Errore al rientro dopo 16 visite senza ripasso",24,600)
text(30,65,"MSE sulle due funzioni sospese in prove separate. Le barre indicano gli intervalli bootstrap al 95%.")
for i in range(7):
    n=i*.02
    line(x(n),97,x(n),433,"#dbe1e6")
    text(x(n),456,f"{n:.2f}".replace(".",","),14,400,"middle")
before = x(data["B"]["uscita"]["mean"])
line(before,97,before,433,"#ba651f",2)
text(before,89,"Prima della pausa",13,600,"middle")
for i,(g,name) in enumerate(zip(data,["E2 da solo","EWC","EWC permutata","Synaptic Intelligence","SI permutata","Plasticità locale","Locale permutata","Uniforme"])):
    v = data[g]["rientro"]
    y = 120+i*42
    color = "#00796b" if g=="SI" else "#7b8998" if "-" in g else "#175d8e"
    text(28,y+5,name,15,600 if "-" not in g else 400)
    line(x(v["low"]),y,x(v["high"]),y,color,3)
    out.append(f'<circle cx="{x(v["mean"])}" cy="{y}" r="6" fill="{color}"/>')
    text(922,y+5,f'{v["mean"]:.5f}'.replace(".",","),15,600,"end")
text(28,491,"La linea arancione indica la MSE media comune prima della sospensione. Valori inferiori sono migliori.",14)
out.append("</g></svg>")
Path("rientro.svg").write_text("\n".join(out)+"\n",encoding="utf-8",newline="\n")
