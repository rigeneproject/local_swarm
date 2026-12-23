"""Da adattatore PEFT (adapter_model.safetensors + adapter_config.json) a GGUF per llama-server, solo per Qwen3.

Controlla ogni tensore contro il modello base: un adattatore nato da un altro modello viene rifiutato."""
from __future__ import annotations

import array
import json
import re
import struct
from pathlib import Path

from .gguf_mini import leggi, scrivi_lora

NOMI = {"self_attn.q_proj": "attn_q", "self_attn.k_proj": "attn_k", "self_attn.v_proj": "attn_v", "self_attn.o_proj": "attn_output",
        "mlp.gate_proj": "ffn_gate", "mlp.up_proj": "ffn_up", "mlp.down_proj": "ffn_down"}
_FORMA = re.compile(r"layers\.(\d+)\.(.+?)\.lora_([AB])(?:\.default)?\.weight$")


def _float32(dati: bytes, tipo: str) -> bytes:
    if tipo == "F32":
        return dati
    if tipo == "BF16":      # i 16 bit alti di un float32
        return array.array("I", (x << 16 for x in array.array("H", dati))).tobytes()
    if tipo == "F16":
        n = len(dati) // 2
        return struct.pack(f"<{n}f", *struct.unpack(f"<{n}e", dati))
    raise ValueError(f"tipo di dati non gestito: {tipo}")


def converti(cartella: Path, base: Path, uscita: Path) -> dict:
    conf = json.loads((cartella / "adapter_config.json").read_text("utf-8"))
    for k in ("use_dora", "use_rslora", "modules_to_save", "rank_pattern", "alpha_pattern"):
        if conf.get(k):
            raise ValueError(f"opzione PEFT non gestita: {k}")
    meta, tensori = leggi(base)
    if meta["general.architecture"] != "qwen3":
        raise ValueError("il convertitore vale solo per Qwen3")
    grezzo = (cartella / "adapter_model.safetensors").read_bytes()
    n = struct.unpack("<Q", grezzo[:8])[0]
    indice, corpo = json.loads(grezzo[8:8 + n]), memoryview(grezzo)[8 + n:]
    fuori, visti = [], {}
    for nome, d in sorted(indice.items()):
        if nome == "__metadata__":
            continue
        m = _FORMA.search(nome)
        if not m or m[2] not in NOMI:
            raise ValueError(f"tensore non previsto: {nome}")
        g = f"blk.{m[1]}.{NOMI[m[2]]}.weight"
        n_in, n_out = tensori[g]
        r = conf["r"]
        attesa = [r, n_in] if m[3] == "A" else [n_out, r]
        if d["shape"] != attesa:
            raise ValueError(f"{nome}: forma {d['shape']}, il modello base vuole {attesa}")
        a, b = d["data_offsets"]
        fuori.append((f"{g}.lora_{m[3].lower()}", (attesa[1], attesa[0]), _float32(bytes(corpo[a:b]), d["dtype"])))
        visti.setdefault(g, set()).add(m[3])
    if not visti or any(v != {"A", "B"} for v in visti.values()):
        raise ValueError("adattatore vuoto o con coppie A/B incomplete")
    scrivi_lora(uscita, "qwen3", conf["lora_alpha"], fuori)
    return {"tensori": len(fuori), "moduli": len(visti), "rango": conf["r"], "byte": uscita.stat().st_size}
