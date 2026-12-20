"""Confronto fra coesistenza e occupazione dei posti."""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

results = json.loads(Path("statistiche.json").read_text(encoding="utf-8"))["gruppi"]
svg = ET.Element("svg",xmlns="http://www.w3.org/2000/svg",width="1060",height="630",viewBox="0 0 1060 630")
ink = "#142f48"

def box(x,y,w,h,fill):
    ET.SubElement(svg,"rect",x=str(x),y=str(y),width=str(w),height=str(h),fill=fill,rx="3")

def label(x,y,s,size=16,color=ink,bold=False):
    ET.SubElement(svg,"text",x=str(x),y=str(y),fill=color,**{
        "font-family":"Segoe UI, sans-serif","font-size":str(size),
        "font-weight":"700" if bold else "400"}).text=s


peaks = {}
with open("conferma.jsonl",encoding="utf-8") as file:
    for line in file:
        trial = json.loads(line)
        g = trial["group"]
        peaks[g] = max(peaks.get(g,0),max(a["peak"] for a in trial["rows"]))
box(0,0,1060,630,"#f7fafc")
label(30,43,"Quante competenze convivono entro il budget?",26,bold=True)
label(30,75,"WSNE-15    /    30 traiettorie per gruppo    /    Copie archiviate da 883 pesi ciascuna",17)
label(30,120,"Flusso ordinario",18,bold=True)
label(355,120,"Coppie conservate  ↑",18,bold=True)
label(718,120,"Pesi extra al picco",18,bold=True)
label(30,425,"Falso segnale di novità",18,bold=True)
names = ["Cinque posti disponibili","Solo limite di due posti","Maturazione","Maturazione e fusione","Un solo posto con fusione",
         "Maturazione","Maturazione e fusione"]
for i,(g,name) in enumerate(zip(("U5","B2","M2","F2","F1","T2","G2"),names)):
    dual = round(30*results[g]["dual"]["mean"])
    y = 145+51*i+52*(i>=5)
    label(30,y+18,g,17,bold=True)
    label(77,y+18,name)
    box(355,y,245,24,"#e1e9ef")
    box(355,y,245*dual/60,24,"#067b6b" if dual>=54 else "#a75222")
    label(615,y+18,f"{dual} / 60",16,bold=True)
    for j in range(5):
        box(718+j*39,y,32,24,"#356594" if j<peaks[g] else "#e1e9ef")
    label(928,y+18,str(883*peaks[g]),16,bold=True)
label(30,581,"Ogni riquadro blu rappresenta un posto occupato al picco, oltre ai 4735 pesi attivi della rete.",16)
label(30,607,"La prova di stress altera solo le etichette di supporto della somma al ciclo 4. I dati di addestramento restano puliti.",15)
ET.indent(svg)
Path("budget.svg").write_bytes(ET.tostring(svg,encoding="utf-8"))
ET.parse("budget.svg")
