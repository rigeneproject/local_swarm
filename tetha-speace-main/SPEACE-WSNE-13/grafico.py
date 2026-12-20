"""Esito dei 90 cambi per ciascuna condizione."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["gruppi"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1020",height="556",viewBox="0 0 1020 556")
ink = "#142f48"
colors = ["#087466","#d16a2a","#dce4ef"]

def box(x,y,w,h,fill):
    ET.SubElement(svg,"rect",x=str(x),y=str(y),width=str(w),height=str(h),fill=fill)

def label(x,y,s,size=16,color=ink,bold=False,anchor="start"):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),"text-anchor":anchor,
        "font-weight":"700" if bold else "400"}).text=s

box(0,0,1020,556,"#f8fafc")
label(34,44,"Quanti cambi di regola durano fino alla visita successiva?",26,bold=True)
label(34,77,"WSNE-13    /    90 cambi per configurazione    /    10 semi × 3 politiche × 3 eventi",17)
for x,name,color in zip((34,262,560),("Persistenti","Persi dopo il successo","Senza successo a 24 passi"),colors):
    box(x,103,17,17,color)
    label(x+26,117,name)
for i,(g,name) in enumerate(zip(("DA","RI","RP","RD","RA","FG"),("Controllo dinamico","Immediato","Progressivo","Differito","Adattivo","Moduli fissi"))):
    stats = results[g]
    success,persist = [round(90*stats[k]["mean"]) for k in ("successo","persistente")]
    y = 154+i*59
    label(34,y+23,g,17,bold=True)
    label(78,y+23,name,16)
    x = 241
    for j,n in enumerate((persist,success-persist,90-success)):
        box(x,y,7*n,34,colors[j])
        if n>=4:
            label(x+3.5*n,y+23,str(n),16,"white" if j<2 else ink,True,"middle")
        x += 7*n
    label(906,y+23,f"{persist} / 90",18,bold=True)
label(34,532,"Un cambio persistente soddisfa i criteri sia dopo 24 aggiornamenti sia prima del successivo riaddestramento.",16)
ET.indent(svg)
Path("persistenza.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("persistenza.svg")
