"""Attivita' pianificate del nodo local-swarm-exp-01 sulla bacheca tra nodi SIK. Le lancia Windows, senza finestra.

    sik_feed_pianificato.py lettura     ogni minuto: riaccende lo swarm se e' spento; a nodo acceso legge il feed se nessuno lo legge da 5 minuti
    sik_feed_pianificato.py rapporto    alle 20:30: compone il rapporto del giorno e la sintesi (una scheda per nota,
                                        compilata dal modello locale e controllata: vedi sik_feed_sintesi.py)

Non pubblica mai: la pubblicazione resta legata al nulla osta del Moderatore. Scrive solo dentro swarm_ai.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sik_feed_core as c  # noqa: E402

REGISTRO = c.STATO_DIR / "registro_pianificato.log"
BLOCCO = c.STATO_DIR / "pianificato.lock"
WS_URL = "ws://127.0.0.1:8766/ws"


def annota(testo: str) -> None:
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    if REGISTRO.exists() and REGISTRO.stat().st_size > 400_000:
        righe = REGISTRO.read_text(encoding="utf-8", errors="replace").splitlines()[-1500:]
        REGISTRO.write_text("\n".join(righe) + "\n", encoding="utf-8")
    with REGISTRO.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {c._pulisci(testo)}\n")


def esegui(comando) -> tuple[int, str]:
    b = io.StringIO()
    with contextlib.redirect_stdout(b), contextlib.redirect_stderr(b):
        try:
            r = comando()
        except Exception as e:  # una corsa pianificata non deve mai fermarsi con una finestra d'errore
            return 1, f"errore: {type(e).__name__}: {e}"
    return r, b.getvalue().strip()


def tieni_acceso_lo_swarm() -> None:
    """Se il server dello swarm non risponde, avvia il custode (che lo tiene acceso). Rispetta l'arresto voluto:
    con il file memory/custode.stop (lo crea `avvio_automatico.ps1 -Ferma`) non riavvia nulla."""
    import socket
    import subprocess
    radice = c.RADICE
    try:
        porta = int(json.loads((radice / "swarm" / "config.json").read_text(encoding="utf-8")).get("port", 8766))
    except (OSError, ValueError):
        porta = 8766
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.5)
        if s.connect_ex(("127.0.0.1", porta)) == 0:
            return
    if (radice / "memory" / "custode.stop").exists():
        return
    pyw = radice / ".venv" / "Scripts" / "pythonw.exe"
    if not pyw.exists():
        annota("custode | non avviato: manca " + pyw.name)
        return
    base = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    for extra in (getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0), 0):
        try:
            subprocess.Popen([str(pyw), str(radice / "swarm" / "custode.py")], cwd=str(radice), creationflags=base | extra,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
            annota(f"custode | il server dello swarm non rispondeva sulla porta {porta}: custode avviato")
            return
        except OSError:
            continue
    annota("custode | il server dello swarm non risponde e non sono riuscito ad avviare il custode")


def lettura() -> int:
    tieni_acceso_lo_swarm()
    import sik_nodo_motore as motore
    d = motore.leggi_nodo()
    if not d["attivo"]:
        return 0                      # nodo spento dal fondatore, dall'interfaccia: nessuna lettura
    if time.time() - float(d["ultima_lettura"] or 0) < 290:
        return 0                      # ha gia' letto il server dello swarm (ogni 4 minuti): qui solo la rete di sicurezza
    r = motore.ciclo_lettura()
    if r.get("nuove") or not r.get("ok"):
        annota(f"lettura di riserva (il server dello swarm non leggeva) | ok={r.get('ok')} | nuove: {len(r.get('nuove', []))}")
    return 0 if r.get("ok") else 1


def stato_swarm() -> str:
    """«idle», un altro stato, oppure «spento» se il server non risponde."""
    try:
        import asyncio
        import websockets

        async def vai() -> str:
            async with websockets.connect(WS_URL, max_size=None, open_timeout=5) as ws:
                fine = time.time() + 8
                while time.time() < fine:
                    m = json.loads(await asyncio.wait_for(ws.recv(), timeout=8))
                    if m.get("type") in ("init", "state") and isinstance(m.get("state"), str):
                        return m["state"]
            return "?"
        return asyncio.run(vai())
    except Exception:
        return "spento"


def rapporto() -> int:
    import sik_feed_sintesi as sintesi
    esegui(c.cmd_leggi)
    try:
        dest, altrui, mie = c.componi_rapporto()
        feed = c.scarica_feed()
    except Exception as e:
        annota(f"rapporto | NON composto: {type(e).__name__}: {e}")
        return 1
    giorno = dest.stem
    esito = "nessuna nota nuova: sintesi non composta"
    if altrui:
        st = stato_swarm()
        if st not in ("idle", "spento"):
            esito = f"sintesi rimandata: lo swarm sta lavorando (stato {st}) e il modello locale e' occupato"
        else:
            import sik_nodo_motore as motore
            fine = time.time() + 600          # PC appena acceso: Ollama puo' non rispondere ancora, lo aspetto 10 minuti
            while not motore.modelli_locali() and time.time() < fine:
                time.sleep(20)
            try:
                f, ok, estratti, saltate = sintesi.esegui(giorno, altrui, feed)
                esito = f"sintesi {f.name}: {ok} note schedate e controllate, {estratti} non schedate dal modello, {saltate} non lavorate"
            except Exception as e:
                esito = f"sintesi NON composta: {type(e).__name__}: {e}"
    annota(f"rapporto | {dest.name} composto | note altrui {len(altrui)} | note del nodo {len(mie)} | {esito}")
    return 0


def main() -> int:
    modo = sys.argv[1] if len(sys.argv) == 2 else ""
    if modo not in ("lettura", "rapporto"):
        return 2
    c.STATO_DIR.mkdir(parents=True, exist_ok=True)
    blocco = BLOCCO.with_name(f"pianificato_{modo}.lock")     # un blocco per tipo: il rapporto dura a lungo
    if blocco.exists() and time.time() - blocco.stat().st_mtime < (300 if modo == "lettura" else 3000):
        return 0                      # un'altra corsa dello stesso tipo e' in piedi
    blocco.write_text(str(os.getpid()), encoding="utf-8")
    try:
        return lettura() if modo == "lettura" else rapporto()
    finally:
        blocco.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
