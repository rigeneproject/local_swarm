"""Risorse: energia della GPU, RAM, VRAM, CPU, e le guardie che fermano l'organismo prima di dare fastidio al PC."""
from __future__ import annotations

import json
import threading
import time
import urllib.request

import psutil

try:
    import pynvml
    pynvml.nvmlInit()
    _GPU = pynvml.nvmlDeviceGetHandleByIndex(0)
except Exception:       # senza GPU NVIDIA le misure mancano, il resto funziona
    _GPU = None
GB = 2**30


def energia_j() -> float | None:
    return pynvml.nvmlDeviceGetTotalEnergyConsumption(_GPU) / 1000 if _GPU else None


def istante() -> dict:
    m = psutil.virtual_memory()
    d = {"ram_libera_gb": round(m.available / GB, 2), "ram_totale_gb": round(m.total / GB, 1), "cpu_pct": psutil.cpu_percent()}
    if _GPU:
        v = pynvml.nvmlDeviceGetMemoryInfo(_GPU)
        d |= {"vram_usata_gb": round(v.used / GB, 2), "vram_totale_gb": round(v.total / GB, 1), "vram_libera_gb": round(v.free / GB, 2),
              "gpu_w": round(pynvml.nvmlDeviceGetPowerUsage(_GPU) / 1000, 1), "gpu_pct": pynvml.nvmlDeviceGetUtilizationRates(_GPU).gpu}
    return d


def ollama_occupato() -> list[str]:
    """Modelli che Ollama tiene in memoria: se ce ne sono, lo swarm principale (o altro) sta usando la GPU."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=3) as r:
            return [m["name"] for m in json.load(r).get("models", [])]
    except OSError:
        return []


def aspetta_via_libera(limiti: dict, avvisa=lambda t: None) -> None:
    """Aspetta che Ollama sia scarico e che ci sia RAM; se non succede entro il limite si arrende con un errore."""
    fine, detto = time.time() + limiti["attesa_ollama_s"], False
    while True:
        occ, libera = ollama_occupato(), istante()["ram_libera_gb"]
        if not occ and libera >= limiti["ram_libera_min_gb"]:
            return
        motivo = f"Ollama sta usando {', '.join(occ)}" if occ else f"RAM libera {libera} GB"
        if not detto:
            avvisa(f"in attesa: {motivo}")
            detto = True
        if time.time() > fine:
            raise RuntimeError(f"nessun via libera entro {limiti['attesa_ollama_s']} s: {motivo}")
        time.sleep(5)


def fondo_w(secondi: float = 3) -> float | None:
    """Potenza della GPU a riposo, da togliere alle misure."""
    e, t = energia_j(), time.monotonic()
    if e is None:
        return None
    time.sleep(secondi)
    return round((energia_j() - e) / (time.monotonic() - t), 1)


class Misura:
    """Energia lorda e netta, durata, picchi di RAM e VRAM e secondi di CPU dei server, dentro un blocco with."""

    def __init__(self, fondo: float | None, pids=lambda: []):
        self.fondo, self.pids, self.dati = fondo, pids, {}

    def _campiona(self):
        while not self._fine.wait(0.5):
            i = istante()
            self._ram = max(self._ram, i["ram_totale_gb"] - i["ram_libera_gb"])
            self._vram = max(self._vram, i.get("vram_usata_gb", 0))
            for p in self.pids():
                try:
                    pr = psutil.Process(p)
                    t = pr.cpu_times()
                    self._cpu[p] = t.user + t.system
                    self._rss = max(self._rss, pr.memory_info().rss / GB)
                except psutil.Error:
                    pass

    def __enter__(self):
        self._fine, self._ram, self._vram, self._rss, self._cpu = threading.Event(), 0.0, 0.0, 0.0, {}
        self._e, self._t = energia_j(), time.monotonic()
        self._th = threading.Thread(target=self._campiona, daemon=True)
        self._th.start()
        return self

    def __exit__(self, *_):
        self._fine.set()
        self._th.join()
        s, e = time.monotonic() - self._t, energia_j()
        lorda = None if e is None else e - self._e
        netta = None if lorda is None or self.fondo is None else max(0.0, lorda - self.fondo * s)
        self.dati = {"secondi": round(s, 1), "energia_lorda_j": lorda and round(lorda), "energia_netta_j": netta and round(netta),
                     "ram_picco_gb": round(self._ram, 1), "vram_picco_gb": round(self._vram, 1),
                     "server_ram_picco_gb": round(self._rss, 2), "cpu_server_s": round(sum(self._cpu.values()), 1)}
        return False
