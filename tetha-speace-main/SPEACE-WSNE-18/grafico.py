"""Previsioni prima del ciclo."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["gruppi"]["MIX"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="668",viewBox="0 0 1060 668")
ink = "#142f48"

def box(x,y,w,h,fill):
    ET.SubElement(svg,"rect",x=str(x),y=str(y),width=str(w),height=str(h),fill=fill,rx="3")

def label(x,y,s,size=16,color=ink,bold=False):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":"700" if bold else "400"}).text=s




def line(x,y,x1,y1,color,thickness=1):
    ET.SubElement(svg,"line",x1=str(x),y1=str(y),x2=str(x1),y2=str(y1),stroke=color,
                  **{"stroke-width":str(thickness),"stroke-linecap":"round"})

def dot(x,y,c):
    ET.SubElement(svg,"circle",cx=str(x),cy=str(y),r="4",fill=c)


teal,blue,muted = "#047568","#345aa0","#52677c"
box(0,0,1060,668,"#f7fafc")
label(30,40,"Che probabilità riceve la funzione che cambierà?",25,bold=True)
label(30,70,"Previsioni REG registrate prima degli esempi del ciclo, sulle traiettorie MIX. Media di 30 prove per flusso.",16)
for f,top in (("STR",138),("IID",413)):
    label(30,top-28,"Sequenza strutturata" if f=="STR" else "Sequenza casuale",19,bold=True)
    for i,name in enumerate(("Periodo 3","Persistenza","Ritorno del periodo 3")):
        x = 95+310*i
        box(x,top,308,166,"#e1eef4" if i!=1 and f=="STR" else "#e8eee9")
        if f=="STR":
            label(x+12,top-7,name,14,muted)
    line(95,top+110.67,1023,top+110.67,"#b45d16",2)
    for y,t in [(0,"100%"),(110.67,"33%"),(166,"0%")]:
        label(34,top+y+5,t,14,muted)
    pts = []
    for i in range(30):
        x = 110+31*i
        y = top+166*(1-results[f"prob{i}{f}"]["mean"])
        pts.append((x,y))
        label(x-7,top+187,str(i+8),13,muted)
    for a,b in zip(pts,pts[1:]):
        line(*a,*b,teal if f=="STR" else blue,2)
    for a in pts:
        dot(*a,teal if f=="STR" else blue)
label(30,637,"Asse orizzontale in cicli. La linea arancione indica la probabilità uniforme di 1/3.",16,muted)
ET.indent(svg)
Path("regimi.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("regimi.svg")
