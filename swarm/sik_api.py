"""Sezione «Nodo SIK» dell'interfaccia: lo swarm come nodo local-swarm-exp-01 della bacheca tra nodi (feed_rss_sik).

Qui stanno solo le rotte HTTP e il giro periodico; la logica e' in sik_registrazione/strumenti/sik_nodo_motore.py.
Se quella cartella manca (per esempio nel pacchetto della release) la sezione risponde «non configurato» e basta.

Giro periodico, ogni 20 secondi: a nodo acceso, se dall'ultima lettura e' passato l'intervallo (4 minuti) legge il
feed; poi, se le proposte autonome sono accese e lo swarm e' fermo, prova una proposta (il motore rispetta tetto
giornaliero e intervallo minimo). Le chiamate ai modelli e alla rete girano in un thread, fuori dal ciclo del server.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parent.parent
STRUMENTI = ROOT / "sik_registrazione" / "strumenti"
motore = None
if (STRUMENTI / "sik_nodo_motore.py").exists():
    sys.path.insert(0, str(STRUMENTI))
    try:
        import sik_nodo_motore as motore  # noqa: E402
    except Exception:  # noqa: BLE001  la sezione non deve impedire l'avvio dello swarm
        motore = None

router = APIRouter(prefix="/sik")
lavoro = {"in_corso": "", "da": 0.0, "ultimo": None}      # un solo lavoro lungo per volta (proposta o prova)
blocco = asyncio.Lock()
stato_swarm = lambda: "idle"                               # noqa: E731  il server lo sostituisce con il suo stato vero
origine_locale = lambda origin, host: True                 # noqa: E731  il server passa il suo controllo FA-14


def _rifiuta(req: Request):
    """Le rotte che cambiano qualcosa valgono solo dalla pagina di questo server (stesso controllo del WebSocket)."""
    if not origine_locale(req.headers.get("origin"), req.headers.get("host")):
        return JSONResponse({"errore": "origine non ammessa"}, status_code=403)
    if motore is None:
        return JSONResponse({"errore": "nodo SIK non configurato su questo PC"}, status_code=404)
    return None


async def _lungo(nome: str, funzione, *args):
    if blocco.locked():
        return {"esito": "occupato", "motivo": f"il nodo sta gia' lavorando: {lavoro['in_corso']}"}
    async with blocco:
        lavoro.update(in_corso=nome, da=time.time())
        try:
            r = await asyncio.to_thread(funzione, *args)
        except Exception as e:  # noqa: BLE001
            r = {"esito": "errore", "motivo": f"{type(e).__name__}: {e}"}
        lavoro.update(in_corso="", ultimo={"nome": nome, "quando": time.strftime("%Y-%m-%d %H:%M:%S"),
                                           "esito": r.get("esito") if isinstance(r, dict) else None,
                                           "motivo": (r.get("motivo") if isinstance(r, dict) else "") or ""})
        return r


@router.get("/stato")
async def sik_stato(req: Request):
    if motore is None:
        return {"configurato": False}
    if not origine_locale(req.headers.get("origin"), req.headers.get("host")):
        return JSONResponse({"errore": "origine non ammessa"}, status_code=403)
    s = await asyncio.to_thread(motore.stato)
    return {"configurato": True, **s, "lavoro": lavoro, "swarm": stato_swarm()}


@router.get("/modelli")
async def sik_modelli():
    return {"modelli": await asyncio.to_thread(motore.modelli_disponibili) if motore else []}


@router.get("/chat")
async def sik_chat_storia():
    return {"messaggi": await asyncio.to_thread(motore.storia_chat) if motore else []}


@router.post("/imposta")
async def sik_imposta(req: Request):
    no = _rifiuta(req)
    if no:
        return no
    dati = await req.json()
    await asyncio.to_thread(lambda: motore.imposta(**(dati if isinstance(dati, dict) else {})))
    return await sik_stato(req)


@router.post("/leggi")
async def sik_leggi(req: Request):
    no = _rifiuta(req)
    return no or await asyncio.to_thread(motore.ciclo_lettura, True)


@router.post("/prova")
async def sik_prova(req: Request):
    """Fa scrivere al nodo una proposta fino all'ultimo controllo, senza pubblicarla."""
    no = _rifiuta(req)
    if no:
        return no
    if stato_swarm() != "idle":
        return {"esito": "non_avviata", "motivo": "lo swarm sta lavorando: il modello locale e' occupato"}
    asyncio.create_task(_lungo("bozza di prova (non pubblica)", motore.ciclo_proposta, True))
    return {"esito": "avviata"}


@router.post("/idea")
async def sik_idea(req: Request):
    no = _rifiuta(req)
    if no:
        return no
    dati = await req.json()
    return await asyncio.to_thread(motore.lascia_idea, str((dati or {}).get("testo", "")), "fondatore")


@router.post("/chat")
async def sik_chat(req: Request):
    no = _rifiuta(req)
    if no:
        return no
    dati = await req.json()
    return await asyncio.to_thread(motore.chat, str((dati or {}).get("messaggio", "")), str((dati or {}).get("modello", "")))


async def giro():
    """Il giro periodico del nodo. Parte con il server e non cade mai."""
    if motore is None:
        return
    await asyncio.sleep(15)
    while True:
        try:
            d = await asyncio.to_thread(motore.leggi_nodo)
            if d["attivo"] and time.time() - float(d["ultima_lettura"] or 0) >= d["intervallo_s"]:
                await asyncio.to_thread(motore.ciclo_lettura)
            if d["attivo"] and d["proposte_autonome"] and stato_swarm() == "idle" and not blocco.locked() \
                    and await asyncio.to_thread(motore.puo_proporre) is None:
                await _lungo("proposta autonoma", motore.ciclo_proposta)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(20)
