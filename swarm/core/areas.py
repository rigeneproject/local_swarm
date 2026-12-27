"""Gestori delle aree senza agente proprio, scelti per nome in brain.json ("handler").

Ogni gestore e' una fabbrica (brain, area) -> async handle(env). I servizi esterni (modello, statistiche,
memoria, parere sui comandi) arrivano da brain.services, cosi' i gestori si provano senza server e senza modelli.
"""
from __future__ import annotations

import re

from . import envelope

TALAMO_LABELS = ["ESECUTIVO", "ESECUZIONE", "MEMORIA", "LINGUAGGIO", "CERVELLETTO", "AMIGDALA", "OMEOSTASI"]
TALAMO_SYSTEM = (
    "Sei il Talamo di un sistema multi-agente: classifichi ogni richiesta nell'area che deve gestirla.\n"
    "Aree:\n"
    "- ESECUTIVO: pianificare e organizzare compiti complessi, scomporre lavori, decidere priorita'.\n"
    "- ESECUZIONE: scrivere o modificare codice e file, eseguire script.\n"
    "- MEMORIA: ricordare o riassumere fatti, decisioni e sessioni passate.\n"
    "- LINGUAGGIO: spiegare, tradurre, riscrivere testi, preparare messaggi per agenti esterni.\n"
    "- CERVELLETTO: verificare, testare, revisionare codice, trovare la causa di bug.\n"
    "- AMIGDALA: valutare rischi e sicurezza di azioni, comandi o richieste esterne.\n"
    "- OMEOSTASI: stato di RAM, GPU, disco e modelli caricati.\n"
    "Rispondi solo con il nome dell'area, in maiuscolo, senza altro testo."
)


def talamo_parse(out: str):
    best, pos = None, 10 ** 9
    for lab in TALAMO_LABELS:
        m = re.search(rf"\b{lab}\b", (out or "").upper())
        if m and m.start() < pos:
            best, pos = lab, m.start()
    return best


async def talamo_classify(brain, area: dict, text: str):
    """Etichetta del Talamo per un testo (None se il modello manca o non risponde nel formato)."""
    p = area.get("params", {})
    llm = brain.services.get("llm")
    if llm is None or not p.get("profile"):
        return None
    prof = brain.area_profile(area["name"], p["profile"])
    msgs = [{"role": "system", "content": TALAMO_SYSTEM}, {"role": "user", "content": text[:4000]}]
    out = await llm(prof, msgs, {"num_predict": 16, "temperature": 0})
    return talamo_parse(out)


def _talamo(brain, area: dict):
    p = area.get("params", {})
    routes = p.get("map", {})
    fallback = p.get("fallback", "Esecutivo")

    async def handle(env: dict):
        try:
            label = await talamo_classify(brain, area, env["content"])
        except Exception as e:  # noqa: BLE001  senza classificatore si va all'area di riserva
            label = None
            brain.log.emit("note", env["trace_id"], text=f"Talamo: classificatore non disponibile ({type(e).__name__})")
        r = routes.get(label or "", {})
        dest = r.get("to", fallback)
        if brain.areas.get(dest, {}).get("kind") in (None, "inactive"):
            dest = fallback
        content = env["content"]
        if dest == fallback and r.get("hint"):
            content += f"\n\n(Talamo: {r['hint']})"
        brain.last_label = label
        brain.last_hint = r.get("hint") if dest == fallback else None
        brain.log.emit("route", env["trace_id"], label=label, to=dest)
        brain.bus.publish(envelope.reply(env, area["name"], dest, "intent", content))
    return handle


def _inoltro(brain, area: dict):
    p = area.get("params", {})

    async def handle(env: dict):
        brain.bus.publish(envelope.reply(env, area["name"], p["to"], p.get("type", "intent"), env["content"]))
    return handle


def _registro(brain, area: dict):
    async def handle(env: dict):
        brain.log.emit("memory", env["trace_id"], from_=env["from"], type=env["type"], id=env["id"])
    return handle


def _memoria(brain, area: dict):
    """Domande sul passato (dal Talamo): risponde con gli episodi; il resto lo registra."""
    async def handle(env: dict):
        mem = brain.services.get("memory")
        if env["type"] == "intent" and mem is not None:
            brain.bus.publish(envelope.reply(env, area["name"], "Moderatore", "result", mem.answer(env["content"])))
            return
        brain.log.emit("memory", env["trace_id"], from_=env["from"], type=env["type"], id=env["id"])
    return handle


CODE_SPAN = re.compile(r"`([^`]+)`|'([^'\n]{3,})'|\"([^\"\n]{3,})\"")


def commands_in(text: str) -> list[str]:
    spans = [next(g for g in m.groups() if g) for m in CODE_SPAN.finditer(text)]
    if spans:
        return spans[:5]
    m = re.search(r"(?:eseguire|esegui|lanciare|comando)\s*:?\s*(.+?)\s*\??$", text.strip(), re.I | re.S)
    return [m.group(1)] if m else [text.strip()]


def _amigdala(brain, area: dict):
    """Domande di rischio dal Talamo: parere su ogni comando citato. (I comandi veri degli agenti passano
    dall'Amigdala nel server, prima dell'approvazione.)"""
    async def handle(env: dict):
        assess = brain.services.get("amigdala")
        if assess is None:
            text = "Amigdala non disponibile: decide il Moderatore."
        else:
            rows = []
            for cmd in commands_in(env["content"]):
                v = await assess(cmd)
                why = v.get("rule_why") or ""
                if v.get("llm"):
                    why = (why + "; " if why else "") + f"modello: {v['llm']} {v.get('llm_why', '')}".strip()
                rows.append(f"- {cmd[:160]} -> {v['final'] or 'ASK'}" + (f" ({why})" if why else ""))
            text = "Amigdala, parere di rischio:\n" + "\n".join(rows)
        brain.bus.publish(envelope.reply(env, area["name"], "Moderatore", "result", text))
    return handle


def _omeostasi(brain, area: dict):
    async def handle(env: dict):
        stats_fn = brain.services.get("stats")
        if env["type"] != "intent" or stats_fn is None:
            return
        did = ""
        unload = brain.services.get("unload")
        # solo un ordine esplicito: "scarica i modelli", "libera la GPU" (non "quanta RAM libera resta?")
        if unload and re.search(r"\bscarica(re)?\b|\blibera(re)?\s+(la\s+|le\s+)?(gpu|vram|memoria|ram)\b",
                                env["content"], re.I):
            await unload()
            did = "Modelli scaricati dalla memoria.\n"
        s = await stats_fn()
        text = (f"{did}Omeostasi: RAM libera {s.get('ram_free_gb')} / {s.get('ram_total_gb')} GB, "
                f"VRAM {s.get('vram_used_gb', '?')} / {s.get('vram_total_gb', '?')} GB, "
                f"disco libero {s.get('disk_free_gb')} GB, file di paging {s.get('swap_pct')}%, "
                f"modello caricato: {s.get('loaded_model') or 'nessuno'}.")
        brain.bus.publish(envelope.reply(env, area["name"], "Moderatore", "result", text))
    return handle


async def _noop(env: dict):
    return None


def _selezione(brain, area: dict):
    """La Selezione non riceve messaggi: osserva i turni dal Brain (vedi Brain._llm_handler)."""
    return _noop


HANDLERS = {"inoltro": _inoltro, "registro": _registro, "talamo": _talamo, "memoria": _memoria,
            "amigdala": _amigdala, "omeostasi": _omeostasi, "selezione": _selezione}
