"""Energia e qualità sui quattro stati di verifica."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("energia.json").read_text(encoding="utf-8"))["val"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="436",viewBox="0 0 1060 436")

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


def num(v,d):
    return f"{v:.{d}f}".replace(".",",")


box(0,0,1060,436,"#f5f8fa")
label(34,46,"Energia e precisione dei recuperi",29,ink,True)
label(34,78,"RTX 3060 Laptop   /   4 stati di verifica   /   144 visite per strategia   /   valori medi",17)
label(221,130,"Energia GPU (J)",18,ink,True)
label(652,130,"Errore quadratico medio",18,ink,True)
for i,(key,name) in enumerate([("FULL","24 passi"),("AUTO","AUTO"),("SIMPLE","SIMPLE"),("direct","Punteggio CPM")]):
    a = results[key]
    y = 158+54*i
    color = {"FULL":"#466881","AUTO":"#007866"}.get(key,"#aa502b")
    label(34,y+19,name,18,color,True)
    box(221,y,a["joules"]*284,24,color)
    label(232+a["joules"]*284,y+19,num(a["joules"],3))
    box(652,y,a["mse"]*27000,24,color)
    label(663+a["mse"]*27000,y+19,num(a["mse"],5))
x = 652+(results["FULL"]["mse"]+.005)*27000
line(x,143,x,362,ink,2)
label(34,401,"Valori più bassi sono preferibili su entrambi gli assi.",16)
label(652,401,"Linea scura  ·  limite di errore "+num(results["FULL"]["mse"]+.005,5),16)
ET.indent(svg)
Path("recuperi.svg").write_text(ET.tostring(svg,encoding="unicode")+"\n",encoding="utf-8",newline="\n")
