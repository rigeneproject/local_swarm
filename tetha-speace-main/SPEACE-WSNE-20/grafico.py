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
colors = {"REG24":ink,"REG-A":"#3377bd","CAL-A":"#ac5914","ARB":"#8255ac","META":"#007962"}
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1120",height="644",viewBox="0 0 1120 644")
ET.SubElement(svg,"title").text = "Consumo cumulativo e precisione delle cinque strategie"
ET.SubElement(svg,"rect",width="1120",height="644",fill="#f7fafc")


def text(x,y,value,size=16,color=ink,weight=400,anchor="start"):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":str(weight),"text-anchor":anchor}).text=value


def line(x,y,x1,y1,color="#d8e2ea",width=1):
    ET.SubElement(svg,"line",x1=str(x),y1=str(y),x2=str(x1),y2=str(y1),
                  stroke=color,**{"stroke-width":str(width)})


def number(n,d=1):
    return f"{n:.{d}f}".replace(".",",")


text(44,55,"Quanto costa imparare per 37 cicli?",31,ink,700)
text(44,88,"RTX 3060 Laptop   /   10 traiettorie per strategia   /   media sui due ambienti",18,muted)
text(44,145,"Energia GPU cumulativa (J)",19,ink,700)
top = np.ceil(max(a["mean"]["joules"] for a in data.values())/50)*50


def X(c):
    return 88+525*c/37


def Y(j):
    return 515-330*j/top


for tick in np.arange(0,top+1,50):
    line(88,Y(tick),613,Y(tick))
    text(75,Y(tick)+6,str(int(tick)),15,muted,anchor="end")
for tick in (0,5,10,15,20,25,30,37):
    text(X(tick),540,str(tick),15,muted,anchor="middle")
text(613,565,"Ciclo",15,muted,anchor="end")
text(660,145,"Risultati per traiettoria",19,ink,700)
for pos,name in [(760,"J GPU"),(913,"Risparmio"),(1066,"MSE globale")]:
    text(pos,190,name,15,muted,anchor="end")
for i,(g,color) in enumerate(colors.items()):
    m = data[g]["mean"]
    arr = np.array([float(a["joules"]) for a in rows if a["group"]==g]).reshape(10,37)
    cum = np.r_[0,arr.mean(0).cumsum()]
    assert abs(cum[-1]-m["joules"])<1e-6
    pts = " ".join(f"{X(c):.1f},{Y(v):.1f}" for c,v in enumerate(cum))
    ET.SubElement(svg,"polyline",points=pts,stroke=color,fill="none",
                  **{"stroke-width":"3","stroke-dasharray":["none","8 5","3 4","12 3 2 3","none"][i]})
    y = 221+66*i
    line(660,y-6,682,y-6,color,4)
    text(692,y,g,16,color,700)
    text(760,y+24,number(cum[-1]),17,anchor="end")
    text(913,y+24,number(data[g]["saving"][0]*100)+"%" if i else "—",17,anchor="end")
    text(1066,y+24,number(m["global_mse"],5),17,anchor="end")
    line(660,y+35,1068,y+35)
text(44,608,"NVML misura la GPU intera. La MSE globale include le cinque funzioni ai cicli 5–37. Valori più bassi sono preferibili.",16,muted)
ET.indent(svg)
Path("costi.svg").write_text(ET.tostring(svg,encoding="unicode")+"\n",encoding="utf-8",newline="\n")
