"""Approvazione automatica dei comandi: la regola che il server applica quando il Moderatore accende l'interruttore.

Con l'interruttore acceso il server risponde da solo a ogni richiesta di approvazione:
  - parere BLOCK dell'Amigdala: rifiutato, sempre;
  - controllo dei test del server ("Controllo test"): approvato;
  - un solo comando python, anche nella forma "cd <cartella>; python ...", con cartella di lavoro dentro il
    workspace, senza concatenazioni, redirezioni o sostituzioni, e solo in queste forme:
        python -m <modulo ammesso> ...     (unittest, pytest, doctest, py_compile)
        python [opzioni innocue] <script>.py ...     con lo script dentro il workspace
        python --version
  - tutto il resto: rifiutato, con una nota per l'agente. Niente codice in linea (-c), niente pip, niente script
    fuori dal workspace. Lo swarm non resta fermo ad aspettare il Moderatore.

Sul comando python e' piu' stretta della regola del pilota dei lotti (bench/lotto.py): cio' che approva questa
lo approva anche quella (lo controlla un test). In piu' accetta un cd con percorso assoluto o tra virgolette,
purche' la cartella stia dentro il workspace: gli agenti lo scrivono spesso cosi'.
Uno script python approvato esegue comunque codice scritto dai modelli: la regola toglie le strade piu' ovvie
verso l'esterno, non sostituisce l'occhio del Moderatore.
Funzione pura: nessun accesso a rete; del disco usa solo la risoluzione dei percorsi.
"""
from __future__ import annotations

import re
import shlex
from pathlib import Path

from . import shell

PYTHON = r"(?:python|py)(?:\.exe)?(?:\s+[^;|&<>`$(){}\r\n]*)?"
ONE_PYTHON = re.compile(rf"^{PYTHON}$", re.I)
# cartella del cd: relativa o assoluta, anche tra virgolette (tra doppie virgolette niente $ ne' ` : PowerShell
# li eseguirebbe). Che stia dentro il workspace lo controlla inside(), dopo.
CD_DIR = r"""(?:"([^"$`\r\n]+)"|'([^'\r\n]+)'|([\w.:\\/\-]+))"""
CD_PYTHON = re.compile(rf"^cd\s+{CD_DIR}\s*;\s*({PYTHON})$", re.I)
# `cd x && python ...` scritto da un agente arriva qui gia' tradotto da tools.py per PowerShell 5.1
CD_IF_PYTHON = re.compile(rf"^cd\s+{CD_DIR}\s*;\s*if\s*\(\$\?\)\s*\{{\s*({PYTHON})\s*\}}$", re.I)

# Linux e macOS (FA-14): stesse forme, con python3 e con `cd x && python ...`. Cio' che la shell espanderebbe
# (~ * ? [ ] \ # !) si rifiuta, perche' il percorso controllato qui non sarebbe quello usato davvero.
POSIX_PYTHON = r"python3?(?:[ \t]+[^;|&<>`$(){}~*?\[\]\\#!\r\n]*)?"
POSIX_ONE = re.compile(rf"^{POSIX_PYTHON}$")
POSIX_CD = re.compile(rf"""^cd[ \t]+(?:"([^"$`\\!\r\n]+)"|'([^'\r\n]+)'|([\w.:/\-]+))[ \t]*(?:;|&&)[ \t]*({POSIX_PYTHON})$""")

SERVER_AGENTS = ("Controllo test",)                      # richieste che scrive il server, non un modello
# FA-16: la prova del criterio la chiede il server con il nome "Prova del criterio": NON e' tra gli agenti del server,
# quindi passa dalla regola del comando python come ogni altra richiesta (python -m unittest nella cartella del progetto).
MODULES = ("unittest", "pytest", "doctest", "py_compile")
FLAGS = ("-B", "-u", "-v", "-q", "-O", "-OO", "-b", "-I", "-E", "-s")
FLAGS_WITH_VALUE = ("-X", "-W")
NOTE = ("Con l'approvazione automatica passano solo: python -m unittest ... oppure python <script>.py, nella "
        "cartella del progetto (anche con cd <cartella>; davanti), senza concatenazioni, redirezioni o -c. "
        "Per scrivere o modificare un file usa gli strumenti di scrittura, non un comando.")


def inside(path: Path, root: Path) -> bool:
    try:
        p, r = path.resolve(), root.resolve()
    except OSError:
        return False
    return p == r or r in p.parents


def _python_args(c: str, base: Path, ws: Path, posix: bool = False) -> tuple[bool, str]:
    try:
        toks = shlex.split(c, posix=posix)
    except ValueError:
        return False, "virgolette non chiuse"
    args = toks[1:] if posix else [t.strip("\"'") for t in toks[1:]]
    if args in (["-V"], ["--version"]):
        return True, "versione di python"
    i = 0
    while i < len(args):
        a = args[i]
        if a in FLAGS:
            i += 1
        elif a in FLAGS_WITH_VALUE:
            i += 2
        elif a == "-m":
            mod = args[i + 1] if i + 1 < len(args) else ""
            if mod in MODULES:
                return True, f"python -m {mod} nel workspace"
            return False, f"modulo non ammesso (-m {mod or '?'})"
        elif a.startswith("-"):
            return False, "codice in linea (-c)" if a == "-c" else f"opzione non ammessa ({a[:20]})"
        else:
            if not a.lower().endswith(".py"):
                return False, "il primo argomento non e' uno script .py"
            if not inside(base / a, ws):
                return False, "script fuori dal workspace"
            return True, "script python nel workspace"
    return False, "python senza script"


def decide(agent: str, command: str, cwd: str, risk: dict | None, ws: Path,
           posix: bool = shell.POSIX) -> tuple[bool, str]:
    """(approvato, motivo) per una richiesta di approvazione, secondo la regola scritta in testa al file."""
    if (risk or {}).get("final") == "BLOCK":
        return False, "parere BLOCK dell'Amigdala"
    if agent in SERVER_AGENTS:
        return True, "controllo dei test del server"
    c = (command or "").strip()
    ws = Path(ws)
    base = Path(cwd) if cwd else ws
    m = POSIX_CD.match(c) if posix else CD_PYTHON.match(c) or CD_IF_PYTHON.match(c)
    if m:
        base, c = base / (m.group(1) or m.group(2) or m.group(3)), m.group(4).strip()
    if not (POSIX_ONE if posix else ONE_PYTHON).match(c):
        return False, "non e' un solo comando python"
    if not inside(base, ws):
        return False, "cartella di lavoro fuori dal workspace"
    return _python_args(c, base, ws, posix)
