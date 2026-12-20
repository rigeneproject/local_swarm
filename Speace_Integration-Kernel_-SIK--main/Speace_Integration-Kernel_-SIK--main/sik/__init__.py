"""SPEACE Integration Kernel (SIK): reference implementation of the charter in `docs/charter.md` (v0.2)."""

from .agent import AGENT_RULES, AgentHandle
from . import regulatory_register
from .alignment import (
    AlignmentAssessment,
    AlignmentDomain,
    AlignmentMode,
    AlignmentRequest,
    AlignmentStatus,
    ChangeClass,
    assess_alignment,
)
from .belief import BeliefChannel, BeliefStore, kl_divergence
from .crypto import sign, verify
from .discovery import STARTING_CATALOGS, CatalogSpec, DiscoveryBot
from .ecosystem_map import build_map, to_mermaid
from .kernel import Kernel, SIKError
from .ledger import Ledger
from .policy import DEFAULT_MATRIX, RESOURCES, Cell, TrustPolicy
from .profile import Q_SPEACE_CELL_V0_1, SPEACE_CELL_V0_1, SPEACE_CELL_V0_2, SPEACE_CELL_V0_3, SPEACE_CELL_V0_4, KernelProfile, ProfileError
from .registry import NodeRegistry, RegistryError
from .types import Capability, Function, Node, NodeStatus, Provenance, SelfRecord

__all__ = [
    "AGENT_RULES", "AgentHandle", "AlignmentAssessment", "AlignmentDomain", "AlignmentMode",
    "AlignmentRequest", "AlignmentStatus", "CatalogSpec", "ChangeClass", "DiscoveryBot",
    "KernelProfile", "ProfileError", "assess_alignment", "regulatory_register",
    "Q_SPEACE_CELL_V0_1", "SPEACE_CELL_V0_1", "SPEACE_CELL_V0_2", "SPEACE_CELL_V0_3", "SPEACE_CELL_V0_4", "STARTING_CATALOGS", "build_map", "to_mermaid",
    "BeliefChannel", "BeliefStore", "Capability", "Cell", "DEFAULT_MATRIX", "Function", "Kernel",
    "Ledger", "Node", "NodeRegistry", "NodeStatus", "Provenance", "RESOURCES", "RegistryError",
    "SIKError", "SelfRecord", "TrustPolicy", "kl_divergence", "sign", "verify",
]
