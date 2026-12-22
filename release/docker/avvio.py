"""Avvio dentro il contenitore (FA-15): prepara /dati, controlla Ollama e lascia il posto al server.

SWARM_OLLAMA    indirizzo di Ollama visto dal contenitore
SWARM_MODELLI   uno o due modelli: per tutte le aree e, volendo, per il Revisore
"""
import os
import shutil
import sys

import avvia

PORT = 8766     # fissa: quella pubblicata sul PC si cambia in compose.yml


def main():
    try:
        probe = avvia.DATA / ".prova"
        probe.write_text("")
        probe.unlink()
    except OSError:
        avvia.fail("la cartella dei dati non e' scrivibile dall'utente %d:%d.\n  Creala prima di avviare (mkdir dati) "
                   "e, su Linux, avvia con: SWARM_UID=$(id -u) SWARM_GID=$(id -g) docker compose up" % (os.getuid(), os.getgid()))
    shutil.copyfile(avvia.ROOT / "swarm" / "brain.json", avvia.BRAIN)      # sempre quello di questa versione
    cfg = avvia.prepare_config()
    cfg.update(port=PORT, ollama_host=os.environ.get("SWARM_OLLAMA") or "http://host.docker.internal:11434")
    avvia.write(avvia.CONFIG, cfg)
    names = os.environ.get("SWARM_MODELLI", "").split()
    if len(names) > 2:
        avvia.fail("SWARM_MODELLI accetta uno o due nomi.")
    if names:
        avvia.set_models(cfg, names)
    need, have = avvia.needed_models(cfg), avvia.installed_models(cfg["ollama_host"])
    if have is None:
        avvia.say("ATTENZIONE: Ollama non risponde su " + cfg["ollama_host"] + ". Deve essere acceso sul PC; su Linux "
                  "deve ascoltare anche per i contenitori (vedi LEGGIMI, «Docker»).")
    else:
        missing = [n for n in need if avvia.full(n) not in map(avvia.full, have)]
        for n in missing:
            avvia.say("ATTENZIONE: manca un modello. Sul PC: ollama pull " + n)
        if not missing:
            avvia.say("Ollama risponde e i modelli ci sono: " + ", ".join(need))
    avvia.say("Swarm pronto. Aprilo dal PC: http://127.0.0.1:8766 (o la porta scelta in compose.yml)")
    os.chdir(avvia.DATA)
    os.execv(sys.executable, [sys.executable, "-X", "utf8", str(avvia.ROOT / "swarm" / "server.py")])


if __name__ == "__main__":
    main()
