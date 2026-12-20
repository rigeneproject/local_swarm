"""Area Memoria / Ippocampo (F1-06): episodi, indice del codice e contesto entro il budget (RF-07).

- Episodica: a fine compito un episodio (richiesta, esito, file scritti, comandi e codici di uscita, durata,
  messaggio finale) va in memory/episodes.jsonl. recall(domanda) ritrova gli episodi piu' vicini per parole
  in comune, a parita' i piu' recenti.
- Semantica: workspace_index() elenca file e funzioni/classi Python del workspace in poche righe.
- Contesto: build_history() da' a un agente la storia del compito in corso per intero e, al posto dei compiti
  precedenti, una riga di riassunto per ciascuno (gli ultimi N). Cosi' la lunghezza non cresce con la sessione;
  se il compito in corso supera il budget lo accorcia fit_context nel server.
Tutto deterministico: nessun modello e nessuno scambio (il riassuntore LLM non serve finche' i riassunti
deterministici bastano a RF-07).
"""
from __future__ import annotations

import ast
import json
import os
import re
import time
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".swarm_backups", ".pytest_cache", ".replay"}
STOP = set("il lo la i gli le un una uno di del della dei delle a al alla ai in nel nella con su per tra fra e o "
           "che non come cosa quale quali quando dove chi mi ti ci si se ma anche piu' gia' questo questa "
           "the a an of to in on for and or is are was what which file".split())


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-zA-Z_][\w]{2,}", (text or "").lower()) if w not in STOP}


class Memory:
    def __init__(self, path: Path, workspace: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.workspace = Path(workspace)

    # ------------------------------------------------------------- episodica
    def episodes(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return out

    def record(self, trace_id: str, task: str, outcome: str, entries: list[dict], seconds: float) -> dict:
        files, commands = [], []
        agents = []
        for e in entries:
            if e.get("kind") != "agent":
                continue
            agents.append(e["agent"])
            for t in e.get("tools", []):
                a = t.get("args") or {}
                if t["name"] in ("write_file", "edit_file") and str(t.get("result", "")).startswith("OK"):
                    files.append(a.get("path", "?"))
                elif t["name"] == "run_command":
                    m = re.match(r"exit code (\-?\d+)", t.get("result") or "")
                    code = m.group(1) if m else ("rifiutato" if "RIFIUTATO" in (t.get("result") or "") else "?")
                    commands.append(f"{a.get('command', '')[:100]} -> {code}")
        last = next((e.get("text", "") for e in reversed(entries) if e.get("kind") == "agent"), "")
        ep = {"ts": time.time(), "date": time.strftime("%Y-%m-%d %H:%M"), "trace_id": trace_id,
              "task": task[:600], "outcome": outcome, "agents": sorted(set(agents)),
              "files": sorted(set(files)), "commands": commands[-10:], "seconds": round(seconds),
              "final": last[:600]}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ep, ensure_ascii=False) + "\n")
        return ep

    @staticmethod
    def one_line(ep: dict) -> str:
        files = ", ".join(ep.get("files", [])[:6]) or "nessun file"
        return f"- {ep['date']} [{ep['outcome']}] {ep['task'][:140]!r} -> file: {files}"

    def recall(self, query: str, k: int = 3) -> list[dict]:
        q = _words(query)
        eps = self.episodes()
        scored = []
        for i, ep in enumerate(eps):
            text = " ".join([ep.get("task", ""), ep.get("final", ""), " ".join(ep.get("files", [])),
                             " ".join(ep.get("commands", []))])
            score = len(q & _words(text))
            if score:
                scored.append((score, i, ep))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [ep for _, _, ep in scored[:k]]

    def answer(self, query: str) -> str:
        """Risposta dell'area a una domanda sul passato (deterministica: gli episodi trovati)."""
        hits = self.recall(query)
        if not hits:
            recent = self.episodes()[-3:]
            if not recent:
                return "Memoria: nessun compito registrato finora."
            return ("Memoria: nessun episodio corrisponde alla domanda. Ultimi compiti:\n"
                    + "\n".join(self.one_line(e) for e in recent))
        rows = []
        for ep in hits:
            rows.append(self.one_line(ep))
            if ep.get("commands"):
                rows.append("  comandi: " + "; ".join(ep["commands"][-4:]))
            if ep.get("final"):
                rows.append("  esito: " + ep["final"][:300].replace("\n", " "))
        return "Memoria: episodi trovati\n" + "\n".join(rows)

    # ------------------------------------------------------------- semantica
    def workspace_index(self, max_chars: int = 2500, max_files: int = 200) -> str:
        rows, n = [], 0
        root = self.workspace
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("_"))
            for f in sorted(files):
                p = Path(dirpath) / f
                rel = p.relative_to(root).as_posix()
                n += 1
                if n > max_files:
                    break
                desc = ""
                if p.suffix == ".py" and p.stat().st_size < 300_000:
                    try:
                        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
                        names = [x.name for x in tree.body if isinstance(x, (ast.FunctionDef, ast.ClassDef,
                                                                               ast.AsyncFunctionDef))]
                        desc = (": " + ", ".join(names[:12])) if names else ""
                    except SyntaxError:
                        desc = ": (errore di sintassi)"
                rows.append(f"{rel} ({p.stat().st_size} B){desc}")
        text = "\n".join(rows)
        if len(text) > max_chars:
            text = text[:max_chars].rsplit("\n", 1)[0] + f"\n... (+{len(rows)} file in tutto)"
        return text or "(workspace vuoto)"

    # ------------------------------------------------------------- contesto (RF-07)
    def build_history(self, transcript: list[dict], trace_id: str, keep_episodes: int = 5) -> tuple[list[dict], str]:
        """Voci del compito in corso + testo di riassunto dei compiti precedenti (dagli episodi)."""
        current = [e for e in transcript if e.get("trace_id") == trace_id]
        eps = [e for e in self.episodes() if e.get("trace_id") != trace_id][-keep_episodes:]
        summary = ""
        if eps:
            summary = "Compiti precedenti (riassunto dalla Memoria):\n" + "\n".join(self.one_line(e) for e in eps)
        return current, summary
