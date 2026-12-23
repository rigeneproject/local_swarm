"""Lettura dell'intestazione di un file GGUF e scrittura di piccoli adattatori LoRA (solo libreria standard).

Serve a due cose: sapere qual e' il modello base esatto di un file (un LoRA vale solo per il suo modello base)
e costruire adattatori finti per provare la catena di caricamento senza addestrare niente."""
from __future__ import annotations

import random
import struct
from pathlib import Path

_FISSI = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}


def leggi(percorso: Path) -> tuple[dict, dict]:
    """(metadati, tensori): di ogni tensore le dimensioni; le liste lunghe dei metadati diventano la loro lunghezza."""
    with open(percorso, "rb") as f:
        def num(fmt):
            return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]

        def testo():
            return f.read(num("Q")).decode("utf-8", "replace")

        def valore(t):
            if t == 8:
                return testo()
            if t == 9:
                sotto, n = num("I"), num("Q")
                v = [valore(sotto) for _ in range(n)]
                return v if n <= 16 else f"<lista di {n}>"
            return num(_FISSI[t])

        if f.read(4) != b"GGUF":
            raise ValueError(f"non e' un file GGUF: {percorso}")
        num("I")
        n_tensori, n_meta = num("Q"), num("Q")
        meta = {}
        for _ in range(n_meta):
            k = testo()
            meta[k] = valore(num("I"))
        tensori = {}
        for _ in range(n_tensori):
            nome = testo()
            dim = [num("Q") for _ in range(num("I"))]
            num("I"), num("Q")
            tensori[nome] = dim
    return meta, tensori


def scrivi_lora_finto(base: Path, uscita: Path, ampiezza: float, rango: int = 4, seme: int = 1) -> None:
    """Adattatore LoRA con valori casuali su blk.0.attn_q; ampiezza 0 = adattatore nullo."""
    meta, tensori = leggi(base)
    n_in, n_out = tensori["blk.0.attn_q.weight"]
    rng = random.Random(seme)

    def s(t):
        b = t.encode()
        return struct.pack("<Q", len(b)) + b

    def dati(n):
        return struct.pack(f"<{n}f", *(rng.gauss(0, 1) * ampiezza for _ in range(n)))

    kv = [s("general.type") + struct.pack("<I", 8) + s("adapter"),
          s("general.architecture") + struct.pack("<I", 8) + s(meta["general.architecture"]),
          s("adapter.type") + struct.pack("<I", 8) + s("lora"),
          s("adapter.lora.alpha") + struct.pack("<If", 6, float(rango))]
    pezzi = [("blk.0.attn_q.weight.lora_a", (n_in, rango)), ("blk.0.attn_q.weight.lora_b", (rango, n_out))]
    testa = b"GGUF" + struct.pack("<IQQ", 3, len(pezzi), len(kv)) + b"".join(kv)
    corpo, spost = b"", 0
    for nome, (a, b) in pezzi:
        testa += s(nome) + struct.pack("<IQQIQ", 2, a, b, 0, spost)
        blocco = dati(a * b)
        blocco += b"\0" * (-len(blocco) % 32)
        corpo += blocco
        spost += len(blocco)
    testa += b"\0" * (-len(testa) % 32)
    uscita.write_bytes(testa + corpo)
