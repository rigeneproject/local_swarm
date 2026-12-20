"""Grafico vettoriale delle strategie di consolidamento e rilascio."""
import json
from pathlib import Path
import math

stats = json.loads(Path("statistiche.json").read_text())["variabile"]["metrics"]
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="510" viewBox="0 0 1040 510">',
       '<title>Conservazione, apprendimento e sostituzione delle risposte</title>',
       '<rect width="1040" height="510" fill="white"/>',
       '<g font-family="Segoe UI, sans-serif" fill="#192c40">']
def text(x,y,s,size=15,weight=400,anchor="start"):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{s}</text>')
def line(x,y,end,v,color,width=1):
    out.append(f'<line x1="{x}" y1="{y}" x2="{end}" y2="{v}" stroke="{color}" stroke-width="{width}"/>')
text(28,36,"Conservare le competenze e cambiare le risposte",25,600)
text(28,64,"Ambiente variabile · dieci semi e tre politiche per seme. Ogni colonna usa una propria scala.",15)
for j,(label,key) in enumerate([("B   Senza SI","B"),("S   SI sempre","S"),("G   SI sotto soglia","G"),("A   SI con rilascio","A")]):
    text(22,161+68*j,label,15,600)
    line(22,194+68*j,1012,194+68*j,"#dbe1e6")
for m,(field,title,caption) in enumerate([("rientro","Rientro dopo la pausa","MSE · minore è meglio"),
                                        ("passo24","Nuova regola a 24 passi","MSE · minore è meglio"),
                                        ("persistente","Sostituzione persistente","Quota · maggiore è meglio")]):
    start = 195+m*278
    top = 1 if m==2 else 1.08*max(v[field]["mean"] for v in stats.values())
    text(start,103,title,16,600)
    text(start,123,caption,13)
    for j,key in enumerate("BSGA"):
        for i,(mode,col) in enumerate([("F","#1e6187"),("E2","#ba4e23")]):
            y = 148+68*j+20*i
            value = stats[mode+key][field]["mean"]
            line(start,y,start+170,y,"#edf1f4",10)
            line(start,y,start+170*value/top,y,col,10)
            text(start+182,y+5,(f"{value:.5f}" if m!=2 else f"{value:.1%}").replace(".",","),14)
line(26,428,58,428,"#1e6187",10)
text(70,433,"F · regolatore congelato",15)
line(347,428,379,428,"#ba4e23",10)
text(392,433,"E2 · regolatore attivato da eventi",15)
text(25,473,"Il rientro riguarda seno e differenza assoluta. I tre cambi coinvolgono prodotto e media quadratica.",14)
text(25,495,"Una sostituzione persistente supera i criteri sia dopo 24 passi sia prima della visita successiva.",14)
out.append("</g></svg>")
Path("risultati.svg").write_text("\n".join(out)+"\n",encoding="utf-8",newline="\n")
