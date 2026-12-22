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
l12 = dna.carica(QUI.parent / "genomi" / "l1_2.json")
# seme 69: vita vicina alla media di L1.2 (circa 160 s), scelta perche' attraversi piu' stagioni
STAGIONI = {"seme": 69, "cibi": organismo.CIBI, "stagioni": (6, 1, 60.0), "costo_moto": 1 / 50}
vite = []
for nome, gen, kw in (("L1 intatto", g, {}), ("L1 senza CROCE (fibre non crociate)", g, {"spenti": ["CROCE"]}),
                      ("L1 senza SENS (nessun olfatto)", g, {"spenti": ["SENS"]}),
                      ("L1 senza FAME (solo la spinta di base)", g, {"spenti": ["FAME"]}),
                      ("L1.2 in un mondo con stagioni (vita scelta, seme 69)", l12, STAGIONI)):
    r = organismo.vivi(gen, **{"seme": seme, "durata": 180, "cibi": 3, "traccia": True, **kw})
    vite.append({**r["traccia"], "nome": nome, "morto": r["energia"] == 0, "ricca": kw["stagioni"][0] if "stagioni" in kw else 0})
    print(nome, r["pasti"], "pasti,", r["vita"], "s")
pagina = (QUI / "modello.html").read_text(encoding="utf-8")
pagina = pagina.replace("/*DATI*/[]", json.dumps(vite, separators=(",", ":")))
pagina = pagina.replace("/*RUOLI*/{}", json.dumps({n: d["ruolo"] for n, d in g["geni"].items()}, ensure_ascii=False))
(QUI / "organismo_l1.html").write_text(pagina, encoding="utf-8", newline="\n")
print("scritto", QUI / "organismo_l1.html", len(pagina) // 1024, "KB")
