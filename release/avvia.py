#!/usr/bin/env python3
"""Avvio dello swarm cerebrale su un PC qualunque (Windows, Linux, macOS). Usa solo la libreria standard.

  python avvia.py                       prepara cio' che manca, avvia il server e apre il browser
  python avvia.py --controlla           prepara e controlla soltanto; esce con 0 se Ollama e i modelli ci sono
  python avvia.py --scarica-modelli     scarica con Ollama i modelli che mancano (decine di GB), poi avvia
  python avvia.py --modelli CODER [REVISORE]   usa altri modelli Ollama, poi avvia
  python avvia.py --senza-browser       non apre il browser

Crea solo file dentro questa cartella: .venv (ambiente Python), swarm/config.json (impostazioni di questo PC),
workspace/, memory/, sessions/, snapshots/. Il server ascolta solo su 127.0.0.1.
"""
import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("SWARM_DATI") or ROOT)      # diversa solo nel contenitore (docker/avvio.py)
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
STAMP = VENV / ".dipendenze"
CONFIG = (DATA if DATA != ROOT else ROOT / "swarm") / "config.json"
TEMPLATE = ROOT / "swarm" / "config.modello.json"
BRAIN = (DATA if DATA != ROOT else ROOT / "swarm") / "brain.json"
MIN_PY = (3, 11)


def say(text=""):
    print(text, flush=True)


def fail(text):
    say("\nERRORE: " + text)
    sys.exit(1)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(str(tmp), str(path))


def prepare_env():
    req = ROOT / "requirements.txt"
    digest = hashlib.sha256(req.read_bytes() + str(ROOT).encode("utf-8")).hexdigest()
    if PY.is_file() and STAMP.is_file() and STAMP.read_text() == digest:
        return
    say("Preparo l'ambiente Python in .venv (solo la prima volta, serve internet)...")
    hint = " Su Debian e Ubuntu: sudo apt install python3-venv." if sys.platform.startswith("linux") else ""
    if subprocess.call([sys.executable, "-m", "venv", "--clear", str(VENV)]) != 0:
        fail("non riesco a creare l'ambiente Python." + hint)
    if subprocess.call([str(PY), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", str(req)]) != 0:
        fail("installazione delle dipendenze non riuscita: controlla la connessione e riprova.")
    STAMP.write_text(digest)


def prepare_config():
    """Impostazioni di questo PC. Se la cartella e' stata spostata, i percorsi si riportano qui."""
    here = str(DATA / "workspace")
    if not CONFIG.is_file():
        cfg = read(TEMPLATE)
    else:
        cfg = read(CONFIG)
        if Path(cfg.get("workspace") or "?").is_dir():
            return cfg
        say("La cartella di lavoro salvata non esiste piu': uso " + here)
    cfg.update(workspace=here, read_roots=[here], write_roots=[here])
    (DATA / "workspace").mkdir(exist_ok=True)
    write(CONFIG, cfg)
    return cfg


def agents_of(area):
    return [g for s in area.get("swarms", []) for g in s.get("agents", [])]


def set_models(cfg, names):
    """Il primo nome vale per tutte le aree, il secondo (se c'e') per il Revisore."""
    coder, reviewer = full(names[0]), full(names[-1])     # con ":latest", come li nomina Ollama
    brain = read(BRAIN)
    for p in cfg["agents"]:
        p["model"] = coder
    for area in brain["areas"]:
        for g in agents_of(area):
            if area["name"] == "Cervelletto":
                g["model"] = reviewer
            elif "model" in g:
                g["model"] = coder
    write(CONFIG, cfg)
    write(BRAIN, brain)
    say("Modelli impostati: " + coder + " (tutte le aree), " + reviewer + " (Revisore).")


def needed_models(cfg):
    prof = {p["name"]: p["model"] for p in cfg["agents"]}
    out = []
    for area in read(BRAIN)["areas"]:
        names = [g.get("model") or prof[g["profile"]] for g in agents_of(area)]
        if (area.get("params") or {}).get("profile"):
            names.append(prof[area["params"]["profile"]])
        out += [n for n in names if n not in out]
    return out


def installed_models(host):
    """Nomi dei modelli presenti, None se Ollama non risponde. Niente proxy: Ollama e' un servizio locale."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(host.rstrip("/") + "/api/tags", timeout=5) as r:
            return [m["name"] for m in json.loads(r.read().decode("utf-8"))["models"]]
    except Exception:  # noqa: BLE001
        return None


def full(name):
    return name if ":" in name else name + ":latest"


def check_ollama(cfg, download):
    need, have = needed_models(cfg), installed_models(cfg["ollama_host"])
    if have is None:
        say("\nATTENZIONE: Ollama non risponde su " + cfg["ollama_host"] + ".")
        say("  Installalo da https://ollama.com/download e avvialo: senza, l'interfaccia si apre ma lo swarm non lavora.")
        say("  Modelli che serviranno: " + ", ".join(need))
        return False
    missing = [n for n in need if full(n) not in map(full, have)]
    if missing and download:
        exe = shutil.which("ollama")
        if not exe:
            fail("non trovo il comando 'ollama' per scaricare i modelli.")
        for n in missing:
            say("\nScarico " + n + " ...")
            if subprocess.call([exe, "pull", n]) != 0:
                fail("download di " + n + " non riuscito.")
        missing = []
    if missing:
        say("\nATTENZIONE: mancano dei modelli. Scaricali con:")
        for n in missing:
            say("  ollama pull " + n)
        say("oppure avvia con --scarica-modelli, o scegli modelli che hai gia' con --modelli NOME.")
        return False
    say("Ollama risponde e i modelli ci sono: " + ", ".join(need))
    return True


def show_resources():
    code = ("import sys; sys.path.insert(0, 'swarm'); import monitor; s = monitor.snapshot(); "
            "print('RAM %s GB (%s liberi), GPU NVIDIA: %s%s, disco libero %s GB' % (s['ram_total_gb'], s['ram_free_gb'], "
            "s['gpu_name'], ' con %s GB' % s['vram_total_gb'] if 'vram_total_gb' in s else '', s['disk_free_gb']))")
    subprocess.call([str(PY), "-c", code], cwd=str(ROOT))


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def open_when_ready(port, url):
    for _ in range(120):
        if port_open(port):
            webbrowser.open(url)
            return
        time.sleep(0.5)


def main():
    ap = argparse.ArgumentParser(description="Avvio dello swarm cerebrale locale.")
    ap.add_argument("--controlla", action="store_true", help="prepara e controlla, senza avviare")
    ap.add_argument("--scarica-modelli", action="store_true", help="scarica i modelli che mancano (decine di GB)")
    ap.add_argument("--modelli", nargs="+", metavar="NOME", help="modello per tutte le aree e, volendo, per il Revisore")
    ap.add_argument("--senza-browser", action="store_true", help="non apre il browser")
    a = ap.parse_args()
    if a.modelli and len(a.modelli) > 2:
        ap.error("--modelli accetta uno o due nomi")
    if sys.version_info < MIN_PY:
        fail("serve Python 3.11 o piu' recente; questo e' " + sys.version.split()[0] + ".")
    prepare_env()
    cfg = prepare_config()
    port = int(cfg.get("port", 8766))
    url = "http://127.0.0.1:%d" % port
    busy = port_open(port)
    if a.modelli:
        if busy:
            fail("lo swarm e' acceso: chiudilo prima di cambiare i modelli.")
        set_models(cfg, a.modelli)
    show_resources()
    ready = check_ollama(cfg, a.scarica_modelli)
    if a.controlla:
        sys.exit(0 if ready else 1)
    if busy:
        fail("la porta %d e' gia' in uso. Se lo swarm e' gia' acceso apri %s, altrimenti cambia \"port\" in "
             "swarm/config.json." % (port, url))
    say("\nSwarm su " + url + "   (Ctrl+C per fermarlo)")
    if not a.senza_browser:
        threading.Thread(target=open_when_ready, args=(port, url), daemon=True).start()
    env = dict(os.environ)      # `python` nei comandi degli agenti = l'ambiente di questa cartella
    env["PATH"] = str(PY.parent) + os.pathsep + env.get("PATH", "")
    proc = subprocess.Popen([str(PY), "-X", "utf8", str(ROOT / "swarm" / "server.py")], cwd=str(ROOT), env=env)
    while True:
        try:
            sys.exit(proc.wait())
        except KeyboardInterrupt:       # Ctrl+C arriva anche al server, che salva e si chiude
            pass


if __name__ == "__main__":
    main()
