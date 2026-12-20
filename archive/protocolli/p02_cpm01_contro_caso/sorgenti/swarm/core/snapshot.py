"""Istantanee del workspace (F1-07).

Prima di ogni turno di un'area che puo' eseguire comandi, il workspace viene copiato in snapshots/<id>/ (fuori dal
workspace, quindi gli agenti non la vedono e non la possono toccare). Il Moderatore puo' ripristinare un'istantanea:
il workspace torna identico (file modificati riportati indietro, file cancellati ricreati, file nuovi rimossi).
Il ripristino non tocca le cartelle escluse (.venv, node_modules, ...). Git non e' installato: si usa una copia,
con file identici collegati all'istantanea precedente (hard link) per non occupare spazio due volte.
"""
from __future__ import annotations

import filecmp
import json
import os
import shutil
import time
from pathlib import Path

EXCLUDE_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".swarm_backups", ".pytest_cache", ".replay"}
MAX_FILE_MB = 5
MAX_TOTAL_MB = 300
KEEP = 20


class SnapshotError(RuntimeError):
    pass


def _files(root: Path):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for f in files:
            p = Path(dirpath) / f
            yield p, p.relative_to(root)


class Snapshots:
    def __init__(self, workspace: Path, store: Path):
        self.ws = Path(workspace)
        self.store = Path(store)
        self.store.mkdir(parents=True, exist_ok=True)

    def signature(self) -> str:
        """Impronta veloce del workspace (percorso, dimensione, data): uguale = niente da salvare."""
        import hashlib
        h = hashlib.sha1()
        for p, rel in _files(self.ws):
            try:
                st = p.stat()
            except OSError:
                continue
            h.update(f"{rel}|{st.st_size}|{st.st_mtime_ns}\n".encode())
        return h.hexdigest()

    def take_if_changed(self, label: str = "", trace_id: str | None = None) -> dict | None:
        sig = self.signature()
        snaps = self.list()
        if snaps and snaps[-1].get("signature") == sig:
            return None
        meta = self.take(label, trace_id)
        meta["signature"] = sig
        (self.store / meta["id"] / "_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                                            encoding="utf-8")
        return meta

    def list(self) -> list[dict]:
        out = []
        for d in sorted(self.store.iterdir()):
            meta = d / "_meta.json"
            if d.is_dir() and meta.exists():
                out.append(json.loads(meta.read_text(encoding="utf-8")))
        return out

    def take(self, label: str = "", trace_id: str | None = None) -> dict:
        sid = time.strftime("%Y%m%d_%H%M%S") + f"_{int(time.time() * 1000) % 1000:03d}"
        dst = self.store / sid
        prev = self.list()
        prev_dir = self.store / prev[-1]["id"] / "files" if prev else None
        total, n, skipped = 0, 0, []
        (dst / "files").mkdir(parents=True)
        for p, rel in _files(self.ws):
            try:
                size = p.stat().st_size
            except OSError:
                continue
            if size > MAX_FILE_MB * 1024 * 1024:
                skipped.append(str(rel))
                continue
            total += size
            if total > MAX_TOTAL_MB * 1024 * 1024:
                shutil.rmtree(dst, ignore_errors=True)
                raise SnapshotError(f"workspace oltre {MAX_TOTAL_MB} MB: istantanea non presa")
            target = dst / "files" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            old = prev_dir / rel if prev_dir else None
            if old is not None and old.exists() and filecmp.cmp(old, p, shallow=False):
                try:
                    os.link(old, target)  # stesso contenuto: nessuna copia
                except OSError:
                    shutil.copy2(p, target)
            else:
                shutil.copy2(p, target)
            n += 1
        meta = {"id": sid, "ts": time.time(), "label": label, "trace_id": trace_id, "files": n,
                "bytes": total, "skipped_large": skipped}
        (dst / "_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        self._prune()
        return meta

    def _prune(self):
        snaps = self.list()
        for s in snaps[:-KEEP]:
            shutil.rmtree(self.store / s["id"], ignore_errors=True)

    def diff(self, sid: str) -> dict:
        """Cosa cambierebbe ripristinando: file da riportare indietro, da ricreare, da rimuovere."""
        src = self.store / sid / "files"
        if not src.is_dir():
            raise SnapshotError(f"istantanea {sid} inesistente")
        snap = {str(rel): p for p, rel in _files(src)}
        cur = {str(rel): p for p, rel in _files(self.ws)}
        changed = [r for r in snap if r in cur and not filecmp.cmp(snap[r], cur[r], shallow=False)]
        missing = [r for r in snap if r not in cur]
        extra = [r for r in cur if r not in snap]
        return {"modificati": sorted(changed), "cancellati": sorted(missing), "nuovi": sorted(extra)}

    def restore(self, sid: str) -> dict:
        """Riporta il workspace allo stato dell'istantanea. Prima ne prende una dello stato attuale (annullabile)."""
        d = self.diff(sid)
        before = self.take(label=f"prima del ripristino di {sid}")
        src = self.store / sid / "files"
        for rel in d["modificati"] + d["cancellati"]:
            t = self.ws / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            if t.exists():
                os.chmod(t, 0o666)
            shutil.copy2(src / rel, t)
        for rel in d["nuovi"]:
            t = self.ws / rel
            try:
                os.chmod(t, 0o666)
                t.unlink()
            except OSError:
                pass
        # cartelle rimaste vuote dopo la rimozione dei file nuovi
        for dirpath, dirs, files in sorted(os.walk(self.ws), key=lambda x: -len(x[0])):
            p = Path(dirpath)
            if p != self.ws and not any(p.iterdir()) and not (src / p.relative_to(self.ws)).exists() \
                    and p.name not in EXCLUDE_DIRS:
                try:
                    p.rmdir()
                except OSError:
                    pass
        d["istantanea_di_sicurezza"] = before["id"]
        return d
