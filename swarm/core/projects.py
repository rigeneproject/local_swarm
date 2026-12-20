"""F2-04: cartella condivisa dei progetti.

La cartella condivisa e' il workspace: e' l'unica dove gli agenti possono scrivere, quindi non serve allargare
i permessi. Un progetto = una cartella di primo livello (la stessa regola del controllo dei test, F2-02: ogni
progetto ha i suoi test e il suo verdetto). La consegna del Moderatore sta nel file COMPITO.md dentro la cartella.

Qui solo funzioni su file: elenco dei progetti, lettura della consegna, creazione di un progetto nuovo e
registro degli esiti (un JSON per riga). Nessun file viene cancellato o sovrascritto.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .snapshot import EXCLUDE_DIRS

BRIEF = "COMPITO.md"
MAX_BRIEF = 6000          # caratteri della consegna passati allo swarm
MAX_WALK = 3000           # file contati per progetto (oltre si smette: la cifra diventa "3000+")
NAME = re.compile(r"^[a-z][a-z0-9_]{1,39}$")   # nome valido anche come modulo Python (i test lo importano)
TEST_FILE = re.compile(r"^test.*\.py$")


class ProjectError(ValueError):
    pass


def is_project_dir(p: Path) -> bool:
    return p.is_dir() and not p.name.startswith(".") and p.name not in EXCLUDE_DIRS


def project_path(ws: Path, name: str) -> Path | None:
    """La cartella del progetto solo se e' una figlia diretta del workspace (niente percorsi, niente '..')."""
    if not isinstance(name, str) or not name or name != Path(name).name:
        return None
    ws = Path(ws).resolve()
    p = (ws / name).resolve()
    return p if p.parent == ws and is_project_dir(p) else None


def _count(folder: Path) -> tuple[int, int, float, bool]:
    files = tests = 0
    mtime = 0.0
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS and not d.startswith(".")]
        for f in filenames:
            files += 1
            tests += bool(TEST_FILE.match(f))
            try:
                mtime = max(mtime, (Path(dirpath) / f).stat().st_mtime)
            except OSError:
                pass
            if files >= MAX_WALK:
                return files, tests, mtime, True
    return files, tests, mtime, False


def brief(ws: Path, name: str) -> str:
    """Testo della consegna (COMPITO.md, senza distinguere maiuscole), '' se manca."""
    p = project_path(ws, name)
    if p is None:
        return ""
    for f in sorted(p.iterdir()):
        if f.is_file() and f.name.lower() == BRIEF.lower():
            try:
                return f.read_text(encoding="utf-8", errors="replace").strip()[:MAX_BRIEF]
            except OSError:
                return ""
    return ""


def list_projects(ws: Path) -> list[dict]:
    ws = Path(ws)
    if not ws.is_dir():
        return []
    out = []
    for d in sorted(ws.iterdir(), key=lambda p: p.name.lower()):
        if not is_project_dir(d):
            continue
        files, tests, mtime, capped = _count(d)
        b = brief(ws, d.name)
        out.append({"name": d.name, "files": files, "tests": tests, "mtime": mtime, "capped": capped,
                    "has_brief": bool(b), "brief": b[:1200]})
    return out


def task_text(name: str, brief_text: str) -> str:
    """Il messaggio del Moderatore per un progetto messo in coda."""
    return (f"Progetto «{name}» nella cartella condivisa (sottocartella '{name}' del workspace). "
            f"Lavorate solo dentro '{name}'. Consegna del Moderatore (file {name}/{BRIEF}):\n\n{brief_text}")


def create(ws: Path, name: str, brief_text: str) -> Path:
    """Crea <workspace>/<nome>/COMPITO.md. Rifiuta nomi non validi e cartelle che esistono gia'."""
    name = (name or "").strip()
    if not NAME.match(name):
        raise ProjectError("nome non valido: usa lettere minuscole, cifre e _ (da 2 a 40 caratteri, "
                           "la prima una lettera)")
    text = (brief_text or "").strip()
    if not text:
        raise ProjectError("la consegna e' vuota")
    ws = Path(ws).resolve()
    p = ws / name
    if p.exists():
        raise ProjectError(f"la cartella '{name}' esiste gia'")
    p.mkdir(parents=True)
    (p / BRIEF).write_text(text[:MAX_BRIEF] + "\n", encoding="utf-8")
    return p


# ------------------------------------------------------------------ esiti
def load_outcomes(path: Path) -> dict[str, dict]:
    """Ultimo esito registrato per progetto."""
    out: dict[str, dict] = {}
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            r = json.loads(line)
            out[r["project"]] = r
        except (ValueError, KeyError, TypeError):
            continue
    return out


def append_outcome(path: Path, rec: dict):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
