"""Confronto fra disponibilità delle regole e accuratezza della lettura."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["gruppi"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="494",viewBox="0 0 1060 494")
ink = "#142f48"

def box(x,y,w,h,fill):
    ET.SubElement(svg,"rect",x=str(x),y=str(y),width=str(w),height=str(h),fill=fill,rx="3")

def label(x,y,s,size=16,color=ink,bold=False):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":"700" if bold else "400"}).text=s

box(0,0,1060,494,"#f7fafc")
label(30,43,"Conservare entrambe le regole e scegliere quale applicare",26,bold=True)
label(30,75,"WSNE-14    /    Esame a pesi congelati    /    Prodotto e media quadratica nei due contesti",17)
label(30,127,"Strategia",18,bold=True)
label(295,127,"Coesistenza su 60  ↑",18,bold=True)
label(667,127,"MSE bilanciata  ↓",18,bold=True)
for i,(g,name) in enumerate(zip(("S","P","E","A1","A16"),("Riscrittura","Media delle versioni","Contesto esplicito","Un esempio","Sedici esempi"))):
    stats = results[g]
    dual = round(30*stats["dual"]["mean"])
    mse = stats["bilanciata"]["mean"]
    y = 158+54*i
    label(30,y+18,g,17,bold=True)
    label(82,y+18,name)
    for x,v,c,s in [(295,dual/60,"#07796f",f"{dual} / 60"),(667,mse/.16,"#34629b",f"{mse:.5f}".replace(".",","))]:
        box(x,y,250,23,"#dfe8ef")
        box(x,y,250*v,23,c)
        label(x+262,y+18,s,16,bold=True)
label(30,448,"La media e la selezione esplicita leggono gli stessi pesi. Il criterio di coesistenza richiede due versioni distinte.",15)
label(30,474,"La MSE pesa allo stesso modo le quattro combinazioni di funzione e contesto. La scala di destra va da 0 a 0,16.",15)
ET.indent(svg)
Path("contesto.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("contesto.svg")
