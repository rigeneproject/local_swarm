"""F2-02: controllo deterministico dei test prima del completamento (RF-06).

Il [FATTO] del Revisore non basta: il codice esegue da solo TUTTI i test dei progetti toccati nel compito.
- Progetto = cartella di primo livello del workspace che contiene un file modificato durante il compito
  (i file nella radice formano il progetto "."). Conta solo se tra i file modificati c'e' codice Python.
- Test = file test*.py nel progetto (ricorsivo). Con pytest (se installato) dalla radice del workspace; altrimenti
  unittest, prima dentro la cartella (`import todo`), poi dalla radice per nome di modulo
  (`import wordstats.wordstats`). Devono essere eseguiti almeno tanti test quante sono le funzioni test_ nei file.
- Respinto se: un progetto con codice non ha test, un test fallisce o va in errore, non viene raccolto nessun test,
  oppure un file di test presente all'inizio (o a un controllo precedente) e' sparito o ha meno funzioni test_.
L'esecuzione passa dall'approvazione del Moderatore come ogni altro comando (la decide il server).
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from .snapshot import EXCLUDE_DIRS

TEST_FILE = re.compile(r"^test.*\.py$")  # come il modello predefinito di unittest (test*.py)
TEST_DEF = re.compile(r"^\s*(?:async\s+)?def\s+test\w*\s*\(", re.M)
SUMMARY = re.compile(r"(\d+) (passed|failed|errors?|skipped)")
RAN = re.compile(r"Ran (\d+) tests?")
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")   # sequenze di colore del terminale


def plain_env(**extra: str) -> dict:
    """Ambiente dei processi figli, senza colori. Da Python 3.13 unittest e i traceback si colorano anche quando
    l'uscita e' catturata, se chi ha avviato il server ha FORCE_COLOR nell'ambiente e non ha NO_COLOR: visto dal
    vivo il 20/12, i nomi dei test falliti non si leggevano piu' e gli agenti ricevevano le sequenze di colore."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", NO_COLOR="1", PYTHON_COLORS="0", **extra)
    env.pop("FORCE_COLOR", None)
    return env


def plain(text: str) -> str:
    """Toglie le sequenze di colore rimaste (programmi che non rispettano NO_COLOR)."""
    return ANSI.sub("", text)
# nomi dei test non superati: "FAIL: test_x (modulo.Classe.test_x)" di unittest, "FAILED file::test_x" di pytest
BAD = re.compile(r"^(?:FAIL|ERROR): (\w+)|^(?:FAILED|ERROR) (\S+::\S+)", re.M)   # non "FAILED (failures=2)"
MAX_BAD = 30
ROOT = "."


def _walk(base: Path):
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS and not d.startswith(".")]
        for f in filenames:
            yield Path(dirpath) / f


def project_of(rel: str) -> str:
    parts = Path(rel).parts
    return parts[0] if len(parts) > 1 else ROOT


def count_tests(path: Path) -> int:
    try:
        return len(TEST_DEF.findall(path.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return 0


def test_files(workspace: Path) -> dict[str, int]:
    """{percorso relativo con / : numero di funzioni test_} per tutti i file di test del workspace."""
    out = {}
    for p in _walk(workspace):
        if TEST_FILE.match(p.name):
            out[p.relative_to(workspace).as_posix()] = count_tests(p)
    return out


def parse(output: str, code: int) -> dict:
    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
    for n, kind in SUMMARY.findall(output):
        counts["errors" if kind.startswith("error") else kind] = int(n)
    m = RAN.search(output)  # formato unittest
    if m and not any(counts.values()):
        ran = int(m.group(1))
        f = re.search(r"failures=(\d+)", output)
        e = re.search(r"errors=(\d+)", output)
        counts["failed"] = int(f.group(1)) if f else 0
        counts["errors"] = int(e.group(1)) if e else 0
        counts["passed"] = ran - counts["failed"] - counts["errors"]
    counts["ok"] = code == 0 and counts["passed"] > 0 and not counts["failed"] and not counts["errors"]
    return counts


def failing(output: str) -> list[str]:
    """Nomi dei test falliti o in errore, senza doppioni, nell'ordine dell'uscita. Le ultime righe dell'uscita ne
    mostrano uno o due: con dieci test falliti chi deve correggere ne vedrebbe solo la coda (I-50)."""
    out: list[str] = []
    for a, b in BAD.findall(output):
        name = a or b
        if name not in out:
            out.append(name)
    return out[:MAX_BAD]


class TestGate:
    def __init__(self, workspace: Path, python: str | None = None, timeout: int = 180):
        self.ws = Path(workspace).resolve()
        self.python = python or sys.executable
        self.timeout = timeout
        self.t0 = time.time()
        self.baseline: dict[str, int] = {}
        self.pytest = importlib.util.find_spec("pytest") is not None

    def begin(self):
        """Inizio compito: ora di partenza e test esistenti (per accorgersi di test cancellati o svuotati)."""
        self.t0 = time.time()
        self.baseline = test_files(self.ws)

    def changed(self) -> list[str]:
        out = []
        for p in _walk(self.ws):
            try:
                if p.stat().st_mtime >= self.t0 - 1:
                    out.append(p.relative_to(self.ws).as_posix())
            except OSError:
                pass
        return sorted(out)

    def plan(self) -> dict:
        """Cosa va controllato ora: progetti toccati, test da eseguire, test spariti o ridotti."""
        changed = self.changed()
        now = test_files(self.ws)
        projects = sorted({project_of(c) for c in changed if c.endswith(".py")})
        tests = {}
        for pr in projects:
            tests[pr] = sorted(t for t in now if project_of(t) == pr)
        missing = sorted(t for t in self.baseline if project_of(t) in projects and t not in now)
        shrunk = sorted(f"{t} ({self.baseline[t]} -> {now[t]})" for t in self.baseline
                        if project_of(t) in projects and t in now and now[t] < self.baseline[t])
        return {"changed": changed, "projects": projects, "tests": tests, "missing": missing, "shrunk": shrunk,
                "current": now}

    def attempts(self, project: str, tests: list[str]) -> list[tuple[list[str], Path]]:
        """Modi di eseguire tutti i test del progetto, nell'ordine: (argomenti di python, cartella di lavoro).
        Con unittest: prima dentro la cartella (import todo), poi dalla radice con i nomi dei moduli
        (import wordstats.wordstats). Basta che uno dei due esegua e superi TUTTI i test."""
        if self.pytest:
            target = tests if project == ROOT else [project]
            return [(["-m", "pytest", "-q", "-p", "no:cacheprovider", *target], self.ws)]
        dotted = ["-m", "unittest", "-v", *[t[:-3].replace("/", ".") for t in tests]]
        if project == ROOT:
            return [(dotted, self.ws)]
        return [(["-m", "unittest", "discover", "-v", "-s", ".", "-t", "."], self.ws / project), (dotted, self.ws)]

    def display(self, project: str, tests: list[str]) -> str:
        argv, cwd = self.attempts(project, tests)[0]
        where = "" if cwd == self.ws else f"  (nella cartella {project})"
        return "python " + " ".join(argv) + where

    def _run_once(self, argv: list[str], cwd: Path) -> tuple[str, int]:
        env = plain_env(PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.Popen([self.python, *argv], cwd=cwd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8",
                                errors="replace", env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            out, _ = proc.communicate(timeout=self.timeout)
            return plain(out), proc.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
            out, _ = proc.communicate()
            return f"TIMEOUT dopo {self.timeout}s\n{plain(out)}", -1

    def run(self, project: str, tests: list[str]) -> dict:
        t0 = time.time()
        res = None
        expected = sum(count_tests(self.ws / t) for t in tests)
        for argv, cwd in self.attempts(project, tests):
            out, code = self._run_once(argv, cwd)
            r = parse(out, code)
            ran = r["passed"] + r["failed"] + r["errors"] + r["skipped"]
            r.update(project=project, code=code, expected=expected, ran=ran, bad=failing(out),
                     tail="\n".join(out.strip().splitlines()[-25:]))
            if ran < expected:  # es. test in sottocartelle non raccolti: non basta che passino quelli trovati
                r["ok"] = False
            if res is None or r["ok"] or (not res["ok"] and r["passed"] > res["passed"]):
                res = r
            if r["ok"] or code == -1:  # superato, oppure timeout: non ripetere
                break
        res["seconds"] = round(time.time() - t0, 1)
        return res

    def verdict(self, plan: dict, runs: list[dict], refused: bool = False) -> dict:
        """Esito finale e messaggio per gli agenti. Dopo un controllo i test attuali diventano il nuovo riferimento."""
        problems = []
        if refused:
            problems.append("il Moderatore non ha approvato l'esecuzione dei test")
        for pr in plan["projects"]:
            if not plan["tests"][pr]:
                where = "nella radice del workspace" if pr == ROOT else f"nella cartella '{pr}'"
                problems.append(f"nessun file di test {where}: servono test_*.py che verifichino il codice")
        if plan["missing"]:
            problems.append("file di test spariti: " + ", ".join(plan["missing"]) + " (ripristinali, non cancellare i test)")
        if plan["shrunk"]:
            problems.append("test rimossi: " + ", ".join(plan["shrunk"]) + " (correggi il codice, non i test)")
        for r in runs:
            if not r["ok"]:
                short = (f"; eseguiti {r['ran']} test su {r['expected']} funzioni test_ trovate nei file"
                         if r.get("ran", 0) < r.get("expected", 0) else "")
                names = ("\nTest non superati: " + ", ".join(r["bad"])) if r.get("bad") else ""
                problems.append(f"test di '{r['project']}' non superati: {r['passed']} passati, {r['failed']} falliti, "
                                f"{r['errors']} errori (exit code {r['code']}){short}{names}\n{r['tail']}")
        ok = not problems
        if not plan["projects"]:
            msg = "Controllo test: nessun file Python modificato in questo compito, nessun test da eseguire."
        elif ok:
            msg = "Controllo test superato: " + "; ".join(
                f"{r['project']}: {r['passed']} test passati" for r in runs) + "."
        else:
            msg = "[FATTO] respinto dal controllo automatico dei test:\n- " + "\n- ".join(problems)
        for t, n in plan["current"].items():
            if project_of(t) in plan["projects"]:
                self.baseline[t] = max(n, self.baseline.get(t, 0))
        return {"ok": ok, "refused": refused, "message": msg, "projects": plan["projects"],
                "runs": [{k: r[k] for k in ("project", "passed", "failed", "errors", "code", "seconds")} for r in runs],
                "bad": [n for r in runs if not r["ok"] for n in r.get("bad", [])][:MAX_BAD],
                "missing": plan["missing"], "shrunk": plan["shrunk"]}
