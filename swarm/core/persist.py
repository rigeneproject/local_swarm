"""FA-01: modalita' persistente.

StateStore   stato che deve sopravvivere a un arresto del server (coda dei progetti, progetto in corso, sessione,
             interruttore dell'autonomia), scritto in modo atomico in memory/stato.json.
recover()    cosa rimettere in coda al riavvio: prima il progetto interrotto, poi il resto della coda.
pc_free()    il PC e' libero per un lavoro che lo swarm avvia DA SOLO? RAM, VRAM, uso di GPU e CPU, secondi senza
             tastiera e mouse. I lavori avviati dal Moderatore non passano di qui.
IdleGate     chiede N controlli consecutivi superati prima di dire di si'.

Niente di tutto questo allarga i permessi: workspace, percorsi bloccati e approvazione dei comandi restano quelli
di config.json. Le soglie stanno in config.json alla voce "autonomia" (valori mancanti o fuori intervallo = default).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

VERSION = 1
EMPTY = {"version": VERSION, "queue": [], "running": None, "session": None, "autonomia": None}

# nome: (default, minimo, massimo)
LIMITS = {
    "controllo_s": (30, 5, 3600),            # ogni quanto l'autonomia controlla se puo' partire
    "campioni": (3, 1, 20),                  # controlli consecutivi superati richiesti
    "ram_libera_min_gb": (6.0, 2.5, 64.0),   # RAM libera che deve restare con il modello caricato
    "ram_modello_gb": (14.0, 0.0, 64.0),     # RAM che il caricamento di un modello grande occupa (stima prudente)
    "vram_usata_max_gb": (3.0, 0.0, 48.0),   # VRAM gia' usata da altri programmi (senza modelli dello swarm)
    "gpu_uso_max_pct": (20, 0, 100),         # uso della GPU da parte di altri (un gioco, un rendering)
    "cpu_uso_max_pct": (50, 5, 100),
    "inattivita_min_s": (180, 0, 86400),     # secondi senza tastiera e mouse; 0 = non controllare
}


def settings(cfg: dict) -> dict:
    """Soglie dell'autonomia da config.json["autonomia"], con default e limiti."""
    raw = cfg.get("autonomia") if isinstance(cfg.get("autonomia"), dict) else {}
    out = {"attiva": raw.get("attiva") is True}    # spenta finche' il Moderatore non la accende
    for k, (dflt, lo, hi) in LIMITS.items():
        v = raw.get(k, dflt)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            v = dflt
        out[k] = type(dflt)(v)
    return out


class StateStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> dict:
        """Stato salvato; se il file manca o e' rovinato si riparte da vuoto (il file rovinato resta da parte)."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("queue", []), list):
                raise ValueError("forma non valida")
        except FileNotFoundError:
            return dict(EMPTY, queue=[])
        except (OSError, ValueError):
            try:
                os.replace(self.path, self.path.with_name(self.path.stem + ".rotto.json"))
            except OSError:
                pass
            return dict(EMPTY, queue=[])
        out = dict(EMPTY, queue=[])
        out["queue"] = [n for n in data.get("queue", []) if isinstance(n, str)]
        out["running"] = data.get("running") if isinstance(data.get("running"), str) else None
        out["session"] = data.get("session") if isinstance(data.get("session"), str) else None
        out["autonomia"] = data.get("autonomia") if isinstance(data.get("autonomia"), bool) else None
        return out

    def save(self, queue: list[str], running: str | None, session: str | None, autonomia: bool) -> bool:
        data = {"version": VERSION, "queue": list(queue), "running": running, "session": session,
                "autonomia": bool(autonomia), "ts": round(time.time(), 1)}
        tmp = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)     # atomico: non resta mai un file scritto a meta'
            return True
        except OSError:
            return False


def recover(state: dict, valid) -> dict:
    """Coda da ripristinare dopo un riavvio. valid(nome) dice se il progetto esiste ancora e ha la consegna.
    Il progetto che era in lavorazione torna in testa: riparte dalla sua consegna, con i file gia' scritti."""
    queue, dropped = [], []
    interrupted = state.get("running")
    for n in ([interrupted] if interrupted else []) + list(state.get("queue") or []):
        if n in queue:
            continue
        (queue if valid(n) else dropped).append(n)
    return {"queue": queue, "interrupted": interrupted if interrupted in queue else None, "dropped": dropped}


def user_idle_s() -> float | None:
    """Secondi dall'ultimo tasto o movimento del mouse (Windows). None se non si puo' misurare."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(info)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
            return None
        tick = ctypes.windll.kernel32.GetTickCount()
        return max(0.0, ((tick - info.dwTime) & 0xFFFFFFFF) / 1000.0)
    except Exception:  # noqa: BLE001
        return None


def pc_free(stats: dict, s: dict, idle_s: float | None, own_model_loaded: bool) -> tuple[bool, str]:
    """(libero, motivo). Un dato che manca (niente GPU NVIDIA, inattivita' non misurabile) non blocca: quel
    controllo viene saltato. Il motivo e' il primo controllo non superato, in parole per il Moderatore."""
    if s["inattivita_min_s"] > 0 and idle_s is not None and idle_s < s["inattivita_min_s"]:
        return False, (f"stai usando il PC (ultimo tasto o mouse {idle_s:.0f} s fa, "
                       f"servono {s['inattivita_min_s']} s di inattivita')")
    ram = stats.get("ram_free_gb")
    if ram is not None:
        after = ram - (0 if own_model_loaded else s["ram_modello_gb"])
        if after < s["ram_libera_min_gb"]:
            return False, (f"RAM libera {ram:.1f} GB: dopo il caricamento del modello ne resterebbero "
                           f"{after:.1f}, sotto i {s['ram_libera_min_gb']:.1f} richiesti")
    vram = stats.get("vram_used_gb")
    if vram is not None and not own_model_loaded and vram > s["vram_usata_max_gb"]:
        return False, f"VRAM gia' usata da altri programmi: {vram:.1f} GB (massimo {s['vram_usata_max_gb']:.1f})"
    gpu = stats.get("gpu_util")
    if gpu is not None and gpu > s["gpu_uso_max_pct"]:
        return False, f"GPU in uso al {gpu:.0f}% (massimo {s['gpu_uso_max_pct']}%)"
    cpu = stats.get("cpu_pct")
    if cpu is not None and cpu > s["cpu_uso_max_pct"]:
        return False, f"CPU in uso al {cpu:.0f}% (massimo {s['cpu_uso_max_pct']}%)"
    return True, ""


class IdleGate:
    """N controlli consecutivi superati; un controllo fallito azzera il conto."""

    def __init__(self, need: int = 3):
        self.need = max(1, int(need))
        self.count = 0

    def reset(self):
        self.count = 0

    def feed(self, ok: bool) -> bool:
        self.count = self.count + 1 if ok else 0
        return self.count >= self.need
