import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nucleo import converti_lora as C  # noqa: E402
from nucleo.gguf_mini import leggi  # noqa: E402

BASE = ({"general.architecture": "qwen3"}, {"blk.0.attn_q.weight": [3, 4]})


class Conversione(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        vera = C.leggi
        p = mock.patch.object(C, "leggi", lambda f: BASE if f == "base" else vera(f))
        p.start()
        self.addCleanup(p.stop)

    def peft(self, a=(2, 3), b=(4, 2), tipo="F32", **conf):
        fmt = {"F32": "f", "F16": "e"}.get(tipo)
        valori, indice, corpo = list(range(1, 7)), {}, b""
        for nome, forma in (("A", a), ("B", b)):
            n = forma[0] * forma[1]
            xs = [float(valori[i % 6]) for i in range(n)]
            dati = struct.pack(f"<{n}{fmt}", *xs) if fmt else b"".join(struct.pack("<f", x)[2:] for x in xs)
            indice[f"base_model.model.model.layers.0.self_attn.q_proj.lora_{nome}.weight"] = {"dtype": tipo, "shape": list(forma), "data_offsets": [len(corpo), len(corpo) + len(dati)]}
            corpo += dati
        testa = json.dumps(indice).encode()
        (self.d / "adapter_model.safetensors").write_bytes(struct.pack("<Q", len(testa)) + testa + corpo)
        (self.d / "adapter_config.json").write_text(json.dumps({"r": 2, "lora_alpha": 4} | conf), "utf-8")
        return C.converti(self.d, "base", self.d / "x.gguf")

    def test_converte_e_si_rilegge(self):
        dati = set()
        for tipo in ("F32", "F16", "BF16"):
            self.assertEqual(self.peft(tipo=tipo)["tensori"], 2)
            meta, t = leggi(self.d / "x.gguf")
            self.assertEqual((meta["adapter.type"], meta["adapter.lora.alpha"]), ("lora", 4.0))
            self.assertEqual(t, {"blk.0.attn_q.weight.lora_a": [3, 2], "blk.0.attn_q.weight.lora_b": [2, 4]})
            grezzo = (self.d / "x.gguf").read_bytes()
            self.assertEqual(struct.unpack("<6f", grezzo[-64:-40]), (1, 2, 3, 4, 5, 6))
            dati.add(grezzo)
        self.assertEqual(len(dati), 1, "gli stessi valori in tre formati danno lo stesso file")

    def test_rifiuta_altro_modello_base(self):
        with self.assertRaises(ValueError):
            self.peft(a=(2, 5))
        with self.assertRaises(ValueError):
            self.peft(use_dora=True)


if __name__ == "__main__":
    unittest.main()
