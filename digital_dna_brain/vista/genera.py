"""Scrive vista/organismo_l1.html: la registrazione di alcune vite, senza server e senza rete.

python vista/genera.py [seme]
"""
import json
import pathlib
import sys

QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent))
import dna  # noqa: E402
import organismo  # noqa: E402

seme = int(sys.argv[1]) if len(sys.argv) > 1 else 5
g = dna.carica(QUI.parent / "genomi" / "l1.json")
vite = []
for nome, kw in (("Intatto", {}), ("Senza CROCE (fibre non crociate)", {"spenti": ["CROCE"]}),
                 ("Senza SENS (nessun olfatto)", {"spenti": ["SENS"]}), ("Senza FAME (nessuna spinta)", {"spenti": ["FAME"]})):
    r = organismo.vivi(g, seme, durata=180, cibi=3, traccia=True, **kw)
    vite.append({**r["traccia"], "nome": nome, "morto": r["energia"] == 0})
    print(nome, r["pasti"], "pasti,", r["vita"], "s")
pagina = (QUI / "modello.html").read_text(encoding="utf-8")
pagina = pagina.replace("/*DATI*/[]", json.dumps(vite, separators=(",", ":")))
pagina = pagina.replace("/*RUOLI*/{}", json.dumps({n: d["ruolo"] for n, d in g["geni"].items()}, ensure_ascii=False))
(QUI / "organismo_l1.html").write_text(pagina, encoding="utf-8", newline="\n")
print("scritto", QUI / "organismo_l1.html", len(pagina) // 1024, "KB")
