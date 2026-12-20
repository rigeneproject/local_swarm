"""Diagramma degli effetti marginali della protezione SI."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET


effects = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["Attivazione media sui quattro contesti"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",viewBox="0 0 1100 440",width="1100",height="440")
ET.SubElement(svg,"rect",width="100%",height="100%",fill="#f7f9fc")
ink,sub = "#102946","#48627e"

def label(x,y,s,size=16,color=ink,weight="400",align="start"):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":weight,"text-anchor":align}).text=s

def line(x,y,x2,y2,c,w):
    ET.SubElement(svg,"line",x1=str(x),y1=str(y),x2=str(x2),y2=str(y2),
                  stroke=c,**{"stroke-width":str(w),"stroke-linecap":"round"})

label(30,40,"Che cosa cambia attivando la SI su un blocco?",26,ink,"700")
label(30,70,"WSNE-11    /    Rete dinamica    /    Differenze medie sui quattro contesti di ciascun blocco",17,sub)
for i,name in enumerate(effects):
    label(30,171+82*i,name,18,ink,"600")
for j,(key,title,factor) in enumerate([("score","MSE globale",1),("rientro","MSE al rientro",1),
                                      ("persistente","Persistenza in punti %",100)]):
    center = 325+300*j
    label(center,115,title,18,ink,"600","middle")
    vals = [d[key] for d in effects.values()]
    bound = max(abs(v[t]*factor) for v in vals for t in ("low","high"))
    scale = 123/max(bound,1e-8)
    line(center,132,center,366,"#9baec0",1.5)
    for i,v in enumerate(vals):
        y = 161+82*i
        lo,m,hi = [v[t]*factor for t in ("low","mean","high")]
        c = "#087967" if (hi<0 if j<2 else lo>0) else "#ae4724" if (lo>0 if j<2 else hi<0) else "#576c89"
        line(center-130,y,center+130,y,"#dee6ed",1)
        line(center+lo*scale,y,center+hi*scale,y,c,4)
        ET.SubElement(svg,"circle",cx=str(center+m*scale),cy=str(y),r="7",fill=c,stroke="white")
        label(center,y+28,(f"{m:+.5f}" if j<2 else f"{m:+.1f}").replace(".",","),16,c,"600","middle")
label(30,395,"La linea verticale indica zero. Le scale sono indipendenti. Le barre mostrano gli intervalli bootstrap al 95%.",16,sub)
for x,name,c in [(30,"Favorevole","#087967"),(210,"Sfavorevole","#ae4724"),(410,"Intervallo che comprende zero","#576c89")]:
    label(x,423,name,16,c,"600")
ET.indent(svg)
Path("effetti.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("effetti.svg")
