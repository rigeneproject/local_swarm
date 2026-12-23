"""Il giudice: esegue il codice dei modelli in un processo chiuso e lo confronta con i casi.

Tre barriere: controllo dell'albero sintattico (solo moduli e nomi ammessi), interprete isolato con funzioni di base
ridotte, processo Windows con memoria limitata, un solo processo e tempo massimo. Non e' una macchina virtuale:
basta per funzioni pure, non per eseguire programmi qualunque."""
from __future__ import annotations

import ast
import ctypes
import json
import re
import subprocess
import sys
import tempfile
from ctypes import wintypes

MODULI = {"math", "re", "itertools", "collections", "functools", "heapq", "bisect", "operator", "string", "datetime", "typing"}
VIETATI = {"open", "exec", "eval", "compile", "__import__", "getattr", "setattr", "delattr", "globals", "locals", "vars", "input",
           "breakpoint", "help", "exit", "quit", "memoryview", "object", "super", "print", "dir", "type"} - {"print", "type"}
ATTR_AMMESSI = {"copy", "abc", "string", "operator", "datetime"}

_CORRIDORE = r"""
import sys, json, ast
d = json.loads(sys.stdin.buffer.readline())
import builtins, importlib
nomi = ("abs all any ascii bin bool bytearray bytes callable chr complex dict divmod enumerate filter float format frozenset hash hex id int "
        "isinstance issubclass iter len list map max min next oct ord pow range repr reversed round set slice sorted str sum tuple type zip "
        "True False None ArithmeticError AssertionError AttributeError Exception IndexError KeyError LookupError OverflowError RuntimeError "
        "StopIteration TypeError ValueError ZeroDivisionError property staticmethod classmethod __build_class__").split()
sicuri = {n: getattr(builtins, n) for n in nomi if hasattr(builtins, n)}
sicuri["print"] = lambda *a, **k: None
moduli = {m: importlib.import_module(m) for m in d["moduli"]}
def imp(nome, g=None, l=None, fromlist=(), level=0):
    if nome.split(".")[0] not in moduli or level: raise ImportError("modulo non ammesso: " + nome)
    return importlib.import_module(nome) if fromlist else moduli[nome.split(".")[0]]
sicuri["__import__"] = imp
amb = {"__builtins__": sicuri, "__name__": "candidato"}
def uscita(o):
    sys.stdout.write(json.dumps(o)); sys.stdout.flush()
try:
    exec(compile(d["codice"], "candidato", "exec"), amb)
    f = amb["f"]
except BaseException as e:
    uscita({"errore": type(e).__name__ + ": " + str(e)[:200], "esiti": []}); raise SystemExit
esiti = []
for a, atteso in ast.literal_eval(d["casi"]):
    try:
        r = f(*ast.literal_eval(repr(a)))
        esiti.append([type(r) is type(atteso) and r == atteso, repr(r)[:200]])
    except BaseException as e:
        esiti.append([False, type(e).__name__ + ": " + str(e)[:150]])
uscita({"errore": None, "esiti": esiti})
"""


def estrai(testo: str) -> str:
    """Il codice della risposta: l'ultimo blocco che definisce f, oppure tutto il testo."""
    blocchi = re.findall(r"```(?:python|py)?\s*\n(.*?)(?:```|\Z)", testo, re.S)
    con_f = [b for b in blocchi if re.search(r"^def f\(", b, re.M)]
    return (con_f or blocchi or [testo])[-1].strip()


def controlla(codice: str) -> str | None:
    """None se il codice puo' girare, altrimenti il motivo del rifiuto."""
    try:
        albero = ast.parse(codice)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        return f"SyntaxError: {str(e)[:150]}"
    for n in ast.walk(albero):
        if isinstance(n, ast.Import) and any(a.name.split(".")[0] not in MODULI for a in n.names):
            return "modulo non ammesso: " + ", ".join(a.name for a in n.names)
        if isinstance(n, ast.ImportFrom):
            if n.level or (n.module or "").split(".")[0] not in MODULI:
                return f"modulo non ammesso: {n.module}"
            if any(a.name.startswith("_") or a.name in sys.stdlib_module_names - ATTR_AMMESSI for a in n.names):
                return "nome importato non ammesso"
        if isinstance(n, ast.Attribute) and (n.attr.startswith("_") or n.attr in sys.stdlib_module_names - ATTR_AMMESSI):
            return f"attributo non ammesso: {n.attr}"
        if isinstance(n, ast.Name) and (n.id in VIETATI or (n.id.startswith("__") and n.id != "__name__")):
            return f"nome non ammesso: {n.id}"
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and "__" in n.value:
            return "testo con doppio trattino basso non ammesso"
    if not any(isinstance(n, ast.FunctionDef) and n.name == "f" for n in albero.body):
        return "manca la funzione f"
    return None


class _Limiti(ctypes.Structure):
    _fields_ = [("tempo_p", ctypes.c_int64), ("tempo_j", ctypes.c_int64), ("flag", wintypes.DWORD), ("ws_min", ctypes.c_size_t),
                ("ws_max", ctypes.c_size_t), ("processi", wintypes.DWORD), ("affinita", ctypes.c_size_t), ("priorita", wintypes.DWORD),
                ("classe", wintypes.DWORD), ("io", ctypes.c_uint64 * 6), ("mem_p", ctypes.c_size_t), ("mem_j", ctypes.c_size_t),
                ("picco_p", ctypes.c_size_t), ("picco_j", ctypes.c_size_t)]


def _recinto(proc: subprocess.Popen, mb: int):
    """Mette il processo in un job Windows: memoria massima, nessun processo figlio, chiusura con il job."""
    if sys.platform != "win32":
        raise RuntimeError("il verificatore usa i job di Windows: su altri sistemi non esegue codice")
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    job = k.CreateJobObjectW(None, None)
    lim = _Limiti(flag=0x100 | 0x8 | 0x2000, processi=1, mem_p=mb * 2**20)
    if not k.SetInformationJobObject(job, 9, ctypes.byref(lim), ctypes.sizeof(lim)) or \
            not k.AssignProcessToJobObject(job, int(proc._handle)):
        err = ctypes.get_last_error()
        proc.kill()
        k.CloseHandle(job)
        raise RuntimeError(f"recinto non attivo (errore {err}): codice non eseguito")
    return lambda: k.CloseHandle(job)


def esegui(codice: str, casi, secondi: float = 5, memoria_mb: int = 256) -> dict:
    """{ok, passati, totale, errore, esiti}. Il processo aspetta i dati: il recinto e' attivo prima del codice."""
    base = {"ok": False, "passati": 0, "totale": len(casi), "errore": None, "esiti": []}
    motivo = controlla(codice)
    if motivo:
        return base | {"errore": motivo}
    python = getattr(sys, "_base_executable", sys.executable)
    p = subprocess.Popen([python, "-I", "-S", "-B", "-X", "utf8", "-c", _CORRIDORE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, cwd=tempfile.gettempdir(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    chiudi = _recinto(p, memoria_mb)
    try:
        dati = json.dumps({"codice": codice, "casi": repr(list(casi)), "moduli": sorted(MODULI)}).encode() + b"\n"
        out, _ = p.communicate(dati, timeout=secondi)
        r = json.loads(out)
    except subprocess.TimeoutExpired:
        return base | {"errore": f"tempo massimo di {secondi} s superato"}
    except (ValueError, OSError):
        return base | {"errore": "processo interrotto (memoria o errore grave)"}
    finally:
        chiudi()
        p.kill()
        p.wait()
    n = sum(1 for e in r["esiti"] if e[0])
    return base | {"ok": r["errore"] is None and n == len(casi), "passati": n, "errore": r["errore"], "esiti": r["esiti"]}


def riscontro(casi, esito: dict, massimo: int = 2) -> str:
    """L'errore in forma breve per il modello: solo casi visibili."""
    if esito["errore"]:
        return "Errore: " + esito["errore"]
    righe = []
    for (a, atteso), (ok, avuto) in zip(casi, esito["esiti"]):
        if not ok and len(righe) < massimo:
            righe.append(f"f({', '.join(map(repr, a))}) ha dato {avuto}, doveva dare {atteso!r}")
    return "\n".join(righe)
