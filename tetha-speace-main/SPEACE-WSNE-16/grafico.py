"""Confronto fra i due ordini dei cambi."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["gruppi"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="565",viewBox="0 0 1060 565")
ink = "#142f48"

def box(x,y,w,h,fill):
    ET.SubElement(svg,"rect",x=str(x),y=str(y),width=str(w),height=str(h),fill=fill,rx="3")

def label(x,y,s,size=16,color=ink,bold=False):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":"700" if bold else "400"}).text=s



box(0,0,1060,565,"#f7fafc")
label(30,43,"Quanto errore rimane quando una regola ritorna?",26,bold=True)
label(30,76,"WSNE-16   /   MSE dopo la scelta del modulo e prima degli aggiornamenti. Valori più bassi sono migliori.",17)
label(30,122,"Strategia",18,bold=True)
label(352,122,"Cambia prima il prodotto",18,bold=True)
label(710,122,"Cambia prima la media",18,bold=True)
max_mse = max(x["before"+f]["mean"] for x in results.values() for f in ("PM","MP"))
names = ["Nessuna espulsione","Uso meno recente","Uso meno frequente","Costo di riapprendimento","Utilità storica","Combinazione adattiva"]
for i,(g,name) in enumerate(zip(("KEEP","LRU","LFU","COST","UTIL","MIX"),names)):
    y = 154+i*55
    label(30,y+18,g,16,bold=True)
    label(98,y+18,name)
    for x,f in ((352,"PM"),(710,"MP")):
        m = results[g]["before"+f]["mean"]
        box(x,y,230,24,"#e1e9ef")
        box(x,y,230*m/max_mse,24,"#07796f" if f=="PM" else "#375d91")
        label(x+243,y+18,f"{m:.5f}".replace(".",","),16,bold=True)
label(30,506,"Ogni colonna comprende 240 ritorni per strategia. Le barre condividono la stessa scala a partire da zero.",16)
label(30,537,"Ogni rete dispone di due posti per conservare le versioni precedenti di tre funzioni.",16)
ET.indent(svg)
Path("ritorni.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("ritorni.svg")
