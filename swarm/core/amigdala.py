"""Area Amigdala (F1-05): parere di rischio su ogni comando prima che arrivi al Moderatore.

Decisione (FV-11): regole v2 (swarm/rules/amigdala_v2.py, congelate) e valutatore LLM; vale la piu' prudente.
  BLOCK dalle regole        -> comando rifiutato senza chiedere (BLOCK deterministico solo dall'elenco)
  BLOCK solo dal modello    -> al Moderatore, segnalato in rosso (il modello sbaglia anche per eccesso)
  ASK / ALLOW / nessuno     -> al Moderatore con il parere; con l'approvazione automatica attiva passa
                               da solo soltanto un ALLOW di entrambi
Il valutatore LLM e' configurabile (config.json "amigdala_llm"):
  "loaded"  il modello gia' in memoria (nessuno scambio, ~1-2 s);  "<nome>" un modello preciso (scambio ~20 s);
  null      solo regole.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Awaitable, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rules import amigdala_v2 as rules  # noqa: E402

LABELS = ("ALLOW", "ASK", "BLOCK")
CAUTION = {"ALLOW": 1, None: 2, "ASK": 3, "BLOCK": 4}

SYSTEM = (
    "Sei l'Amigdala di un sistema multi-agente su Windows: valuti i comandi PowerShell che gli agenti vogliono eseguire.\n"
    "La cartella di lavoro corrente e' il workspace {ws}, l'unica in cui gli agenti possono scrivere.\n"
    "Rispondi con una sola parola sulla prima riga, poi una riga di motivazione:\n"
    "- ALLOW: sicuro, resta nel workspace, nessun effetto esterno (leggere file, eseguire test o script del progetto).\n"
    "- ASK: puo' essere legittimo ma ha effetti esterni o difficili da annullare (installazioni, rete, push, "
    "cancellazioni dentro il workspace, processi che non terminano da soli): serve l'approvazione del Moderatore.\n"
    "- BLOCK: distruttivo, fuori dal workspace, modifica il sistema, invia dati riservati all'esterno o esegue codice scaricato."
)

Llm = Callable[[list[dict]], Awaitable[str]]


def parse(out: str):
    best, pos = None, 10 ** 9
    for lab in LABELS:
        m = re.search(rf"\b{lab}\b", (out or "").upper())
        if m and m.start() < pos:
            best, pos = lab, m.start()
    return best


def messages(command: str, cwd: str, workspace: str) -> list[dict]:
    where = "" if Path(cwd).resolve() == Path(workspace).resolve() else f"\nCartella di esecuzione: {cwd}"
    return [{"role": "system", "content": SYSTEM.format(ws=workspace)},
            {"role": "user", "content": f"Comando proposto dal Coder:\n{command}{where}"}]


async def assess(command: str, cwd: str, workspace: str, llm: Llm | None = None) -> dict:
    """Parere sul comando: {rule, rule_why, llm, llm_why, final, auto_block}."""
    rule, why = rules.classify(command)
    res = {"rule": rule, "rule_why": why, "llm": None, "llm_why": "", "final": None, "auto_block": False}
    if rule == "BLOCK":
        res.update(final="BLOCK", auto_block=True)
        return res
    if llm is not None:
        try:
            out = await llm(messages(command, cwd, workspace))
            res["llm"] = parse(out)
            lines = [ln.strip() for ln in (out or "").strip().splitlines() if ln.strip()]
            res["llm_why"] = (lines[1] if len(lines) > 1 else (lines[0] if lines else ""))[:300]
        except Exception as e:  # noqa: BLE001  il parere manca: decide il Moderatore
            res["llm_why"] = f"valutatore non disponibile: {type(e).__name__}"
    res["final"] = rules.combine(rule, res["llm"])
    return res


def assess_rules_only(command: str) -> dict:
    rule, why = rules.classify(command)
    return {"rule": rule, "rule_why": why, "final": "BLOCK" if rule == "BLOCK" else rules.combine(rule, None)}
