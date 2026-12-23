"""Confronto dei modelli candidati sui primi 32 compiti di esperienza, senza memoria: qualita', tempo, energia, VRAM."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nucleo import compiti  # noqa: E402
from nucleo.epigenoma import INIZIALE, RADICE, scrivi  # noqa: E402
from nucleo.organismo import Organismo  # noqa: E402

# nome ollama, paralleli, token di ragionamento (0 = risposta diretta)
CANDIDATI = [("hermes3:latest", 4, 0), ("mistral-nemo:latest", 4, 0), ("qwen2.5-coder:14b", 2, 0), ("qwen3:4b", 4, 500), ("qwen3:4b", 4, 1500), ("qwen3:4b", 4, 3000)]


def main(scelti):
    prova, out = compiti.insieme("esperienza")[:32], []
    for i in scelti:
        nome, par, pens = CANDIDATI[i]
        org = Organismo()
        liv = "rapido"
        m = org.motori[liv]
        m.conf, m.paralleli = m.conf | {"ollama": nome, "contesto": 4096 + pens}, par
        r = org.lotto(prova, INIZIALE | {"rotta": [liv], "riflesso": False, "pensiero": {"rapido": pens}}, titolo=f"Scelta modelli: {nome}" + (f", {pens} token di ragionamento" if pens else ""))
        out.append({"modello": nome, "pensiero": pens, "risolti": r["risolti"], "su": r["compiti"], "token": r["token_out"][liv], "j_per_risolto": r["j_per_risolto"], **r["misure"]})
        print(json.dumps(out[-1]), flush=True)
        scrivi(RADICE / "risultati" / f"scelta_modelli_{i}.json", out[-1])


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or range(len(CANDIDATI)))
