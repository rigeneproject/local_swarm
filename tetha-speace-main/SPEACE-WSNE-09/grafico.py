"""Matrice delle 20 condizioni. Le scale sono indipendenti fra pannelli."""
from pathlib import Path
import json

data = json.loads(Path("statistiche.json").read_text())["metrics"]
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="542" viewBox="0 0 1140 542">',
       '<title>Confronto fra maturazione e rilascio</title>',
       '<rect width="1140" height="542" fill="white"/>',
       '<g font-family="Segoe UI, sans-serif" fill="#192c40">']
def text(x,y,s,size=15,weight=400,anchor="start",color="#192c40"):
    out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>')
def num(v):
    return f"{v:.4f}".replace(".",",")

profiles = ["M1","M2","M3","T","W"]
text(28,38,"Quando consolidare e come rilasciare la protezione",25,600)
text(28,66,"Errore quadratico medio. Le celle più scure indicano errori minori nel rispettivo pannello.",16)
for j,(p,desc) in enumerate(zip(profiles,["1 visita · 0,04","2 visite · 0,04","3 visite · 0,04","2 visite · 0,02","2 visite · 0,06"])):
    text(28,176+j*51,p,16,600)
    text(66,176+j*51,desc,14)
for i,(field,title) in enumerate([("score","Regole correnti · cicli 5–12"),("rientro","Rientro dopo la pausa"),("ritorno","Regola ripristinata · +24")]):
    start = 181+i*317
    vals = [data[p+"-"+m][field]["mean"] for p in profiles for m in "KDPR"]
    text(start+150,104,title,17,600,"middle")
    for a,m in enumerate("KDPR"):
        x = start+a*75
        text(x+36,135,m,15,600,"middle")
        for j,p in enumerate(profiles):
            v = data[p+"-"+m][field]["mean"]
            z = (max(vals)-v)/(max(vals)-min(vals) or 1)
            rgb = [round(lo*(1-z)+hi*z) for lo,hi in zip((240,246,248),(9,85,91))]
            fill = "#%02x%02x%02x"%tuple(rgb)
            y = 146+j*51
            out.append(f'<rect x="{x}" y="{y}" width="72" height="48" rx="4" fill="{fill}"/>')
            text(x+36,y+30,num(v),15,600 if v==min(vals) else 400,"middle","white" if z>.53 else "#102d38")
    text(start+150,429,"Senza SI   "+num(data["B"][field]["mean"]),16,600,"middle")
text(28,472,"K   Mantiene       D   Elimina subito       P   Attenua in quattro visite       R   Attenua e può ripristinare",16,600)
text(28,504,"Le righe indicano le visite consecutive richieste e la soglia di errore. Medie su dieci semi e tre politiche E2.",15)
out.append("</g></svg>")
Path("maturazione.svg").write_text("\n".join(out)+"\n",encoding="utf-8",newline="\n")
