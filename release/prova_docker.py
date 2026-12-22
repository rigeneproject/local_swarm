#!/usr/bin/env python3
"""Prova l'immagine Docker con compose.yml come la userebbe chi la scarica (FA-15). Serve Linux con Docker.

Come prova.py: un finto Ollama sul PC, poi un compito completo dall'interfaccia. In piu' controlla l'isolamento.
Uso: python release/prova_docker.py <cartella con compose.yml>     (l'immagine deve essere gia' presente)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prova import CLIENT, Ollama, check, free_port  # noqa: E402

INSIDE = r"""
import os, pathlib, socket
def denied(f):
    try: f()
    except OSError: return True
    return False
print(os.getuid() != 0, denied(lambda: open("/app/swarm/server.py", "a")), denied(lambda: open("/x", "w")),
      denied(lambda: os.setuid(0)), not pathlib.Path("/var/run/docker.sock").exists(),
      "CapEff:\t0000000000000000" in open("/proc/self/status").read())
"""


def main():
    src = Path(sys.argv[1]).resolve()
    Ollama.models[:] = ["prova-a:latest", "prova-b:latest"]
    fake = ThreadingHTTPServer(("0.0.0.0", 0), Ollama)
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    port = free_port()
    with tempfile.TemporaryDirectory(prefix="swarm-docker-", ignore_cleanup_errors=True) as tmp:
        shutil.copy(src / "compose.yml", tmp)
        data = Path(tmp) / "dati"
        data.mkdir()
        env = dict(os.environ, SWARM_UID=str(os.getuid()), SWARM_GID=str(os.getgid()), SWARM_PORTA=str(port),
                   SWARM_OLLAMA=f"http://host.docker.internal:{fake.server_port}", SWARM_MODELLI="prova-a prova-b")

        def dc(*args, **kw):
            return subprocess.run(["docker", "compose", *args], cwd=tmp, env=dict(env, **kw), stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=120)

        def page():
            for _ in range(60):
                try:
                    return urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).read().decode("utf-8")
                except OSError:
                    time.sleep(0.5)
            return ""
        try:
            r = dc("up", "-d", "--pull", "never")
            ok = "<html" in page().lower()
            check(r.returncode == 0 and ok, "contenitore avviato e pagina raggiungibile" + ("" if ok else "\n" + r.stdout + dc("logs").stdout))
            check("Ollama risponde" in dc("logs").stdout, "Ollama del PC raggiunto dal contenitore")
            check(dc("port", "swarm", "8766").stdout.strip() == f"127.0.0.1:{port}", "porta aperta solo su questo PC")
            r = dc("exec", "-T", "swarm", "python", "-c", INSIDE)
            check(r.stdout.split() == ["True"] * 6, "utente normale, codice in sola lettura, nessun privilegio\n" + r.stdout)
            r = subprocess.run([sys.executable, "-c", CLIENT, str(port)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf-8", errors="replace", timeout=180)
            check(r.returncode == 0, "compito dall'interfaccia; siti estranei respinti" + (
                "\n" + r.stdout[-2000:] + dc("logs").stdout[-1500:] if r.returncode else ""))
            out = json.loads(r.stdout.strip().splitlines()[-1])
            check(out["auto"] is False and len(out["approvati"]) == 2 and not out["errori"], "approvazioni chieste al Moderatore")
            check(any("Controllo test superato" in s for s in out["sistema"]), "compito chiuso con i test superati")
            f = data / "workspace" / "somma" / "somma.py"
            check(f.is_file() and f.stat().st_uid == os.getuid(), "file sul PC, di proprieta' di chi ha avviato")
            stop = time.time()
            dc("down")
            check(time.time() - stop < 9, "arresto ordinato")
            sessions = sorted(p.name for p in (data / "sessions").glob("session_*.json"))
            dc("up", "-d", "--pull", "never")
            check("<html" in page().lower() and sorted(p.name for p in (data / "sessions").glob("session_*.json")) == sessions,
                  "sessione ritrovata dopo il riavvio")
            dc("down")
            locked = Path(tmp) / "dati"
            locked.chmod(0o555)
            r = dc("run", "--rm", "--pull", "never", "swarm")
            locked.chmod(0o755)
            check(r.returncode != 0 and "SWARM_UID" in r.stdout, "cartella non scrivibile: errore spiegato\n" + r.stdout[-500:])
        finally:
            dc("down", "-v")
    print("PROVA DOCKER SUPERATA", os.uname().machine)


if __name__ == "__main__":
    main()
