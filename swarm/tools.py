"""Strumenti dei modelli: accesso a file e comandi con sandbox (read_roots / write_roots)."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from core.testgate import plain, plain_env

MAX_OUT = 6000  # caratteri restituiti al modello per ogni risultato

TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "list_dir",
        "description": "Elenca file e cartelle di un percorso (relativo al workspace o assoluto).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Cartella; default '.' = workspace"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Legge un file di testo, opzionalmente solo un intervallo di righe (1-based).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"},
            "start_line": {"type": "integer"},
            "end_line": {"type": "integer"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Crea o sovrascrive un file con il contenuto completo. Crea le cartelle mancanti.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "edit_file",
        "description": "Sostituisce UNA occorrenza esatta di old_text con new_text in un file esistente. "
                       "In old_text metti solo le poche righe da cambiare, copiate esatte, non l'intera funzione: "
                       "una chiamata troppo lunga viene troncata e non parte. Per piu' modifiche fai piu' chiamate.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "old_text": {"type": "string"}, "new_text": {"type": "string"}},
            "required": ["path", "old_text", "new_text"]}}},
    {"type": "function", "function": {
        "name": "search_files",
        "description": "Cerca una regex nel contenuto dei file sotto una cartella. Restituisce file:riga: testo.",
        "parameters": {"type": "object", "properties": {
            "pattern": {"type": "string"}, "path": {"type": "string"},
            "glob": {"type": "string", "description": "es. *.py"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {
        "name": "run_command",
        "description": "Esegue un comando PowerShell (es. python script.py, pip install, pytest). "
                       "Puo' richiedere l'approvazione del moderatore. Timeout limitato.",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"},
            "cwd": {"type": "string", "description": "cartella di lavoro; default workspace"}},
            "required": ["command"]}}},
]

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".swarm_backups", ".replay"}


class ToolError(Exception):
    pass


def _trunc(s: str, n: int = MAX_OUT) -> str:
    if len(s) <= n:
        return s
    half = n // 2
    return s[:half] + f"\n... [troncati {len(s) - n} caratteri] ...\n" + s[-half:]


class Tools:
    def __init__(self, cfg: dict, approver):
        self.cfg = cfg
        self.approver = approver  # async fn(agent, command, cwd) -> (bool, note)

    # ---------- policy ----------
    @property
    def workspace(self) -> Path:
        p = Path(self.cfg["workspace"])
        p.mkdir(parents=True, exist_ok=True)
        return p

    def resolve(self, path: str | None) -> Path:
        p = Path(os.path.expandvars(os.path.expanduser(path or ".")))
        if not p.is_absolute():
            p = self.workspace / p
        return p.resolve()

    @staticmethod
    def _under(p: Path, roots) -> bool:
        for r in roots:
            try:
                p.relative_to(Path(r).resolve())
                return True
            except ValueError:
                continue
        return False

    def _blocked(self, p: Path) -> bool:
        s = str(p).lower()
        return any(b.lower() in s for b in self.cfg.get("blocked_patterns", []))

    def check_read(self, p: Path):
        roots = list(self.cfg["read_roots"]) + list(self.cfg["write_roots"]) + [self.cfg["workspace"]]
        if not self._under(p, roots):
            raise ToolError(f"Lettura non permessa fuori da {roots}: {p}")
        if self._blocked(p):
            raise ToolError(f"Percorso bloccato per sicurezza: {p}")

    def check_write(self, p: Path, size: int = 0):
        roots = list(self.cfg["write_roots"]) + [self.cfg["workspace"]]
        if not self._under(p, roots):
            raise ToolError(f"Scrittura permessa solo in {roots}. Percorso rifiutato: {p}")
        if self._blocked(p):
            raise ToolError(f"Percorso bloccato per sicurezza: {p}")
        g = self.cfg["guard"]
        if size > g["max_file_write_mb"] * 1024 * 1024:
            raise ToolError(f"File troppo grande (> {g['max_file_write_mb']} MB)")
        free = shutil.disk_usage(p.anchor).free / 1e9
        if free < g["min_free_disk_gb"]:
            raise ToolError(f"Spazio disco insufficiente ({free:.1f} GB liberi). Scrittura bloccata.")

    def _backup(self, p: Path):
        if p.exists() and p.is_file():
            bdir = self.workspace / ".swarm_backups"
            bdir.mkdir(exist_ok=True)
            shutil.copy2(p, bdir / f"{int(time.time())}_{p.name}")

    # ---------- dispatch ----------
    async def call(self, agent: str, name: str, args: dict) -> str:
        fn = getattr(self, "t_" + name, None)
        if fn is None:
            return f"ERRORE: strumento sconosciuto '{name}'"
        try:
            if name == "run_command":
                out = await fn(agent=agent, **args)
            else:
                out = await asyncio.to_thread(fn, **args)
            return _trunc(out)
        except ToolError as e:
            return f"ERRORE: {e}"
        except TypeError as e:
            return f"ERRORE: argomenti non validi per {name}: {e}"
        except Exception as e:  # noqa: BLE001
            return f"ERRORE {type(e).__name__}: {e}"

    # ---------- tools ----------
    def t_list_dir(self, path: str = "."):
        p = self.resolve(path)
        self.check_read(p)
        if not p.is_dir():
            raise ToolError(f"Non e' una cartella: {p}")
        rows = []
        for c in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:300]:
            if c.is_dir():
                rows.append(f"[DIR] {c.name}")
            else:
                rows.append(f"{c.name}  ({c.stat().st_size} B)")
        return f"{p}\n" + ("\n".join(rows) or "(vuota)")

    def t_read_file(self, path: str, start_line: int | None = None, end_line: int | None = None):
        p = self.resolve(path)
        self.check_read(p)
        if not p.is_file():
            raise ToolError(f"File inesistente: {p}")
        if p.stat().st_size > 2_000_000:
            raise ToolError("File troppo grande (>2MB): usa start_line/end_line o search_files")
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        s = max(1, start_line or 1)
        e = min(len(lines), end_line or len(lines))
        body = "\n".join(f"{i:>4}| {lines[i - 1]}" for i in range(s, e + 1))
        return f"{p} (righe {s}-{e} di {len(lines)})\n{body}"

    def t_write_file(self, path: str, content: str):
        p = self.resolve(path)
        data = content.encode("utf-8")
        self.check_write(p, len(data))
        p.parent.mkdir(parents=True, exist_ok=True)
        self._backup(p)
        p.write_bytes(data)
        return f"OK: scritto {p} ({len(data)} byte, {content.count(chr(10)) + 1} righe)"

    def t_edit_file(self, path: str, old_text: str, new_text: str):
        p = self.resolve(path)
        self.check_write(p)
        if not p.is_file():
            raise ToolError(f"File inesistente: {p}")
        txt = p.read_text(encoding="utf-8", errors="replace")
        n = txt.count(old_text)
        if n == 0:
            raise ToolError("old_text non trovato: rileggi il file e copia il testo esatto")
        if n > 1:
            raise ToolError(f"old_text compare {n} volte: aggiungi contesto per renderlo unico")
        self._backup(p)
        p.write_text(txt.replace(old_text, new_text, 1), encoding="utf-8")
        return f"OK: modificato {p}"

    def t_search_files(self, pattern: str, path: str = ".", glob: str = "*"):
        root = self.resolve(path)
        self.check_read(root)
        rx = re.compile(pattern)
        hits, scanned = [], 0
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in files:
                fp = Path(dirpath) / f
                if not fp.match(glob) or self._blocked(fp) or fp.stat().st_size > 1_000_000:
                    continue
                scanned += 1
                if scanned > 3000:
                    hits.append("... limite di 3000 file raggiunto")
                    return "\n".join(hits)
                try:
                    for i, line in enumerate(fp.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                        if rx.search(line):
                            hits.append(f"{fp}:{i}: {line.strip()[:200]}")
                            if len(hits) >= 80:
                                return "\n".join(hits) + "\n... (max 80 risultati)"
                except OSError:
                    continue
        return "\n".join(hits) or "Nessun risultato"

    @staticmethod
    def _ps51(command: str) -> str:
        """PowerShell 5.1 non supporta `a && b`: diventa `a; if ($?) { b }` (fuori dalle virgolette)."""
        if "&&" not in command or re.search(r"[\"'].*&&.*[\"']", command):
            return command
        parts = [p.strip() for p in command.split("&&")]
        out = parts[-1]
        for p in reversed(parts[:-1]):
            out = f"{p}; if ($?) {{ {out} }}"
        return out

    async def t_run_command(self, agent: str, command: str, cwd: str | None = None):
        command = self._ps51(command)
        wd = self.resolve(cwd or ".")
        self.check_read(wd)
        ok, note = await self.approver(agent, command, str(wd))
        if not ok:
            return f"COMANDO RIFIUTATO dal moderatore. {note}".strip()
        timeout = self.cfg.get("command_timeout_s", 120)

        def _run():
            env = plain_env()          # niente colori: il modello leggerebbe le sequenze come testo
            proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + command],
                cwd=wd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace", env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                out, err = proc.communicate(timeout=timeout)
                return plain(f"exit code {proc.returncode}\n--- stdout ---\n{out}\n--- stderr ---\n{err}")
            except subprocess.TimeoutExpired:
                # uccide l'intero albero di processi (powershell + figli)
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
                out, err = proc.communicate()
                return plain(f"TIMEOUT dopo {timeout}s (processo terminato). Output parziale:\n{out}\n{err}")

        out = await asyncio.to_thread(_run)
        return (f"[nota moderatore: {note}]\n" if note else "") + out
