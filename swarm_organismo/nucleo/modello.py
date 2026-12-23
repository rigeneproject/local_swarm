"""I due modelli: un processo llama-server ciascuno (quello incluso in Ollama), sui file gia' scaricati da Ollama.

Perche' non l'API di Ollama: qui servono gli adattatori LoRA scambiabili a ogni richiesta sullo stesso modello base.
I pesi base si leggono soltanto."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from pathlib import Path

from .verificatore import _Limiti

BLOB = Path.home() / ".ollama" / "models"
LLAMA = Path.home() / "AppData" / "Local" / "Programs" / "Ollama" / "lib" / "ollama"


def file_modello(nome: str) -> Path:
    n, _, tag = nome.partition(":")
    man = json.loads((BLOB / "manifests" / "registry.ollama.ai" / "library" / n / (tag or "latest")).read_text("utf-8"))
    d = next(x["digest"] for x in man["layers"] if x["mediaType"].endswith("image.model"))
    return BLOB / "blobs" / d.replace(":", "-")


def _legato(proc) -> object:
    """Job Windows: se l'organismo si chiude, si chiude anche il server del modello."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    job, lim = k.CreateJobObjectW(None, None), _Limiti(flag=0x2000)
    k.SetInformationJobObject(job, 9, ctypes.byref(lim), ctypes.sizeof(lim))
    k.AssignProcessToJobObject(job, int(proc._handle))
    return job


class Motore:
    def __init__(self, nome: str, conf: dict, registro: Path, paralleli: int = 4, sonno_s: int = 45, adattatori: list[Path] = ()):
        self.nome, self.conf, self.registro, self.paralleli, self.sonno_s = nome, conf, registro, paralleli, sonno_s
        self.adattatori, self.proc = list(adattatori), None

    def accendi(self) -> float:
        if self.proc and self.proc.poll() is None:
            return 0.0
        env = dict(os.environ)
        env["PATH"] = f"{LLAMA / 'cuda_v13'};{LLAMA};" + env["PATH"]
        env["GGML_BACKEND_PATH"] = str(LLAMA / "cuda_v13" / "ggml-cuda.dll")
        arg = [str(LLAMA / "llama-server.exe"), "-m", str(file_modello(self.conf["ollama"])), "--host", "127.0.0.1", "--port", str(self.conf["porta"]),
               "-c", str(self.conf["contesto"] * self.paralleli), "-np", str(self.paralleli), "-ngl", "99", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
               "--sleep-idle-seconds", str(self.sonno_s),
               # misurato il 23/12/2026: RAM del server da 3,7 a 0,8 GB e 42% di CPU in meno, senza perdere velocita'
               "--cache-ram", "0", "--poll", "0", "-t", "2", "--load-mode", "none"]
        if self.adattatori:
            arg += ["--lora", ",".join(map(str, self.adattatori)), "--lora-init-without-apply"]
        t0 = time.monotonic()
        with open(self.registro, "w", encoding="utf-8") as log:
            self.proc = subprocess.Popen(arg, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x08000000)
        self.job = _legato(self.proc)
        while True:
            try:
                self._http("/health", None, 3)
                break
            except (OSError, ValueError):
                if self.proc.poll() is not None or time.monotonic() - t0 > 90:
                    self.spegni()
                    raise RuntimeError(f"{self.nome}: il server del modello non parte, vedi {self.registro}")
                time.sleep(0.2)
        if "no usable GPU" in self.registro.read_text("utf-8", "replace"):
            self.spegni()
            raise RuntimeError(f"{self.nome}: GPU non disponibile, mi fermo per non occupare la CPU")
        return time.monotonic() - t0

    def spegni(self):
        if self.proc:
            self.proc.kill()
            self.proc.wait()
            self.proc = None

    def _http(self, via, dati, attesa):
        r = urllib.request.Request(f"http://127.0.0.1:{self.conf['porta']}{via}", headers={"Content-Type": "application/json"},
                                   data=None if dati is None else json.dumps(dati).encode())
        with urllib.request.urlopen(r, timeout=attesa) as x:
            return json.load(x)

    def chiedi(self, messaggi: list[dict], massimo: int = 700, pensiero: int = 0, adattatore: int | None = None) -> dict:
        d = {"messages": messaggi, "temperature": 0, "max_tokens": massimo + pensiero, "cache_prompt": True}
        if pensiero:
            d["thinking_budget_tokens"] = pensiero
        if self.adattatori:     # la scala va detta sempre: senza, il server applica tutti gli adattatori
            d["lora"] = [{"id": i, "scale": 1.0 if i == adattatore else 0.0} for i in range(len(self.adattatori))]
        r = self._http("/v1/chat/completions", d, 300)
        return {"testo": r["choices"][0]["message"].get("content") or "", "token_in": r["usage"]["prompt_tokens"],
                "token_out": r["usage"]["completion_tokens"], "fine": r["choices"][0].get("finish_reason")}
