"""Connettoma (F0-02): le connessioni ammesse tra aree, caricate da configurazione.

Formato in brain.json:
  "connectome": [{"from": ["Talamo"], "to": ["Esecutivo", "Memoria"], "kind": "eccitatoria", "types": [...]}, ...]
"*" vale per tutte le aree dichiarate (Moderatore escluso: e' l'interfaccia umana, non un'area).
"types" e' facoltativo: se presente, la connessione porta solo quei tipi di messaggio.
Un messaggio verso la propria area (da un agente a un altro della stessa area) e' sempre ammesso.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import envelope

KINDS = ("eccitatoria", "inibitoria", "modulatoria", "interfaccia")
MODERATORE = "Moderatore"


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    kind: str
    types: frozenset | None


class ConnectomeError(ValueError):
    pass


class Connectome:
    def __init__(self, areas: list[str], spec: list[dict]):
        self.areas = list(areas)
        known = set(self.areas) | {MODERATORE}
        self.edges: dict[tuple[str, str], list[Edge]] = {}
        for i, e in enumerate(spec):
            kind = e.get("kind", "eccitatoria")
            if kind not in KINDS:
                raise ConnectomeError(f"connessione {i}: tipo '{kind}' non tra {KINDS}")
            types = e.get("types")
            if types is not None:
                bad = set(types) - set(envelope.TYPES)
                if bad:
                    raise ConnectomeError(f"connessione {i}: tipi di messaggio sconosciuti {sorted(bad)}")
                types = frozenset(types)
            for side in ("from", "to"):
                if not e.get(side):
                    raise ConnectomeError(f"connessione {i}: manca '{side}'")
            srcs = self._expand(e["from"])
            dsts = self._expand(e["to"])
            for name in srcs + dsts:
                if name not in known:
                    raise ConnectomeError(f"connessione {i}: area '{name}' non dichiarata")
            for s in srcs:
                for d in dsts:
                    if s != d:
                        self.edges.setdefault((s, d), []).append(Edge(s, d, kind, types))

    def _expand(self, names) -> list[str]:
        names = [names] if isinstance(names, str) else list(names)
        out = []
        for n in names:
            out.extend(self.areas if n == "*" else [n])
        return out

    def check(self, env: dict) -> tuple[bool, str]:
        """(ammesso, motivo) per una busta gia' valida."""
        s, d = envelope.area_of(env["from"]), envelope.area_of(env["to"])
        if s == d:
            return True, "stessa area"
        edges = self.edges.get((s, d))
        if not edges:
            return False, f"nessuna connessione {s} -> {d}"
        for e in edges:
            if e.types is None or env["type"] in e.types:
                return True, e.kind
        return False, f"la connessione {s} -> {d} non porta messaggi di tipo {env['type']}"

    def neighbors(self, area: str) -> list[str]:
        return sorted({d for (s, d) in self.edges if s == area})
