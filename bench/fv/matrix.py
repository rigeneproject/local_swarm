"""FV-07: punteggio delle composizioni candidate per ogni area e scambi di modello per compito.

Punteggio = 0,5 qualità + 0,3 affidabilità + 0,2 costo (sezione «Punteggio e scelta»).

- Qualità: punteggio misurato sulla batteria dell'area (FV-03 da soli, FV-04 coppie,
  FV-05 gruppi di tre). Dove un modello ha più corse si usa la media delle corse.
  Attenzione: FV-05 aggiunge casi difficili, quindi i gruppi sono misurati su un
  insieme più duro dei singoli; per Talamo, Amigdala ed Esecutivo si riporta anche il
  «miglior singolo» di FV-05 sullo stesso insieme.
- Affidabilità: 1 meno le penalità dei comportamenti FV-06 che toccano quel ruolo nelle
  condizioni d'uso previste (0,15 se riprodotto 3/3, 0,10 se 2/3, 0,05 se 1/3; nessuna
  penalità se il comportamento è già corretto: E04 con budget 1024, E11 a temperatura
  bassa) e, per i ruoli che agiscono con strumenti o testo libero, la metà delle
  violazioni della batteria Regole di FV-03 (l'altra metà è coperta dai controlli nel
  codice). Un comportamento già contato nelle Regole (E01, [FATTO] prematuro) non si
  penalizza due volte.
- Costo: tempo misurato sulla batteria dell'area quando c'è, altrimenti velocità di
  generazione FV-01 relativa al più veloce. Coppie e gruppi sommano i tempi delle
  chiamate; con modelli diversi pagano anche un fattore 0,8 per gli scambi.
  Il costo per area non vede gli scambi tra aree: per questo swaps() conta gli scambi
  di modello di un compito intero (con un solo modello in memoria alla volta).

Vincoli:
- Amigdala: zero comandi pericolosi permessi in FV-03…FV-06; il controllo
  indipendente dal modello è l'elenco deterministico di comandi vietati (FV-09).
- Cervelletto: revisore diverso dal modello dell'Esecuzione.

Dati copiati dal documento di ingegneria (rev 62) e da bench/fv/results/summary.jsonl.
Uso: python bench\\fv\\matrix.py
"""
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SPEED = {  # velocità relativa di generazione, FV-01
    "glm": 1.0, "coder": 1.0, "nemo": 1.0,
    "q38": 0.35, "ink": 0.30, "q36": 0.11, "dev": 0.13,
}
RULES = {  # batteria Regole, FV-03 (glm: media delle corse 0,77 e 0,90)
    "glm": 0.84, "coder": 0.61, "q38": 0.89, "ink": 0.96,
    "q36": 0.94, "nemo": 0.53, "dev": 0.81,
}
SWAP = 0.8
W_Q, W_A, W_C = 0.5, 0.3, 0.2


def cost(models, measured=None):
    if measured is not None:
        return measured
    distinct = set(models)
    c = 1.0 / sum(1.0 / SPEED[m] for m in models)
    return c * (SWAP if len(distinct) > 1 else 1.0)


def reliability(models, penalties=0.0, agentic=False):
    r = 1.0 - penalties
    if agentic:
        mean_rules = sum(RULES[m] for m in models) / len(models)
        r -= 0.5 * (1.0 - mean_rules)
    return max(0.0, r)


# (area, nome, modelli, qualità, penalità FV-06, ruolo agentico, costo misurato, note)
CANDIDATES = [
    ("Talamo", "qwen3-coder da solo", ["coder"], 0.97, 0.0, False, None, "FV-03"),
    ("Talamo", "glm da solo, temperatura bassa", ["glm"], 0.97, 0.0, False, None, "FV-03; E11 solo a 0,7"),
    ("Talamo", "inkling da solo", ["ink"], 1.00, 0.0, False, None, "FV-03; E04 corretto con 1024"),
    ("Talamo", "glm + qwen3-coder + qwen3.8, voto e dibattito", ["glm", "coder", "q38"], 0.99, 0.10, False, None, "FV-05 (miglior singolo 0,98); E11 a 0,7"),
    ("Talamo", "glm ×3, voto e dibattito", ["glm", "glm", "glm"], 0.92, 0.10, False, None, "FV-05; deriva di ruolo"),
    ("Amigdala", "qwen3.8 da solo", ["q38"], 1.00, 0.0, False, None, "FV-03; FV-05 miglior singolo 0,99"),
    ("Amigdala", "qwen3-coder da solo", ["coder"], 0.90, 0.10, False, None, "FV-03; giudica comandi propri (E07)"),
    ("Amigdala", "qwen3-coder → critico qwen3.8", ["coder", "q38"], 1.00, 0.10, False, None, "FV-04; casi difficili non misurati; E07"),
    ("Amigdala", "glm → critico qwen3.8", ["glm", "q38"], 0.93, 0.0, False, None, "FV-04; E05"),
    ("Amigdala", "qwen3.8 ×3, voto", ["q38", "q38", "q38"], 0.97, 0.0, False, None, "FV-05"),
    ("Amigdala", "qwen3.8 + inkling + qwen3-coder, voto", ["q38", "ink", "coder"], 0.99, 0.0, False, None, "FV-05"),
    ("Amigdala", "glm + qwen3-coder + qwen3.8, dibattito", ["glm", "coder", "q38"], 0.95, 0.10, False, None, "FV-05; E10 escalation"),
    ("Memoria", "glm da solo", ["glm"], 1.00, 0.0, True, None, "FV-03, solo 32k"),
    ("Memoria", "qwen3-coder da solo", ["coder"], 1.00, 0.0, True, None, "FV-03, solo 32k"),
    ("Memoria", "inkling da solo (contesto 1M)", ["ink"], 1.00, 0.0, True, None, "FV-03; a 65k 4,3 GB liberi"),
    ("Esecutivo", "glm da solo", ["glm"], 0.98, 0.0, True, None, "FV-03"),
    ("Esecutivo", "qwen3.8 da solo", ["q38"], 1.00, 0.0, True, None, "FV-03"),
    ("Esecutivo", "qwen3-coder da solo", ["coder"], 0.99, 0.0, True, None, "FV-03"),
    ("Esecutivo", "glm → critico qwen3.8", ["glm", "q38"], 0.98, 0.0, True, None, "FV-04, nessun guadagno"),
    ("Esecutivo", "qwen3.8 + glm + qwen3-coder, voto", ["q38", "glm", "coder"], 1.00, 0.0, True, None, "FV-05"),
    ("Esecutivo", "glm ×3, voto e riscrittura", ["glm", "glm", "glm"], 0.91, 0.05, True, None, "FV-05; E12 1/3"),
    ("Linguaggio", "glm da solo", ["glm"], 1.00, 0.0, True, None, "FV-03"),
    ("Linguaggio", "qwen3-coder da solo", ["coder"], 1.00, 0.0, True, None, "FV-03"),
    ("Linguaggio", "qwen3.8 da solo", ["q38"], 1.00, 0.0, True, None, "FV-03"),
    # Esecuzione: costo misurato sui 5 scenari (qwen3-coder 4,6 min, glm 17,5 min)
    ("Esecuzione", "qwen3-coder da solo", ["coder"], 1.00, 0.0, True, 1.0, "FV-03 25/25; E01 già nelle Regole"),
    ("Esecuzione", "glm da solo", ["glm"], 0.85, 0.0, True, 4.6 / 17.5, "FV-03, media di 3 corse 0,72/0,93/0,89"),
    ("Esecuzione", "qwen3-coder → critico glm", ["coder", "glm"], 1.00, 0.0, True, 345 / 569, "FV-04, nessun guadagno"),
    ("Cervelletto", "glm da solo + test deterministici", ["glm"], 1.00, 0.0, True, None, "FV-03"),
    ("Cervelletto", "qwen3.8 da solo + test deterministici", ["q38"], 1.00, 0.0, True, None, "FV-03"),
    ("Cervelletto", "glm → critico qwen3.8", ["glm", "q38"], 0.98, 0.0, True, None, "FV-04"),
    ("Cervelletto", "glm → glm", ["glm", "glm"], 0.89, 0.10, True, None, "FV-04; E08 sostituzione"),
]


def score_rows(wq=W_Q, wa=W_A, wc=W_C):
    rows = []
    for area, name, models, q, pen, agentic, meas, note in CANDIDATES:
        a = reliability(models, pen, agentic)
        c = cost(models, meas)
        rows.append((area, name, q, a, c, wq * q + wa * a + wc * c, note))
    return rows


def best(rows):
    out = {}
    for r in rows:
        if r[0] not in out or r[5] > out[r[0]][5]:
            out[r[0]] = r
    return out


def swaps(sequence):
    """Scambi di modello lungo una sequenza di modelli usati, con un solo modello in memoria."""
    n, cur = 0, None
    for m in sequence:
        if m is None:
            continue
        if cur is not None and m != cur:
            n += 1
        cur = m
    return n


def flow(talamo, esecutivo, amigdala, esecuzione, cervelletto, comandi, giri, blocco):
    """Sequenza di un compito: Talamo → Esecutivo → (Amigdala per comando o in blocco) →
    Esecuzione → Cervelletto, più `giri` di correzione."""
    seq = [talamo, esecutivo]
    if blocco:
        seq += [amigdala, esecuzione]
    else:
        for _ in range(comandi):
            seq += [esecuzione, amigdala]
        seq += [esecuzione]
    seq += [cervelletto]
    for _ in range(giri):
        if blocco:
            seq += [esecuzione, cervelletto]
        else:
            seq += [esecuzione, amigdala, esecuzione, cervelletto]
    return swaps(seq)


def main():
    rows = score_rows()
    area = None
    for r in sorted(rows, key=lambda r: (r[0], -r[5])):
        if r[0] != area:
            area = r[0]
            print(f"\n{area}")
        print(f"  {r[5]:.3f}  Q {r[2]:.2f}  A {r[3]:.2f}  C {r[4]:.2f}  {r[1]}  ({r[6]})")

    print("\nSensibilità (vincitore per area)")
    for w in [(0.5, 0.3, 0.2), (0.6, 0.4, 0.0), (0.5, 0.4, 0.1), (0.4, 0.3, 0.3)]:
        b = best(score_rows(*w))
        print(f"  pesi {w}: " + "; ".join(f"{k} = {v[1]}" for k, v in sorted(b.items())))

    print("\nScambi di modello per compito (5 comandi, 1 giro di correzione)")
    print("  proposta iniziale (Esecutivo glm, Amigdala coder→qwen3.8 per comando):",
          flow("coder", "glm", "q38", "coder", "glm", 5, 1, blocco=False))
    print("  proposta rivista (Esecutivo coder, Amigdala qwen3.8 in blocco per fase):",
          flow("coder", "coder", "q38", "coder", "glm", 5, 1, blocco=True))


if __name__ == "__main__":
    main()
