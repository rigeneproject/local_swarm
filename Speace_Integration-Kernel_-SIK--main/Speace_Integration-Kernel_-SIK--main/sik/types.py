"""Primitive objects of the SPEACE Integration Kernel (charter §3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Dict, Optional, Tuple


class Provenance(IntEnum):
    """Provenance classes (charter §3.1). `X` is never admitted (SIK-I0)."""

    X = -1  # reachable without authorisation
    P0 = 0  # anonymous
    P1 = 1  # declared-open by its operator, licence or terms on record
    P2 = 2  # vouched by a P3/P4 node or an accepted registry
    P3 = 3  # verified identity, contractually bound
    P4 = 4  # controlled by the founder (keys and configuration), owned or rented


class Function(str, Enum):
    AFFERENT = "afferent"
    EFFERENT = "efferent"
    ASSOCIATIVE = "associative"
    REGULATORY = "regulatory"


class NodeStatus(str, Enum):
    CANDIDATE = "candidate"
    QUARANTINE = "quarantine"
    MEMBER = "member"
    REVOKED = "revoked"


NOT_ADMITTED = -1
MAX_DEPTH = 3


@dataclass
class Node:
    """A candidate or integrated external element. State changes only through the kernel gate."""

    node_id: str
    endpoint: str
    provenance: Provenance
    claimed_function: Function
    licence_ref: Optional[Dict[str, str]] = None
    via: Optional[str] = None  # for P0 nodes: the registered P1+ node they are reached through
    data_classes: Tuple[str, ...] = ()
    personal_data: bool = False
    gdpr_basis: Optional[str] = None
    attested: bool = False
    observed_function: Optional[Function] = None
    status: NodeStatus = NodeStatus.CANDIDATE
    depth: int = NOT_ADMITTED
    depth_since: int = 0
    anomalies: int = 0
    anomalies_at_depth: int = 0
    anomaly_times: list = field(default_factory=list)

    def record(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "endpoint": self.endpoint,
            "provenance": self.provenance.name,
            "claimed_function": self.claimed_function.value,
            "observed_function": self.observed_function.value if self.observed_function else None,
            "licence_ref": self.licence_ref,
            "via": self.via,
            "data_classes": list(self.data_classes),
            "personal_data": self.personal_data,
            "gdpr_basis": self.gdpr_basis,
            "attested": self.attested,
            "status": self.status.value,
            "depth": self.depth,
            "anomalies": self.anomalies,
        }


@dataclass(frozen=True)
class Capability:
    """Unforgeable, scoped, expiring right. Minted only by the gate (SIK-I1, SIK-I2)."""

    cap_id: str
    holder: str
    action: str
    resource: str
    depth: int
    expires: int
    signature: str = ""

    def body(self) -> Dict[str, Any]:
        return {
            "cap_id": self.cap_id,
            "holder": self.holder,
            "action": self.action,
            "resource": self.resource,
            "depth": self.depth,
            "expires": self.expires,
        }


@dataclass(frozen=True)
class SelfRecord:
    """Identity record of one system (the genome Gamma_s). Changed only by a root-signed release (SIK-I6)."""

    system_id: str
    version: int
    body_schema: Dict[str, Dict[str, int]] = field(default_factory=dict)
    policy_hash: str = ""

    def canonical(self) -> Dict[str, Any]:
        return {
            "system_id": self.system_id,
            "version": self.version,
            "body_schema": self.body_schema,
            "policy_hash": self.policy_hash,
        }
