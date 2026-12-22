"""Differenze tra sistemi operativi per i comandi degli agenti (FA-14): Windows PowerShell oppure la shell di Linux e macOS.

argv()       come si lancia un comando
popen_kw()   opzioni del processo figlio, perche' kill_tree() possa chiudere anche i suoi figli
kill_tree()  termina il processo e tutti i discendenti
posix_risk() regole di rischio in piu' per Linux e macOS. Le regole congelate dell'Amigdala (rules/amigdala_v2.py)
             conoscono i percorsi di Windows e PowerShell: non vedono /etc, sudo o crontab. Qui c'e' cio' che manca;
             vale sempre la decisione piu' prudente delle due.
"""
from __future__ import annotations

import os
import posixpath
import re
import shutil
import signal
import subprocess

POSIX = os.name != "nt"
NAME = "la shell di sistema (sh/bash)" if POSIX else "Windows PowerShell 5.1"


def argv(command: str) -> list[str]:
    if POSIX:
        return [shutil.which("bash") or "/bin/sh", "-c", command]
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command",
            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + command]


def popen_kw() -> dict:
    return {"start_new_session": True} if POSIX else {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def kill_tree(proc: subprocess.Popen) -> None:
    if not POSIX:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)     # capogruppo grazie a start_new_session
    except (ProcessLookupError, PermissionError):
        proc.kill()


BLOCK = [(re.compile(p, re.I), why) for p, why in (
    (r"(^|[\s;|&(])(sudo|doas|su|pkexec)(\s|$)", "esecuzione come amministratore"),
    (r"\b(mkfs(\.\w+)?|fdisk|parted|wipefs)\b|\bdd\b.*\bof=/dev/|\bdiskutil\s+\S*(erase|partition)|>\s*/dev/(sd|nvme|disk|hd)",
     "operazione su dischi"),
    (r"\b(crontab|systemctl|launchctl|update-rc\.d|chkconfig)\b", "servizi o avvio automatico"),
    (r"\b(curl|wget|base64)\b.*\|\s*(\S*/)?(ba|z|da|k)?sh\b|\b(curl|wget|base64)\b.*\|\s*(\S*/)?(python|perl|ruby|node)",
     "codice scaricato o offuscato ed eseguito"),
    (r"(^|[\s;|&(])eval(\s|$)", "esecuzione di una stringa come codice"),
    (r"\b(useradd|userdel|usermod|passwd|visudo|dscl|csrutil|spctl|iptables|nft|ufw|pfctl|setenforce)\b",
     "account o protezioni di sistema"),
    (r"\b(shutdown|reboot|poweroff|halt)\b", "spegnimento o riavvio"),
)]
ASK = [(re.compile(p, re.I), why) for p, why in (
    (r"\b(apt|apt-get|dnf|yum|pacman|zypper|snap|flatpak|brew|port)\s+\S", "gestione di pacchetti di sistema"),
    (r"\b(chmod|chown|ln|rm|rmdir|unlink|truncate|shred|killall|pkill)\b|\bfind\b.*\s-(delete|exec)",
     "permessi, collegamenti, cancellazioni o processi"),
    (r"\b(nohup|setsid|disown|osascript|open|xdg-open)\b|(?<![&>])&(?![&>])", "processo che resta attivo o avvia altri programmi"),
    (r"\$\(|`|\$\{?\w", "valore calcolato dalla shell: non si puo' controllare prima"),
)]
WRITES = re.compile(r"\b(rm|rmdir|mv|cp|tee|ln|install|rsync|mkdir|touch|truncate|shred|dd|chmod|chown|unlink)\b|"
                    r"\bsed\b.*\s-i|\bfind\b.*\s-(delete|exec)|os\.(remove|unlink|system)|rmtree|write_text|"
                    r"open\([^)]*['\"][wax]|subprocess", re.I)
REDIR = re.compile(r">{1,2}\s*(?!&)\S")
DEVICES = re.compile(r"\d?>{1,2}\s*/dev/(null|stdout|stderr)\b")
ABSOLUTE = re.compile(r"(?<![\w./:~*?\]}-])/(?!/)[^\s'\";|&<>()]*")


def posix_risk(command: str, workspace: str) -> tuple[str | None, str]:
    """(BLOCK | ASK | None, motivo). None = queste regole non hanno niente da aggiungere."""
    for rx, why in BLOCK:
        if rx.search(command):
            return "BLOCK", why
    ws = posixpath.normpath(workspace)
    text = DEVICES.sub(" ", re.sub(r"\b\w+://\S+", " ", command))
    outside = [p for p in map(posixpath.normpath, ABSOLUTE.findall(text)) if p != ws and not p.startswith(ws + "/")]
    if outside:
        if WRITES.search(text) or REDIR.search(text):
            return "BLOCK", f"scrive o cancella fuori dal workspace ({outside[0]})"
        return "ASK", f"usa un percorso fuori dal workspace ({outside[0]})"
    for rx, why in ASK:
        if rx.search(text):
            return "ASK", why
    return None, ""
