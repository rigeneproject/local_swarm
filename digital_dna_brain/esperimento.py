"""Esperimenti a condizioni appaiate: ogni seme vive in tutte le condizioni.

python esperimento.py calibra            semi di taratura (0-23), nessuna ipotesi
python esperimento.py prova              semi riservati, ipotesi lette da ipotesi/l1.json
python esperimento.py esplora            controlli a posteriori, su altri semi
python esperimento.py marca              a posteriori: memoria epigenetica o solo livello?
"""
import hashlib
import json
import pathlib
import random
import sys
from multiprocessing import Pool

import dna
import organismo

QUI = pathlib.Path(__file__).resolve().parent
GENOMA = QUI / "genomi" / "l1.json"
AMBIENTI = {"ricco": 4, "scarso": 2}


def condizioni(espr_media):
    c = {"intatto": {}}
    for g in ("CROCE", "SENS", "FAME", "PLAST", "FRENO"):
        c[f"senza {g}"] = {"spenti": [g]}
    c["epigenoma fermo"] = {"epi_fermo": True}
    c["segnali tagliati"] = {"segnali_tagliati": True}
    if espr_media:
        c["geni fissi alla media"] = {"espr_fissa": espr_media}
    return c


def _una(a):
    amb, nome, kw, seme = a
    g, kw = dna.carica(GENOMA), dict(kw)
    marca = kw.pop("marca_fissa", None)     # accessibilita' di FAME bloccata a questo valore
    if marca is not None:
        g["geni"]["FAME"]["epi"]["minimo"] = marca
        kw["epi_fermo"] = True
    r = organismo.vivi(g, seme, cibi=AMBIENTI[amb], **kw)
    t = r.pop("traccia", None)
    if t:
        k = t["geni"].index("FAME")
        r["marca_media"] = media([q["m"][k] for q in t["quadri"]])
    return amb, nome, seme, r


def corri(semi, cond, ambienti=AMBIENTI):
    lavori = [(a, n, kw, s) for a in ambienti for n, kw in cond.items() for s in semi]
    out = {}
    with Pool(8) as p:
        for amb, nome, seme, r in p.imap_unordered(_una, lavori, chunksize=4):
            out.setdefault(amb, {}).setdefault(nome, {})[seme] = r
    return out


def media(v):
    return sum(v) / len(v)


def confronto(d, seme=1, n=10000):
    """Media delle differenze appaiate, IC 95% bootstrap, p a due code per inversione dei segni."""
    rng = random.Random(seme)
    m = media(d)
    boot = sorted(media(rng.choices(d, k=len(d))) for _ in range(n))
    estremi = sum(abs(sum(x if rng.random() < 0.5 else -x for x in d)) >= abs(sum(d)) - 1e-9 for _ in range(n))
    return m, boot[int(0.025 * n)], boot[int(0.975 * n) - 1], (estremi + 1) / (n + 1)


def holm(ps):
    ordine, out, massimo = sorted(range(len(ps)), key=lambda i: ps[i]), [0.0] * len(ps), 0.0
    for r, i in enumerate(ordine):
        massimo = max(massimo, min(1.0, ps[i] * (len(ps) - r)))
        out[i] = massimo
    return out


def tabella(out):
    for amb, conds in out.items():
        print(f"\n[{amb}]")
        for nome in sorted(conds, key=lambda n: -media([r["pasti"] for r in conds[n].values()])):
            rr = list(conds[nome].values())
            print(f"  {nome:24s} pasti {media([r['pasti'] for r in rr]):6.2f}   vita {media([r['vita'] for r in rr]):6.1f} s"
                  f"   arrivati in fondo {sum(r['vita'] >= 299.9 for r in rr)}/{len(rr)}")


def media_geni(out):
    rr = [r for a in out.values() for r in a["intatto"].values()]
    g = dna.carica(GENOMA)["geni"]
    return {n: round(media([r["espr_media"][n] for r in rr]), 4) for n in g if g[n]["tipo"] == "funzione"}


def codice(*altri):
    """Impronta del modello; `altri` = script di prova e genomi da cui dipende l'esito."""
    h = hashlib.sha256()
    for f in ("dna.py", "cervello.py", "organismo.py", "genomi/l1.json", *altri):
        h.update((QUI / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def calibra():
    semi = range(24)
    base = corri(semi, {"intatto": {}})
    m = media_geni(base)
    print("media dei geni di funzione:", json.dumps(m))
    out = corri(semi, condizioni(m))
    tabella(out)
    print("\ncodice", codice())


def prova():
    ip = json.loads((QUI / "ipotesi" / "l1.json").read_text(encoding="utf-8"))
    if ip["codice"] != codice():
        sys.exit("RIFIUTATO: il codice o il genoma sono cambiati dopo la scrittura delle ipotesi")
    semi = range(ip["semi"][0], ip["semi"][1])
    out = corri(semi, condizioni(ip["espr_media"]))
    tabella(out)
    righe = []
    for h in ip["ipotesi"]:
        a, b = (out[h["ambiente"]][h[k]] for k in ("maggiore", "minore"))
        d = [a[s][h["misura"]] - b[s][h["misura"]] for s in semi]
        righe.append([h, media([r[h["misura"]] for r in a.values()]), *confronto(d)])
    print()
    esiti = []
    for (h, base, m, lo, hi, p), ph in zip(righe, holm([r[5] for r in righe])):
        ok = ph < ip["soglia_p"] and m >= ip["effetto_minimo"] * base
        contraria = ph < ip["soglia_p"] and m < 0
        esito = "confermata" if ok else "smentita, effetto contrario" if contraria else "non dimostrata"
        esiti.append({"id": h["id"], "esito": esito, "differenza": round(m, 3), "ic95": [round(lo, 3), round(hi, 3)],
                      "p_holm": round(ph, 5), "base": round(base, 3)})
        print(f"{h['id']} {h['maggiore']} > {h['minore']} ({h['ambiente']}, {h['misura']}): "
              f"{m:+.2f} su {base:.2f}, IC95 [{lo:.2f}, {hi:.2f}], p Holm {ph:.4f} -> {esito}")
    vite = {a: {n: {s: [r["pasti"], r["vita"]] for s, r in sorted(v.items())} for n, v in c.items()} for a, c in out.items()}
    (QUI / "risultati").mkdir(exist_ok=True)
    (QUI / "risultati" / "l1.json").write_text(json.dumps({"codice": codice(), "esiti": esiti, "vite": vite}, ensure_ascii=False),
                                               encoding="utf-8", newline="\n")


def esplora():
    """Controlli fatti dopo aver visto i risultati: indicano, non dimostrano. Semi 2000-2059."""
    solo = {"scarso": AMBIENTI["scarso"]}
    m = media_geni(corri(range(24), {"intatto": {}}, solo))
    print("media dei geni nel solo ambiente scarso (semi 0-23):", json.dumps(m))
    c = condizioni(m)
    c["FRENO spento, geni fissi"] = {"espr_fissa": {**m, "FRENO": 0.0}}
    c["FRENO spento, epi fermo"] = {"spenti": ["FRENO"], "epi_fermo": True}
    c = {n: c[n] for n in ("intatto", "geni fissi alla media", "epigenoma fermo", "senza FRENO",
                           "FRENO spento, geni fissi", "FRENO spento, epi fermo")}
    semi = range(2000, 2060)
    out = corri(semi, c, solo)
    tabella(out)
    o = out["scarso"]
    for x, y in (("intatto", "geni fissi alla media"), ("intatto", "epigenoma fermo"), ("senza FRENO", "intatto"),
                 ("senza FRENO", "FRENO spento, geni fissi"), ("senza FRENO", "FRENO spento, epi fermo")):
        d, lo, hi, p = confronto([o[x][s]["pasti"] - o[y][s]["pasti"] for s in semi])
        print(f"{x} - {y}: {d:+.2f} pasti, IC95 [{lo:.2f}, {hi:.2f}], p {p:.4f} (non corretto)")


def marca():
    """A posteriori: la marca epigenetica vale per la memoria o solo per il livello? Semi 3000-3099."""
    solo = {"scarso": AMBIENTI["scarso"]}
    rr = corri(range(24), {"intatto": {"traccia": True}}, solo)["scarso"]["intatto"].values()
    m = round(sum(r["marca_media"] * r["vita"] for r in rr) / sum(r["vita"] for r in rr), 4)
    print("accessibilita' media di FAME (semi 0-23, scarso):", m)
    semi = range(3000, 3100)
    out = corri(semi, {"intatto": {}, "marca al minimo": {"epi_fermo": True}, "marca alla media": {"marca_fissa": m},
                       "marca al massimo": {"marca_fissa": 1.0}}, solo)
    tabella(out)
    o = out["scarso"]
    for y in ("marca al minimo", "marca alla media", "marca al massimo"):
        d, lo, hi, p = confronto([o["intatto"][s]["pasti"] - o[y][s]["pasti"] for s in semi])
        print(f"intatto - {y}: {d:+.2f} pasti, IC95 [{lo:.2f}, {hi:.2f}], p {p:.4f} (non corretto)")


if __name__ == "__main__":
    {"calibra": calibra, "prova": prova, "esplora": esplora, "marca": marca}[sys.argv[1]]()
