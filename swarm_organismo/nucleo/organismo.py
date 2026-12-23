"""Il ciclo di lavoro: riflesso -> modello rapido -> modello esperto, con il verificatore come unico giudice.

Il lavoro va a lotti per livello: prima tutto al modello rapido, poi si spegne e i soli compiti falliti passano
all'altro. In VRAM c'e' un modello alla volta."""
from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import metabolismo, verificatore as V
from .epigenoma import RADICE, Epigenoma, scrivi
from .modello import Motore

SISTEMA = ("Sei un programmatore Python. Scrivi una sola funzione `f` che rispetta alla lettera la descrizione. Puoi usare solo la libreria "
           "standard (math, re, itertools, collections, functools). Rispondi solo con un blocco ```python, senza spiegazioni.")


def domanda(c, esempi: list[dict] = ()) -> str:
    casi = "\n".join(f"f({', '.join(map(repr, a))}) == {r!r}" for a, r in c.visibili)
    t = "".join(f"Problema simile gia' risolto (attento alle differenze):\n{x['testo']}\n```python\n{x['codice']}\n```\n\n" for x in esempi)
    return f"{t}{'Problema da risolvere:' + chr(10) if esempi else ''}{c.testo}\n\nEsempi:\n{casi}"


class Organismo:
    def __init__(self, radice: Path = RADICE, motori: dict | None = None, silenzioso: bool = False):
        self.radice, self.genoma = radice, json.loads((RADICE / "genoma" / "genoma.json").read_text("utf-8"))
        self.epi, self.vivo, self.silenzioso = Epigenoma(radice), radice / "vivo", silenzioso
        self.vivo.mkdir(parents=True, exist_ok=True)
        self._lk, self._stato = threading.Lock(), {}
        lim = self.genoma["limiti"]
        # valore fisso, misurato a GPU fredda: letto subito dopo un lavoro sale a 24-28 W e falsa i confronti
        self.fondo = lim["fondo_gpu_w"]
        self.motori = motori or {n: Motore(n, m, self.vivo / f"{n}.log", paralleli=m["paralleli"], sonno_s=lim["secondi_prima_del_sonno"]) for n, m in self.genoma["modelli"].items()}

    # --- osservazione: l'interfaccia legge questi file
    def evento(self, tipo: str, **d):
        with self._lk:
            with open(self.vivo / "eventi.jsonl", "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"t": round(time.time(), 1), "tipo": tipo, **d}, ensure_ascii=False) + "\n")
        if not self.silenzioso and tipo in ("fase", "attesa", "lotto", "sonno"):
            print(f"[{tipo}] " + " ".join(f"{k}={v}" for k, v in d.items()), flush=True)

    def stato(self, scrivi_ora: bool = True, **d):
        with self._lk:
            self._stato |= d
            if scrivi_ora:
                scrivi(self.vivo / "stato.json", self._stato | {"aggiornato": time.time(), "generazione": self.epi.stato["generazione"]})

    # --- un tentativo
    def _tenta(self, liv: str, c, fen: dict, storia: list, esempi) -> dict:
        t0 = time.monotonic()
        self._cella(c.id, liv)
        r = self.motori[liv].chiedi(storia, pensiero=fen["pensiero"].get(liv, 0), adattatore=fen["adattatori"].get(liv))
        lim = self.genoma["limiti"]
        cod = V.estrai(r["testo"])
        ev = V.esegui(cod, c.visibili, lim["verifica_secondi"], lim["verifica_memoria_mb"])
        passo = {"livello": liv, "codice": cod, "ok": ev["ok"], "riscontro": "" if ev["ok"] else V.riscontro(c.visibili, ev),
                 "token_in": r["token_in"], "token_out": r["token_out"], "secondi": round(time.monotonic() - t0, 2)}
        passo["nascosti_ok"] = ev["ok"] and V.esegui(cod, c.nascosti, lim["verifica_secondi"], lim["verifica_memoria_mb"])["ok"]
        self.evento("tentativo", compito=c.id, livello=liv, ok=ev["ok"], token=r["token_out"], secondi=passo["secondi"], riscontro=passo["riscontro"][:200])
        return passo

    def _cella(self, cid, v):
        with self._lk:
            self._stato.setdefault("celle", {})[cid] = v
        self.stato()

    def lotto(self, compiti: list, fen: dict | None = None, titolo: str = "", impara: bool = False) -> dict:
        """Risolve un gruppo di compiti con un fenotipo. Con impara=True salva episodi e abilita' (solo esperienza)."""
        fen = fen or self.epi.fenotipo
        lim = self.genoma["limiti"]
        metabolismo.aspetta_via_libera(lim, lambda t: (self.evento("attesa", testo=t), self.stato(fase=t)))
        esiti = {c.id: {"id": c.id, "famiglia": c.famiglia, "risolto": False, "visibili": False, "livello": None, "codice": None, "passi": []} for c in compiti}
        self.stato(titolo=titolo, celle={c.id: "attesa" for c in compiti}, attivo=True, fase="riflesso", fenotipo=fen)
        self.evento("lotto", titolo=titolo, compiti=len(compiti))
        pids = lambda: [m.proc.pid for m in self.motori.values() if getattr(m, "proc", None)]     # noqa: E731
        try:
            with metabolismo.Misura(self.fondo, pids) as mis:
                aperti = []
                for c in compiti:
                    cod = self.epi.abilita(c.impronta) if fen["riflesso"] else None
                    if cod and V.esegui(cod, c.visibili)["ok"]:
                        ok = V.esegui(cod, c.nascosti)["ok"]
                        esiti[c.id] |= {"risolto": ok, "visibili": True, "livello": "riflesso", "codice": cod}
                        self._cella(c.id, "risolto" if ok else "errato")
                    else:
                        aperti.append(c)
                for liv in fen["rotta"]:
                    turno = [c for c in aperti if liv not in fen["silenziati"].get(c.famiglia, [])]
                    if not turno:
                        continue
                    self.stato(fase=liv)
                    avvio = self.motori[liv].accendi()
                    self.evento("fase", livello=liv, compiti=len(turno), avvio_s=round(avvio, 1))

                    def lavora(c, liv=liv):
                        storia = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": domanda(c, self.epi.simili(c.testo, fen["esempi"]) if fen["esempi"] else [])}]
                        for _ in range(fen["tentativi"][liv]):
                            p = self._tenta(liv, c, fen, storia, None)
                            esiti[c.id]["passi"].append(p)
                            if p["ok"]:
                                esiti[c.id] |= {"visibili": True, "risolto": p["nascosti_ok"], "livello": liv, "codice": p["codice"]}
                                break
                            storia = storia[:2] + [{"role": "assistant", "content": f"```python\n{p['codice'][:3000]}\n```"},
                                                   {"role": "user", "content": f"Il codice non supera la verifica.\n{p['riscontro']}\nCorreggilo: stesso formato di risposta."}]
                        e = esiti[c.id]
                        self._cella(c.id, "risolto" if e["risolto"] else "errato" if e["visibili"] else "fallito")
                    with ThreadPoolExecutor(getattr(self.motori[liv], "paralleli", 1)) as ex:
                        list(ex.map(lavora, turno))
                    self.motori[liv].spegni()
                    aperti = [c for c in aperti if not esiti[c.id]["visibili"]]
        finally:
            for m in self.motori.values():
                m.spegni()
            self.stato(attivo=False, fase="riposo")
        if impara:
            for c in compiti:
                if esiti[c.id]["livello"] != "riflesso":
                    self.epi.ricorda(c, esiti[c.id])
        es = list(esiti.values())
        r = {"titolo": titolo, "ora": time.strftime("%Y-%m-%d %H:%M:%S"), "compiti": len(es), "risolti": sum(e["risolto"] for e in es),
             "per_livello": {n: sum(e["risolto"] and e["livello"] == n for e in es) for n in ("riflesso", *fen["rotta"])},
             "token_out": {n: sum(p["token_out"] for e in es for p in e["passi"] if p["livello"] == n) for n in fen["rotta"]},
             "misure": mis.dati, "fondo_w": self.fondo, "fenotipo": fen}
        e_n = mis.dati["energia_netta_j"]
        r["j_per_risolto"] = round(e_n / r["risolti"], 1) if e_n and r["risolti"] else None
        self.evento("lotto", titolo=titolo, risolti=f"{r['risolti']}/{len(es)}", energia_j=e_n, secondi=mis.dati["secondi"])
        with open(self.vivo / "lotti.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return r | {"esiti": es}
