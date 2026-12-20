"""Mappa delle decisioni DA, allineate per funzione e ciclo."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

records = {}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        trajectory = json.loads(line)
        if trajectory["group"]=="DA":
            for a in trajectory["rows"]:
                records.setdefault((a["c"],a["k"]),[]).append(a["gains"])
assert len(records)==54 and all(len(v)==30 for v in records.values())
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="855",viewBox="0 0 1060 855")
ET.SubElement(svg,"rect",width="1060",height="855",fill="#f7fafc")

def label(x,y,s,size=15,color="#132c46",anchor="start",bold=False):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),"text-anchor":anchor,
        "font-weight":"700" if bold else "400"}).text=s

label(30,40,"Come cambia la protezione SI nella rete dinamica",27,bold=True)
label(30,69,"WSNE-12    /    DA    /    Moltiplicatore medio prima degli aggiornamenti della visita, su 30 traiettorie",17)
label(30,102,"Ciclo",16,bold=True)
for c in range(1,13):
    label(212+72*(c-1),102,str(c),16,anchor="middle",bold=True)
for i,name in enumerate(("Nucleo condiviso","Moduli specialistici","Instradatore")):
    y0 = 138+222*i
    label(30,y0,name,19,bold=True)
    for k,task in enumerate(("Somma","Prodotto","Media quadratica","Differenza","Seno")):
        y = y0+12+34*k
        label(30,y+21,task,15)
        for c in range(1,13):
            x = 179+72*(c-1)
            change = (c,k) in [(5,1),(6,2),(10,2)]
            if (c,k) in records:
                m = np.mean(records[c,k],axis=0)[i]
                rgb = np.rint(np.array([227,244,242])*(1-m)+np.array([2,62,86])*m).astype(int)
                color = "#%02x%02x%02x"%tuple(rgb)
                value = f"{m:.2f}".replace(".",",")
                ink = "white" if m>.54 else "#102b40"
            else:
                color,value,ink = "#e3e7ed","—","#68798c"
            ET.SubElement(svg,"rect",x=str(x),y=str(y),width="66",height="29",rx="4",
                          fill=color,stroke="#d35b16" if change else "none",**{"stroke-width":"3"})
            label(x+33,y+20,value,15,ink,"middle")
label(30,806,"Bordo arancione = cambio di regola     /     Trattino = funzione sospesa     /     Tinta più scura = vincolo più forte",16)
label(30,835,"Il moltiplicatore varia tra 0 e 1. Prima della maturazione delle mappe SI la penalità effettiva è nulla.",15)
ET.indent(svg)
Path("controllo.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("controllo.svg")
