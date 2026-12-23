"""Interfaccia di sola osservazione su http://127.0.0.1:9093. Legge i file dell'organismo e le misure del PC.

Non ha comandi: nessuna richiesta puo' avviare, fermare o modificare qualcosa. Ascolta solo da questo PC."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import psutil

from nucleo import metabolismo
from nucleo.epigenoma import RADICE

PORTA = 9093


class _Cpu:
    """Percentuale di CPU fra una lettura e l'altra. psutil.cpu_percent la tiene per thread e qui ogni richiesta ha il suo:
    darebbe sempre 0."""

    def __init__(self):
        self.lk, self.prima, self.quando, self.valore = threading.Lock(), psutil.cpu_times(), time.monotonic(), 0.0

    def leggi(self) -> float:
        with self.lk:
            if time.monotonic() - self.quando >= 0.5:
                ora = psutil.cpu_times()
                tot = sum((ora.user, ora.system, ora.idle)) - sum((self.prima.user, self.prima.system, self.prima.idle))
                if tot > 0:
                    self.valore = round(100 * (1 - (ora.idle - self.prima.idle) / tot), 1)
                self.prima, self.quando = ora, time.monotonic()
            return self.valore


CPU = _Cpu()


def _json(p: Path, altrimenti=None):
    try:
        return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError):
        return altrimenti


def _coda(p: Path, n: int) -> list[dict]:
    """Le ultime n righe di un file jsonl, senza leggerlo tutto."""
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 1200 * n))
            righe = f.read().decode("utf-8", "replace").splitlines()[-n:]
    except OSError:
        return []
    out = []
    for r in righe:
        try:
            out.append(json.loads(r))
        except ValueError:
            pass
    return out


def quadro(radice: Path = RADICE) -> dict:
    gen = [_json(f) for f in sorted((radice / "epigenoma" / "versioni").glob("g*.json"))]
    ora = _json(radice / "epigenoma" / "fenotipo.json")
    ep = _coda(radice / "epigenoma" / "episodi.jsonl", 2000)
    try:
        con = [r for r in (radice / "epigenoma" / "dati_lora" / "rapido_sft.jsonl").read_text("utf-8").splitlines() if r]
    except OSError:
        con = []
    return {"stato": _json(radice / "vivo" / "stato.json", {}), "pc": metabolismo.istante() | {"cpu_pct": CPU.leggi()}, "ollama": metabolismo.ollama_occupato(),
            "genoma": _json(radice / "genoma" / "genoma.json", {}), "generazioni": [g for g in [*gen, ora] if g],
            "memoria": {"episodi": len(ep), "risolti": sum(bool(e.get("risolto")) for e in ep),
                        "abilita": len(list((radice / "genoma" / "abilita").glob("*.json"))), "lezioni_lora": len(con),
                        "adattatori": len(list((radice / "epigenoma" / "adattatori").glob("*.gguf")))},
            "lotti": [{k: v for k, v in r.items() if k != "fenotipo"} for r in _coda(radice / "vivo" / "lotti.jsonl", 14)][::-1],
            "eventi": _coda(radice / "vivo" / "eventi.jsonl", 60)[::-1]}


class Gestore(BaseHTTPRequestHandler):
    def _invia(self, corpo: bytes, tipo: str, codice: int = 200):
        self.send_response(codice)
        for k, v in (("Content-Type", tipo), ("Content-Length", str(len(corpo))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                     ("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"):
            return self._invia(b"richiesta rifiutata", "text/plain", 403)
        via = urlparse(self.path)
        if via.path == "/":
            return self._invia((Path(__file__).parent / "index.html").read_bytes(), "text/html; charset=utf-8")
        if via.path == "/api/quadro":
            return self._invia(json.dumps(quadro(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        return self._invia(b"non trovato", "text/plain", 404)

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False       # su Windows eviterebbe l'errore di porta occupata


def servi(porta: int = PORTA) -> int:
    with Server(("127.0.0.1", porta), Gestore) as s:
        print(f"Interfaccia dello swarm organismo: http://127.0.0.1:{porta}", flush=True)
        try:
            s.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
