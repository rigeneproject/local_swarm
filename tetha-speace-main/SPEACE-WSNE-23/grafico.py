"""Figura riepilogativa dalla telemetria di tutti i cicli."""
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

data = json.loads(Path("risultati.json").read_text())["ALL"]
with open("cicli.csv",newline="") as src:
    rows = list(csv.DictReader(src))
ink = "#142d46"
muted = "#54687c"
colors = {"REG24":ink,"SEL":"#3377bd","STEP":"#ac5914","LOCK":"#8255ac","REV":"#366d82","AUTO":"#007962"}
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1120",height="638",viewBox="0 0 1120 638")
ET.SubElement(svg,"title").text = "Conservazione prima del rientro e consumo GPU"
ET.SubElement(svg,"rect",width="1120",height="638",fill="#f7fafc")


def text(x,y,value,size=16,color=ink,weight=400,anchor="start"):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":str(weight),"text-anchor":anchor}).text=value


def line(x,y,x1,y1,color="#d8e2ea",width=1):
    ET.SubElement(svg,"line",x1=str(x),y1=str(y),x2=str(x1),y2=str(y1),
                  stroke=color,**{"stroke-width":str(width)})


def number(n,d=1):
    return f"{n:.{d}f}".replace(".",",")


text(43,53,"Conservazione e costo delle prove reversibili",31,ink,700)
text(43,88,"RTX 3060 Laptop   /   10 sequenze per metodo   /   37 cicli per sequenza",18,muted)
text(149,143,"Errore quadratico medio",19,ink,700)
text(690,143,"Energia GPU per sequenza",19,ink,700)
for pos,lab in [(150,"Ultimo ciclo attivo"),(357,"Prima del rientro")]:
    line(pos-4,175,pos+6,175,ink if pos>150 else "#9aabba",9)
    text(pos+15,181,lab,15,muted)
text(690,181,"Joule misurati da NVML",15,muted)
scale = 310/max(a["mean"][k] for a in data.values() for k in ("leaving","suspended"))
cost = 280/max(a["mean"]["joules"] for a in data.values())
for i,(g,color) in enumerate(colors.items()):
    m = data[g]["mean"]
    seq = [float(a["joules"]) for a in rows if a["group"]==g]
    assert len(seq)==370 and abs(sum(seq)/10-m["joules"])<1e-6
    y = 222+55*i
    text(43,y+6,g,18,color,700)
    a,b = [150+scale*m[k] for k in ("leaving","suspended")]
    line(150,y-9,a,y-9,"#9aabba",9)
    line(150,y+9,b,y+9,color,9)
    text(491,y-4,number(m["leaving"],5),15,muted)
    text(491,y+15,number(m["suspended"],5),15,color,700)
    end = 690+cost*m["joules"]
    line(690,y,end,y,color,15)
    text(end+12,y+6,number(m["joules"]),17,ink,600)
    line(43,y+28,1072,y+28)
text(43,566,"Il punto pieno misura l’errore prima di qualsiasi aggiornamento del ciclo di rientro. Un valore più basso è migliore.",16,muted)
text(43,598,"REG24 è il controllo a sforzo fisso. Il costo include l’intera sequenza di apprendimento e i test di ciclo.",16,muted)
ET.indent(svg)
Path("costi.svg").write_text(ET.tostring(svg,encoding="unicode")+"\n",encoding="utf-8",newline="\n")
