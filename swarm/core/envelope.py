"""Busta del messaggio (F0-01).

Lo schema e' in envelope.schema.json; validate() ne applica i vincoli senza dipendenze esterne (jsonschema non e'
installato e non serve: lo schema e' piccolo e chiuso). I test L0 in tests/test_core.py controllano che i due restino
allineati (stessi campi, stessi tipi di messaggio).

Indirizzi: "Area", "Area/swarm" o "Area/swarm/agente"; "Moderatore" e' l'interfaccia umana.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path

SCHEMA = json.loads((Path(__file__).with_name("envelope.schema.json")).read_text(encoding="utf-8"))
TYPES = tuple(SCHEMA["properties"]["type"]["enum"])
FIELDS = set(SCHEMA["properties"])
REQUIRED = set(SCHEMA["required"])
_ID = re.compile(SCHEMA["properties"]["id"]["pattern"])
_ADDR = re.compile(SCHEMA["properties"]["from"]["pattern"])
MAX_CONTENT_CHARS = 200_000


class InvalidEnvelope(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate(env) -> list[str]:
    """Errori di validazione della busta (lista vuota = valida)."""
    if not isinstance(env, dict):
        return ["la busta deve essere un oggetto"]
    err = []
    for k in sorted(REQUIRED - env.keys()):
        err.append(f"manca il campo obbligatorio '{k}'")
    for k in sorted(env.keys() - FIELDS):
        err.append(f"campo non previsto '{k}'")
    for k in ("id", "trace_id"):
        if k in env and not (isinstance(env[k], str) and _ID.match(env[k])):
            err.append(f"'{k}' deve essere un id di 12 caratteri esadecimali")
    if env.get("parent_id") is not None and not (isinstance(env["parent_id"], str) and _ID.match(env["parent_id"])):
        err.append("'parent_id' deve essere un id o null")
    if "ts" in env and not (_num(env["ts"]) and env["ts"] >= 0):
        err.append("'ts' deve essere un numero di secondi")
    for k in ("from", "to"):
        if k in env and not (isinstance(env[k], str) and _ADDR.match(env[k])):
            err.append(f"'{k}' deve essere un indirizzo Area[/swarm[/agente]]")
    if "type" in env and env["type"] not in TYPES:
        err.append(f"'type' deve essere uno di {', '.join(TYPES)}")
    if "priority" in env and not (isinstance(env["priority"], int) and not isinstance(env["priority"], bool)
                                  and 0 <= env["priority"] <= 3):
        err.append("'priority' deve essere un intero 0-3")
    for k in ("salience", "confidence"):
        if k in env and not (_num(env[k]) and 0 <= env[k] <= 1):
            err.append(f"'{k}' deve essere un numero 0-1")
    if "budget" in env:
        b = env["budget"]
        if not isinstance(b, dict) or b.keys() - {"tokens", "seconds"}:
            err.append("'budget' ammette solo tokens e seconds")
        else:
            if "tokens" in b and not (isinstance(b["tokens"], int) and not isinstance(b["tokens"], bool) and b["tokens"] >= 1):
                err.append("'budget.tokens' deve essere un intero positivo")
            if "seconds" in b and not (_num(b["seconds"]) and b["seconds"] > 0):
                err.append("'budget.seconds' deve essere positivo")
    if "content" in env:
        c = env["content"]
        if not isinstance(c, (str, dict)):
            err.append("'content' deve essere testo o oggetto JSON")
        elif len(c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)) > MAX_CONTENT_CHARS:
            err.append(f"'content' oltre {MAX_CONTENT_CHARS} caratteri")
    if "artifacts" in env:
        a = env["artifacts"]
        if not (isinstance(a, list) and len(a) <= 200 and all(isinstance(x, str) for x in a)):
            err.append("'artifacts' deve essere un elenco di stringhe (max 200)")
    return err


def make(frm: str, to: str, type_: str, content, *, trace_id: str | None = None, parent_id: str | None = None,
         **extra) -> dict:
    """Crea e valida una busta. Solleva InvalidEnvelope se non e' valida."""
    env = {"id": new_id(), "trace_id": trace_id or new_id(), "parent_id": parent_id, "ts": time.time(),
           "from": frm, "to": to, "type": type_, "content": content, **extra}
    errors = validate(env)
    if errors:
        raise InvalidEnvelope(errors)
    return env


def reply(parent: dict, frm: str, to: str, type_: str, content, **extra) -> dict:
    """Busta di risposta: stesso trace_id, parent_id = id del messaggio a cui risponde."""
    return make(frm, to, type_, content, trace_id=parent["trace_id"], parent_id=parent["id"], **extra)


def area_of(addr: str) -> str:
    return addr.split("/", 1)[0]
