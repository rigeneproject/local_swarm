"""Andamento della previsione e confronto per flusso."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["gruppi"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="774",viewBox="0 0 1060 774")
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
box(0,0,1060,774,"#f7fafc")
label(30,40,"Come cambia la previsione quando si invertono le priorità?",25,bold=True)
label(30,72,"REV    /    Previsione media di META prima di ricevere gli esempi, per il compito inizialmente più richiesto",16)
x0 = 112
dx = 70
def ypos(y):
    return 298-200*y
for y in (0,.25,.5,.75,1):
    line(95,ypos(y),990,ypos(y),"#d5dee9")
    label(35,ypos(y)+5,f"{y:.0%}",14,muted)
for i in range(13):
    x = x0+dx*i
    label(x-7,321,str(i+8),14,muted)
    r = results["META"][f"reale0_{i+8}REV"]["mean"]
    box(x-14,ypos(r),28,200*r,"#b7d3ec")
xchange = x0+5.5*dx
line(x0-17,ypos(.7),xchange,ypos(.7),"#b45d16",2)
line(xchange,ypos(.7),xchange,ypos(.1),"#b45d16",2)
line(xchange,ypos(.1),x0+12*dx+17,ypos(.1),"#b45d16",2)
points = [(x0+dx*i,ypos(results["META"][f"stima0_{8+i}REV"]["mean"])) for i in range(13)]
for a,b in zip(points,points[1:]):
    line(*a,*b,teal,3)
for p in points:
    dot(*p,teal)
label(992,321,"Ciclo",14,muted)
for x,name,color in [(94,"Previsione",teal),(317,"Frequenza osservata","#b7d3ec"),(619,"Probabilità generatrice","#b45d16")]:
    box(x,342,22,10,color)
    label(x+30,354,name,16)
label(30,403,"Errore al ritorno della regola, prima del riaddestramento",22,bold=True)
label(30,439,"Strategia",17,bold=True)
label(209,439,"REV   ·   priorità invertite",17,bold=True)
label(643,439,"IID   ·   domanda equiprobabile",17,bold=True)
maximum = max(g["before"+f]["mean"] for g in results.values() for f in ("REV","IID"))
for i,(g,d) in enumerate(results.items()):
    y = 459+37*i
    label(30,y+17,g,16,bold=True)
    for x,f,c in ((210,"REV",teal),(643,"IID",blue)):
        v = d["before"+f]["mean"]
        box(x,y,270,21,"#e1e9ef")
        box(x,y,270*v/maximum,21,c)
        label(x+286,y+17,f"{v:.5f}".replace(".",","),16,bold=True)
label(30,747,"MSE media sui 390 ritorni per strategia e flusso. Le barre partono da zero e condividono la stessa scala.",15,muted)
ET.indent(svg)
Path("domanda.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("domanda.svg")
