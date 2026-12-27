"""FA-01: custode del server dello swarm.

Tiene acceso swarm/server.py: se il server cade (errore, non una chiusura voluta) lo riavvia, e il server riprende
da solo sessione, coda dei progetti e proposte da memory/stato.json.

Avvio:      .venv\\Scripts\\python.exe swarm\\custode.py          (con finestra: Ctrl+C lo ferma)
            .venv\\Scripts\\pythonw.exe swarm\\custode.py         (senza finestra)
Arresto:    creare il file memory\\custode.stop (lo fa `avvio_automatico.ps1 -Ferma`): il custode chiude il server
            e termina. Il file viene tolto al prossimo avvio.

Regole: un solo server (se la porta risponde gia', il custode non parte); un riavvio dopo l'altro con attesa
crescente; dopo 5 cadute in 10 minuti si ferma e lo scrive nel registro, perche' un errore che si ripete va guardato.
Il custode non cambia permessi, non apre porte e non tocca l'avvio di Windows: quello lo decide il Moderatore.
Registro: sessions/custode.log (uscita del server compresa).
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
STOP_FILE = ROOT / "memory" / "custode.stop"
LOG = ROOT / "sessions" / "custode.log"
MAX_CRASHES, WINDOW_S = 5, 600


def too_many(crashes: list[float], now: float, limit: int = MAX_CRASHES, window: float = WINDOW_S) -> bool:
    """Troppe cadute ravvicinate? Tiene in `crashes` solo quelle dentro la finestra."""
    crashes[:] = [t for t in crashes if now - t <= window]
    return len(crashes) >= limit


def backoff_s(n: int) -> int:
    """Attesa prima del riavvio numero n (1, 2, ...): 3, 6, 12, 24, poi 30 secondi."""
    return min(30, 3 * 2 ** max(0, n - 1))


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex((host, port)) == 0


def log(text: str):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} [custode] {text}"
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass
    if sys.stdout:
        print(line, flush=True)


def solo_io(port: int) -> socket.socket | None:
    """Un custode solo per volta. Mentre il custode riavvia il server la porta resta chiusa per qualche secondo: chi
    in quel momento guarda solo la porta (l'attivita' pianificata) ne avvierebbe un secondo, e i due si conterebbero
    a vicenda le cadute. Il segno che un custode c'e' e' una porta di guardia tenuta occupata finche' vive."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if sys.platform == "win32":
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind(("127.0.0.1", port + 10000 if port + 10000 < 65536 else port - 10000))
        s.listen(1)
    except OSError:
        s.close()
        return None
    return s


def main() -> int:
    port = int(json.loads((BASE / "config.json").read_text(encoding="utf-8")).get("port", 8766))
    guardia = solo_io(port)
    if guardia is None:
        return 1                      # c'e' gia' un custode: esco in silenzio
    if port_open(port):
        log(f"la porta {port} risponde gia': un server e' acceso, non ne avvio un altro")
        return 1
    try:
        STOP_FILE.unlink()
    except OSError:
        pass
    python = Path(sys.executable).with_name("python.exe") if sys.platform == "win32" else Path(sys.executable)
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    crashes: list[float] = []
    while True:
        log(f"avvio il server sulla porta {port}")
        with LOG.open("a", encoding="utf-8") as out:
            child = subprocess.Popen([str(python), str(BASE / "server.py")], cwd=str(ROOT), stdout=out,
                                     stderr=subprocess.STDOUT, creationflags=flags)
            try:
                while child.poll() is None:
                    if STOP_FILE.exists():
                        log("richiesta di arresto: chiudo il server")
                        child.terminate()
                        try:
                            child.wait(15)
                        except subprocess.TimeoutExpired:
                            child.kill()
                        return 0
                    time.sleep(2)
            except KeyboardInterrupt:
                log("Ctrl+C: chiudo il server")
                child.terminate()
                return 0
        code = child.returncode
        if code == 0:
            log("il server si e' chiuso da solo senza errori: mi fermo anch'io")
            return 0
        now = time.time()
        crashes.append(now)
        if too_many(crashes, now):
            log(f"{MAX_CRASHES} cadute in {WINDOW_S // 60} minuti (ultimo codice {code}): mi fermo. "
                "Guarda l'errore qui sopra prima di riavviare.")
            return 2
        wait = backoff_s(len(crashes))
        log(f"il server e' caduto (codice {code}): lo riavvio tra {wait} s; coda e sessione riprendono dallo stato salvato")
        t_end = time.time() + wait
        while time.time() < t_end:
            if STOP_FILE.exists():
                log("richiesta di arresto durante l'attesa: non riavvio")
                return 0
            time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
