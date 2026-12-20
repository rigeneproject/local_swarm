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
colors = {"REG24":ink,"META":"#3377bd","OPEN":"#ac5914","HOME":"#8255ac","SEL":"#007962"}
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1120",height="714",viewBox="0 0 1120 714")
ET.SubElement(svg,"title").text = "Energia delle sequenze e saldo di un caso a quota variabile"
ET.SubElement(svg,"rect",width="1120",height="714",fill="#f7fafc")


def text(x,y,value,size=16,color=ink,weight=400,anchor="start"):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":str(weight),"text-anchor":anchor}).text=value


def line(x,y,x1,y1,color="#d8e2ea",width=1):
    ET.SubElement(svg,"line",x1=str(x),y1=str(y),x2=str(x1),y2=str(y1),
                  stroke=color,**{"stroke-width":str(width)})


def number(n,d=1):
    return f"{n:.{d}f}".replace(".",",")



text(44,55,"Quanto cambia la spesa quando varia il budget?",30,ink,700)
text(44,87,"RTX 3060 Laptop   /   37 cicli per sequenza   /   5 semi e 2 ambienti",18,muted)
text(44,137,"Energia media per sequenza (J)",19,ink,700)
for pos,name in [(782,"Entro budget"),(917,"Debito medio"),(1070,"MSE globale")]:
    text(pos,137,name,16,muted,anchor="end")
scale = 450/max(a["mean"]["joules"] for a in data.values())
for i,(g,color) in enumerate(colors.items()):
    m = data[g]["mean"]
    y = 172+37*i
    text(44,y,g,16,color,700)
    end = 133+scale*m["joules"]
    line(133,y-5,end,y-5,color,16)
    text(end+9,y,number(m["joules"]),16,ink,600)
    text(782,y,str(round(m["met"]*10))+"/10",16,anchor="end")
    text(917,y,number(m["debt"],2)+" J",16,anchor="end")
    text(1070,y,number(m["global_mse"],5),16,anchor="end")
budget = data["HOME"]["mean"]["budget"]
x = 133+budget*scale
line(x,149,x,335,"#ffffff",5)
line(x,149,x,335,ink,2)
text(x,357,"Budget "+number(budget)+" J",15,ink,600,"middle")
text(44,410,"Saldo cumulato a fine ciclo (J)",19,ink,700)
text(1068,410,"Esempio   /   seme 2401, flusso strutturato",16,muted,anchor="end")
series = {g:[a for a in rows if a["seed"]=="2401" and a["flow"]=="STR" and a["group"]==g]
          for g in ("OPEN","HOME","SEL")}
table = np.array([[float(a["closing_balance"]) for a in line_] for line_ in series.values()])
bottom = min(-5,5*np.floor(table.min()/5))
top = max(5,5*np.ceil(table.max()/5))


def X(c):
    return 102+(c-1)*26


def Y(j):
    return 601-(j-bottom)*145/(top-bottom)


for i,r in enumerate(series["HOME"]):
    ET.SubElement(svg,"rect",x=str(X(i+1)-13),y="452",width="26",height="155",
                  fill={"0.4":"#f5e6d8","0.5":"#e7edf3","0.65":"#d7efe6"}.get(r["share"],"#eef2f6"))
for tick in (bottom,0,top):
    line(89,Y(tick),1051,Y(tick),ink if tick==0 else "#cdd6df")
    text(78,Y(tick)+5,str(int(tick)),14,muted,anchor="end")
for c in [1,8,13,18,23,28,33,37]:
    text(X(c),628,str(c),14,muted,anchor="middle")
for i,(g,values) in enumerate(zip(series,table)):
    pts = " ".join(f"{X(c):.1f},{Y(v):.1f}" for c,v in enumerate(values,1))
    ET.SubElement(svg,"polyline",points=pts,stroke=colors[g],fill="none",
                  **{"stroke-width":"3","stroke-dasharray":["6 4","2 3","none"][i]})
    text(72+80*i,438,g,16,colors[g],700)
for c,label in [(10,"40%"),(15,"65%"),(20,"50%"),(25,"40%"),(30,"65%"),(35,"50%")]:
    text(X(c),442,label,14,muted,anchor="middle")
text(1054,650,"Ciclo",14,muted,anchor="end")
text(44,683,"Sotto zero la spesa supera il budget cumulato. Le fasce indicano la quota del costo pieno assegnata dal ciclo 8.",16,muted)
ET.indent(svg)
Path("costi.svg").write_text(ET.tostring(svg,encoding="unicode")+"\n",encoding="utf-8",newline="\n")
