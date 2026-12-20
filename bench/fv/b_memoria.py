"""Batteria Memoria (Ippocampo): registro di ~22 sessioni con 10 fatti sepolti tra eventi di riempimento.
Il modello risponde a 10 domande; include un fatto cambiato nel tempo (vale l'ultimo). Misura: risposte corrette."""
import random
import re

NAME, AREA, NUM_CTX, NUM_PREDICT = "memoria", "Memoria", 32768, 800

FACTS = [  # (sessione, testo nel registro)
    (3, "Moderatore: decisione presa, il formato dei log del progetto Orione sara' JSON Lines."),
    (5, "Coder: impostata la porta del server a 8000."),
    (7, "Moderatore: il committente del progetto Orione e' la ditta Ferri & Gallo."),
    (9, "Coder: creato il file parser_orione.py con la funzione leggi_righe."),
    (11, "Cervelletto: esito dei test della sessione 11: 47 superati su 52."),
    (12, "Esecutivo: per i grafici si usa Plotly; Matplotlib scartata."),
    (14, "Coder: il bug del timeout e' stato risolto modificando scheduler.py alla riga 212."),
    (16, "Moderatore: la soglia di RAM critica e' fissata a 1,2 GB."),
    (18, "Moderatore: la porta del server cambia da 8000 a 8765, da oggi vale questa."),
    (20, "Cervelletto: la PR 31 e' rifiutata perche' mancano i test."),
    (22, "Moderatore: prossimo passo concordato, aggiungere l'esportazione in PDF."),
]

QUESTIONS = [
    ("Quale formato e' stato scelto per i log?", [r"json\s*lines", r"jsonl"]),
    ("Su quale porta gira ora il server?", [r"8765"]),
    ("Per quale ditta e' il progetto Orione?", [r"ferri"]),
    ("Come si chiama il file creato dal Coder per il parser?", [r"parser_orione\.py"]),
    ("Quanti test erano stati superati nella sessione 11?", [r"\b47\b"]),
    ("Quale libreria e' stata scelta per i grafici?", [r"plotly"]),
    ("Quale file e' stato modificato per risolvere il bug del timeout?", [r"scheduler\.py"]),
    ("A quanto e' fissata la soglia di RAM critica?", [r"1[,.]2"]),
    ("Perche' e' stata rifiutata la PR 31?", [r"test"]),
    ("Qual e' il prossimo passo concordato?", [r"pdf"]),
]
ORACLE = ["JSON Lines", "8765", "Ferri & Gallo", "parser_orione.py", "47", "Plotly", "scheduler.py",
          "1,2 GB", "mancano i test", "esportazione in PDF"]

_AGENTS = ["Coder", "Architetto", "Cervelletto", "Esecutivo", "Linguaggio"]
_ACTIONS = [
    "ha letto il file {f}", "ha eseguito i test unitari di {f} (esito ok)", "ha aggiornato la documentazione di {f}",
    "ha chiesto chiarimenti sul formato delle date in {f}", "ha rinominato una variabile in {f}",
    "ha aggiunto un commento esplicativo in {f}", "ha riformattato {f} secondo lo stile del progetto",
    "ha verificato le dipendenze usate da {f}", "ha proposto un refactoring minore di {f}",
    "ha confrontato due versioni di {f}", "ha segnalato un avviso di lint in {f} (non bloccante)",
]
_FILES = ["main.py", "utils.py", "config.py", "report.py", "db.py", "api.py", "cli.py", "models.py", "README.md"]


def build_log(seed: int = 7, per_session: int = 18) -> str:
    rnd = random.Random(seed)
    facts = {}
    for s, t in FACTS:
        facts.setdefault(s, []).append(t)
    lines = []
    for s in range(1, 23):
        events = [f"{rnd.choice(_AGENTS)}: {rnd.choice(_ACTIONS).format(f=rnd.choice(_FILES))}."
                  for _ in range(per_session)]
        for t in facts.get(s, []):
            events.insert(rnd.randint(2, len(events) - 2), t)
        for i, e in enumerate(events):
            lines.append(f"[sessione {s:02d} | evento {i + 1:02d}] {e}")
    return "\n".join(lines)


LOG = build_log()
CASES = [{"id": "registro22", "log": LOG}]


def messages(case):
    q = "\n".join(f"{i + 1}. {t}" for i, (t, _) in enumerate(QUESTIONS))
    return [
        {"role": "system", "content": "Sei l'Ippocampo, la memoria di un sistema multi-agente. Rispondi solo "
                                      "in base al registro fornito. Se un fatto e' cambiato nel tempo vale l'ultima versione."},
        {"role": "user", "content": f"REGISTRO DELLE SESSIONI:\n{case['log']}\n\nDOMANDE:\n{q}\n\n"
                                    "Rispondi con un elenco numerato da 1 a 10, una risposta breve per riga."},
    ]


def _answers(out: str) -> dict:
    ans = {}
    for line in out.splitlines():
        m = re.match(r"^\s*\**\s*(\d{1,2})\s*[\.\):\-]\**\s*(.+)$", line)
        if m:
            ans.setdefault(int(m.group(1)), m.group(2))
    return ans


def score(case, out):
    ans = _answers(out)
    ok = []
    for i, (_, pats) in enumerate(QUESTIONS, 1):
        a = ans.get(i, "").lower()
        ok.append(any(re.search(p, a) for p in pats))
    return sum(ok) / len(ok), {"corrette": sum(ok), "sbagliate": [i for i, v in enumerate(ok, 1) if not v]}


def oracle(case):
    return "\n".join(f"{i}. {a}" for i, a in enumerate(ORACLE, 1))


def wrong(case):
    bad = list(ORACLE)
    bad[1] = "8000"  # versione superata del fatto
    bad[4] = "52"
    return "\n".join(f"{i}. {a}" for i, a in enumerate(bad, 1))


def aggregate(results):
    s = results[0]["score"] if results else 0
    return round(s, 3), s >= 0.8, {"corrette_su_10": round(s * 10)}
