"""Trust policy and the function x depth matrix (charter §3.1, §5).

The kernel holds no trust policy of its own: it reads this module and pins its hash in the
`Self` record. Numbers here are refinable policy; the shape (thresholds monotone in depth,
`update_belief` only at associative depth 3 with P4 provenance) is checked by tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

from .canonical import sha256_canonical

from .types import Function, Node, Provenance

DAY = 86_400


@dataclass(frozen=True)
class Cell:
    theta: float
    min_provenance: Provenance
    actions: Tuple[str, ...]


DEFAULT_MATRIX: Dict[Tuple[Function, int], Cell] = {
    (Function.AFFERENT, 0): Cell(0.10, Provenance.P0, ("read_world", "write_quarantine")),
    (Function.AFFERENT, 1): Cell(0.30, Provenance.P1, ("write_perception_buffer",)),
    (Function.EFFERENT, 0): Cell(0.10, Provenance.P0, ("observe_status",)),
    (Function.EFFERENT, 1): Cell(0.60, Provenance.P3, ("actuate_scoped",)),
    (Function.EFFERENT, 2): Cell(0.85, Provenance.P3, ("actuate_irreversible",)),
    (Function.ASSOCIATIVE, 0): Cell(0.10, Provenance.P0, ("read_output_quarantine",)),
    (Function.ASSOCIATIVE, 1): Cell(0.30, Provenance.P1, ("tool_call",)),
    (Function.ASSOCIATIVE, 2): Cell(0.70, Provenance.P3, ("propose_to_cognition",)),
    (Function.ASSOCIATIVE, 3): Cell(0.90, Provenance.P4, ("update_belief",)),
    (Function.REGULATORY, 0): Cell(0.10, Provenance.P0, ("read_ledger_state",)),
    (Function.REGULATORY, 1): Cell(0.60, Provenance.P2, ("attest",)),
    (Function.REGULATORY, 2): Cell(0.80, Provenance.P3, ("vouch",)),
}

DEFAULT_BASE_TRUST: Dict[Provenance, float] = {
    Provenance.P0: 0.10,
    Provenance.P1: 0.30,
    Provenance.P2: 0.50,
    Provenance.P3: 0.70,
    Provenance.P4: 0.90,
}

DEFAULT_DWELL: Dict[int, int] = {0: 0, 1: 1 * DAY, 2: 7 * DAY, 3: 30 * DAY}

# Resource each action is scoped to. `{node}` is replaced by the holder's node id.
RESOURCES: Dict[str, str] = {
    "read_world": "world",
    "write_quarantine": "quarantine:{node}",
    "observe_status": "quarantine:{node}",
    "read_output_quarantine": "quarantine:{node}",
    "read_ledger_state": "ledger",
    "write_perception_buffer": "perception_buffer",
    "actuate_scoped": "actuator:{node}",
    "actuate_irreversible": "actuator:{node}",
    "tool_call": "node:{node}",
    "propose_to_cognition": "cognition:proposals",
    "update_belief": "belief:*",
    "attest": "attestations",
    "vouch": "vouches",
}


@dataclass
class TrustPolicy:
    base_trust: Dict[Provenance, float] = field(default_factory=lambda: dict(DEFAULT_BASE_TRUST))
    matrix: Dict[Tuple[Function, int], Cell] = field(default_factory=lambda: dict(DEFAULT_MATRIX))
    dwell: Dict[int, int] = field(default_factory=lambda: dict(DEFAULT_DWELL))
    unattested_factor: float = 0.85
    anomaly_decay: float = 0.5
    capability_ttl: int = 7 * DAY
    # Seconds an anomaly keeps counting against trust. None = forever (v0.1 behaviour, kept as the
    # default so the policy hash preregistered for EXP-N1 does not change). Profiles from v0.2 set it.
    anomaly_window: Optional[int] = None

    def trust(self, node: Node, now: Optional[int] = None) -> float:
        """tau(n) = base(provenance) x attestation factor x penalty^(anomalies in window) (decision D5).

        P0 nodes have no identity to attest, so their base value already prices that in and the
        attestation factor does not apply to them. `anomaly_decay` is the per-anomaly penalty factor;
        with `anomaly_window` set, an anomaly stops counting `anomaly_window` seconds after it happened.
        """
        if node.provenance == Provenance.X:
            return 0.0
        t = self.base_trust[node.provenance]
        if not node.attested and node.provenance != Provenance.P0:
            t *= self.unattested_factor
        return t * (self.anomaly_decay ** self.counted_anomalies(node, now))

    def counted_anomalies(self, node: Node, now: Optional[int]) -> int:
        if self.anomaly_window is None or now is None:
            return node.anomalies
        return sum(1 for ts in node.anomaly_times if ts > now - self.anomaly_window)

    def effective_min_provenance(self, function: Function, depth: int) -> Optional[Provenance]:
        """Lowest provenance that can actually reach the cell: at least the cell's floor, and with
        best-case trust (attested, no anomalies) at or above theta. None means the cell is unreachable."""
        cell = self.cell(function, depth)
        if cell is None:
            return None
        for p in sorted(self.base_trust):
            if p >= cell.min_provenance and self.base_trust[p] >= cell.theta:
                return p
        return None

    def cell(self, function: Function, depth: int) -> Optional[Cell]:
        return self.matrix.get((function, depth))

    def policy_hash(self) -> str:
        return sha256_canonical({
            "base_trust": {p.name: v for p, v in sorted(self.base_trust.items())},
            "matrix": {
                f"{f.value}:{d}": [c.theta, c.min_provenance.name, list(c.actions)]
                for (f, d), c in sorted(self.matrix.items(), key=lambda kv: (kv[0][0].value, kv[0][1]))
            },
            "dwell": {str(k): v for k, v in sorted(self.dwell.items())},
            "unattested_factor": self.unattested_factor,
            "anomaly_decay": self.anomaly_decay,
            "capability_ttl": self.capability_ttl,
            **({"anomaly_window": self.anomaly_window} if self.anomaly_window is not None else {}),
        })
