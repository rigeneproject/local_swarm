"""Bus publish/subscribe in-process (F0-02).

publish() valida la busta, applica il connettoma e accoda il messaggio; i messaggi non validi o lungo connessioni
non previste vengono scartati e registrati (RF-02). La consegna avviene in ordine, un messaggio alla volta, con
dispatch() o run_until_idle(): cosi' le aree che usano un modello lavorano una per volta (un modello in memoria).

Iscrizioni: un indirizzo esatto ("Esecuzione/coder/Coder") o un'area intera ("Esecuzione"). Un messaggio a
"Area/swarm/agente" arriva agli iscritti di quell'indirizzo e a quelli dell'area.
"""
from __future__ import annotations

import asyncio
import time
from collections import deque
from typing import Awaitable, Callable

from . import envelope
from .connectome import Connectome
from .events import EventLog

Handler = Callable[[dict], Awaitable[None]]


class Bus:
    def __init__(self, connectome: Connectome, log: EventLog):
        self.connectome = connectome
        self.log = log
        self.subs: dict[str, list[Handler]] = {}
        self.queue: deque[dict] = deque()
        self.queued_at: dict[str, float] = {}
        # scelta del prossimo messaggio (scheduler dell'Omeostasi); None = in ordine di arrivo
        self.picker: Callable[[list[dict]], int] | None = None
        # FH-01: secondo controllo dopo il connettoma, dai contratti dei nodi; None = solo connettoma.
        # Chi lo fornisce registra da se' la violazione; qui la busta viene solo scartata.
        self.guard: Callable[[dict], tuple[bool, str]] | None = None
        self.stats = {"sent": 0, "delivered": 0, "dropped": 0, "invalid": 0, "undelivered": 0}

    def subscribe(self, address: str, handler: Handler):
        self.subs.setdefault(address, []).append(handler)

    def publish(self, env: dict) -> bool:
        errors = envelope.validate(env)
        tid = env.get("trace_id") if isinstance(env, dict) else None
        if errors:
            self.stats["invalid"] += 1
            self.log.emit("invalid", tid, errors=errors, env=env if isinstance(env, dict) else str(env)[:500])
            return False
        ok, why = self.connectome.check(env)
        if not ok:
            self.stats["dropped"] += 1
            self.log.emit("dropped", tid, reason=why, env=_brief(env))
            self.log.add_metric(env["from"].split("/")[-1], dropped=1)
            return False
        if self.guard is not None:
            allowed, reason = self.guard(env)
            if not allowed:
                self.stats["dropped"] += 1
                self.log.emit("dropped", tid, reason=reason, env=_brief(env))
                self.log.add_metric(env["from"].split("/")[-1], dropped=1)
                return False
        self.stats["sent"] += 1
        self.log.emit("sent", tid, edge=why, env=_brief(env))
        self.queue.append(env)
        self.queued_at[env["id"]] = time.time()
        return True

    def _targets(self, to: str) -> list[Handler]:
        hs = list(self.subs.get(to, []))
        area = envelope.area_of(to)
        if area != to:
            hs += self.subs.get(area, [])
        return hs

    async def dispatch(self) -> bool:
        """Consegna il prossimo messaggio. False se la coda e' vuota."""
        if not self.queue:
            return False
        i = self.picker(list(self.queue)) if self.picker and len(self.queue) > 1 else 0
        env = self.queue[i]
        del self.queue[i]
        self.queued_at.pop(env["id"], None)
        hs = self._targets(env["to"])
        if not hs:
            self.stats["undelivered"] += 1
            self.log.emit("undelivered", env["trace_id"], env=_brief(env))
            return True
        for h in hs:
            self.stats["delivered"] += 1
            await h(env)
        return True

    async def run_until_idle(self, max_messages: int = 10_000):
        n = 0
        while await self.dispatch():
            n += 1
            if n >= max_messages:
                raise RuntimeError("troppi messaggi: possibile ciclo")
            await asyncio.sleep(0)


def _brief(env: dict) -> dict:
    """Busta per il registro: il contenuto lungo viene accorciato (il testo completo e' nella trascrizione)."""
    out = dict(env)
    c = out.get("content")
    if isinstance(c, str) and len(c) > 2000:
        out["content"] = c[:1500] + f"...[+{len(c) - 1500} caratteri]"
    return out
