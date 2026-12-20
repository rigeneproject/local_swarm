"""Offline validators for the proposed SPEACE Macro organism architecture.

Status: **proposed design probe**. This package is outside ``sik/``, imports no
gate, policy, profile or network code, and grants no authority. It only checks
that descriptive records are complete, bounded and internally consistent.

The biological labels are mappings, not new sources of authority:

- genome manifest: hashes/versions binding charter, ``Self``, policy, root
  profile and regulatory register;
- epigenome: local restrictions and budgets that may only tighten a manifest;
- objective library: SDG/digital-agenda orientation with baseline, uncertainty
  and trade-offs, never an aggregate impact score;
- swarm envelope: typed ``ANNOUNCE``/``REQUEST``/``PROVIDE`` metadata. A valid
  envelope is not admission, trust, consent or a command.

Signature references are recorded for a future verifier; this module does not
claim to verify signatures or legal applicability.
"""

from __future__ import annotations

import datetime
import math
import re
from types import MappingProxyType
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Dict, FrozenSet, Mapping, Optional, Tuple

from sik.canonical import sha256_canonical

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_HASH = re.compile(r"^[0-9a-f]{64}$")
_MAX_TEXT = 512
_MAX_ITEMS = 64

# An epigenome may name restrictions/budgets, never privileges to widen.
ALLOWED_RESTRICTIONS: FrozenSet[str] = frozenset({
    "catalogue_only",
    "no_direct_device_contact",
    "no_personal_data",
    "proposal_only",
    "read_only",
    "treaty_required",
})
ALLOWED_BUDGETS: FrozenSet[str] = frozenset({
    "max_messages_per_day",
    "max_proposals_per_day",
    "max_requests_per_day",
    "max_runtime_seconds_per_day",
})


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    issues: Tuple[str, ...] = ()
    authorises_execution: bool = False


def _result(issues) -> ValidationResult:
    issues = tuple(issues)
    return ValidationResult(ok=not issues, issues=issues, authorises_execution=False)


def _check_id(issues, name: str, value: str) -> None:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        issues.append(f"{name} must be a bounded identifier")


def _check_text(issues, name: str, value: str, *, required: bool = True) -> None:
    if not isinstance(value, str) or len(value) > _MAX_TEXT or (required and not value.strip()):
        issues.append(f"{name} must be {'non-empty ' if required else ''}text up to {_MAX_TEXT} chars")


def _check_hash(issues, name: str, value: str) -> None:
    if not isinstance(value, str) or not _HASH.fullmatch(value):
        issues.append(f"{name} must be a lowercase SHA-256 hex digest")


def _check_window(issues, issued_at: int, expires_at: int, now: Optional[int]) -> None:
    if not isinstance(issued_at, int) or isinstance(issued_at, bool) or not isinstance(expires_at, int) or isinstance(expires_at, bool) or expires_at <= issued_at:
        issues.append("expires_at must be after issued_at")
    elif now is not None and not (issued_at <= now < expires_at):
        issues.append("record is not valid at now")


def _check_date(issues, name: str, value: str) -> None:
    _check_text(issues, name, value)
    if isinstance(value, str):
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            issues.append(f"{name} must be an ISO date")


def _check_items(issues, name: str, values: Tuple[str, ...], *, required: bool = True) -> None:
    if not isinstance(values, tuple) or len(values) > _MAX_ITEMS or (required and not values):
        issues.append(f"{name} must be a tuple of at most {_MAX_ITEMS} items")
        return
    for value in values:
        _check_text(issues, name, value)


@dataclass(frozen=True)
class GenomeManifest:
    manifest_id: str
    version: str
    charter_sha256: str
    self_sha256: str
    policy_sha256: str
    root_profile: str
    regulatory_register_version: str
    objective_library_version: str
    issued_at: int
    expires_at: int
    signer_id: str
    signature_ref: str

    def digest(self) -> str:
        return sha256_canonical(asdict(self))


def validate_genome_manifest(manifest: GenomeManifest, *, now: Optional[int] = None) -> ValidationResult:
    issues = []
    _check_id(issues, "manifest_id", manifest.manifest_id)
    _check_id(issues, "version", manifest.version)
    _check_hash(issues, "charter_sha256", manifest.charter_sha256)
    _check_hash(issues, "self_sha256", manifest.self_sha256)
    _check_hash(issues, "policy_sha256", manifest.policy_sha256)
    _check_id(issues, "root_profile", manifest.root_profile)
    _check_id(issues, "regulatory_register_version", manifest.regulatory_register_version)
    _check_id(issues, "objective_library_version", manifest.objective_library_version)
    _check_window(issues, manifest.issued_at, manifest.expires_at, now)
    _check_id(issues, "signer_id", manifest.signer_id)
    _check_text(issues, "signature_ref", manifest.signature_ref)
    return _result(issues)


@dataclass(frozen=True)
class Epigenome:
    epigenome_id: str
    manifest_digest: str
    jurisdiction: str
    domain: str
    restrictions: Tuple[str, ...]
    budgets: Mapping[str, int] = field(default_factory=dict)
    issued_at: int = 0
    expires_at: int = 1
    approver_id: str = ""
    signature_ref: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.budgets, Mapping):
            object.__setattr__(self, "budgets", MappingProxyType(dict(self.budgets)))


def validate_epigenome(epigenome: Epigenome, manifest: GenomeManifest,
                       *, now: Optional[int] = None) -> ValidationResult:
    issues = list(validate_genome_manifest(manifest, now=now).issues)
    _check_id(issues, "epigenome_id", epigenome.epigenome_id)
    _check_hash(issues, "manifest_digest", epigenome.manifest_digest)
    if epigenome.manifest_digest != manifest.digest():
        issues.append("manifest_digest does not bind this genome manifest")
    _check_id(issues, "jurisdiction", epigenome.jurisdiction)
    _check_id(issues, "domain", epigenome.domain)
    _check_items(issues, "restrictions", epigenome.restrictions)
    if isinstance(epigenome.restrictions, tuple) and all(isinstance(r, str) for r in epigenome.restrictions):
        unknown = set(epigenome.restrictions) - ALLOWED_RESTRICTIONS
        if unknown:
            issues.append(f"unknown or widening restrictions: {sorted(unknown)}")
        if len(set(epigenome.restrictions)) != len(epigenome.restrictions):
            issues.append("restrictions must be unique")
    if not isinstance(epigenome.budgets, Mapping) or len(epigenome.budgets) > len(ALLOWED_BUDGETS):
        issues.append("budgets must be a bounded mapping")
    else:
        unknown_budgets = set(epigenome.budgets) - ALLOWED_BUDGETS
        if unknown_budgets:
            issues.append(f"unknown budgets: {sorted(unknown_budgets)}")
        for name, value in epigenome.budgets.items():
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                issues.append(f"budget {name} must be a non-negative integer")
    _check_window(issues, epigenome.issued_at, epigenome.expires_at, now)
    if isinstance(epigenome.issued_at, int) and not isinstance(epigenome.issued_at, bool) and isinstance(manifest.issued_at, int) and epigenome.issued_at < manifest.issued_at:
        issues.append("epigenome must not predate its genome manifest")
    if isinstance(epigenome.expires_at, int) and isinstance(manifest.expires_at, int) and epigenome.expires_at > manifest.expires_at:
        issues.append("epigenome must not outlive its genome manifest")
    _check_id(issues, "approver_id", epigenome.approver_id)
    _check_text(issues, "signature_ref", epigenome.signature_ref)
    return _result(issues)


@dataclass(frozen=True)
class Objective:
    objective_id: str
    source: str
    source_version: str
    sdg: Optional[int]
    target: str
    problem: str
    affected_parties: Tuple[str, ...]
    lawful_basis: str
    baseline_value: float
    baseline_unit: str
    indicator: str
    uncertainty: str
    trade_offs: Tuple[str, ...]
    accountable_person: str
    review_date: str
    evidence_refs: Tuple[str, ...]


def validate_objective(objective: Objective) -> ValidationResult:
    issues = []
    _check_id(issues, "objective_id", objective.objective_id)
    _check_text(issues, "source", objective.source)
    _check_id(issues, "source_version", objective.source_version)
    if objective.sdg is not None and (type(objective.sdg) is not int or objective.sdg not in range(1, 18)):
        issues.append("sdg must be between 1 and 17 or None")
    elif objective.sdg is not None and isinstance(objective.target, str) and not objective.target.startswith(f"{objective.sdg}."):
        issues.append("target must belong to the declared sdg")
    for name in ("target", "problem", "lawful_basis", "baseline_unit", "indicator",
                 "uncertainty", "accountable_person"):
        _check_text(issues, name, getattr(objective, name))
    _check_date(issues, "review_date", objective.review_date)
    if not isinstance(objective.baseline_value, (int, float)) or isinstance(objective.baseline_value, bool) or not math.isfinite(objective.baseline_value):
        issues.append("baseline_value must be numeric")
    _check_items(issues, "affected_parties", objective.affected_parties)
    _check_items(issues, "trade_offs", objective.trade_offs)
    _check_items(issues, "evidence_refs", objective.evidence_refs)
    return _result(issues)


class ImpactDirection(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    MIXED = "mixed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ImpactAssessment:
    objective_id: str
    dimensions: Mapping[str, ImpactDirection]
    evidence_refs: Tuple[str, ...]
    uncertainty: str

    def __post_init__(self) -> None:
        if isinstance(self.dimensions, Mapping):
            object.__setattr__(self, "dimensions", MappingProxyType(dict(self.dimensions)))


def validate_impact(impact: ImpactAssessment) -> ValidationResult:
    """Validate per-dimension impact. There is deliberately no aggregate score."""
    issues = []
    _check_id(issues, "objective_id", impact.objective_id)
    if not isinstance(impact.dimensions, Mapping) or not impact.dimensions or len(impact.dimensions) > _MAX_ITEMS:
        issues.append("dimensions must be a non-empty bounded mapping")
    else:
        for name, direction in impact.dimensions.items():
            _check_id(issues, "dimension", name)
            if not isinstance(direction, ImpactDirection):
                issues.append(f"dimension {name} must use ImpactDirection")
    _check_items(issues, "evidence_refs", impact.evidence_refs)
    _check_text(issues, "uncertainty", impact.uncertainty)
    return _result(issues)


class SwarmMessageKind(str, Enum):
    ANNOUNCE = "ANNOUNCE"
    REQUEST = "REQUEST"
    PROVIDE = "PROVIDE"


@dataclass(frozen=True)
class SwarmEnvelope:
    message_id: str
    kind: SwarmMessageKind
    sender_id: str
    recipient_id: str
    treaty_id: str
    scope: Tuple[str, ...]
    payload_sha256: str
    nonce: str
    issued_at: int
    expires_at: int
    signature_ref: str


def validate_swarm_envelope(envelope: SwarmEnvelope, *, now: Optional[int] = None) -> ValidationResult:
    issues = []
    _check_id(issues, "message_id", envelope.message_id)
    if not isinstance(envelope.kind, SwarmMessageKind):
        issues.append("kind must be ANNOUNCE, REQUEST or PROVIDE")
    _check_id(issues, "sender_id", envelope.sender_id)
    _check_id(issues, "recipient_id", envelope.recipient_id)
    if envelope.sender_id == envelope.recipient_id:
        issues.append("sender and recipient must differ")
    _check_id(issues, "treaty_id", envelope.treaty_id)
    _check_items(issues, "scope", envelope.scope)
    if isinstance(envelope.scope, tuple):
        for item in envelope.scope:
            _check_id(issues, "scope item", item)
        if all(isinstance(item, str) for item in envelope.scope) and len(set(envelope.scope)) != len(envelope.scope):
            issues.append("scope items must be unique")
    _check_hash(issues, "payload_sha256", envelope.payload_sha256)
    _check_id(issues, "nonce", envelope.nonce)
    _check_window(issues, envelope.issued_at, envelope.expires_at, now)
    _check_text(issues, "signature_ref", envelope.signature_ref)
    return _result(issues)


class ReplayGuard:
    """In-memory replay check for offline fixtures; not a network service."""

    def __init__(self) -> None:
        self._seen = set()

    def check_and_record(self, envelope: SwarmEnvelope, *, now: Optional[int] = None) -> ValidationResult:
        if now is None:
            return _result(("replay check requires now",))
        result = validate_swarm_envelope(envelope, now=now)
        if not result.ok:
            return result
        key = (envelope.sender_id, envelope.message_id, envelope.nonce)
        nonce_key = (envelope.sender_id, envelope.nonce)
        if key in self._seen or nonce_key in self._seen:
            return _result(("replayed swarm envelope",))
        self._seen.add(key)
        self._seen.add(nonce_key)
        return result


@dataclass(frozen=True)
class IntegrationTask:
    task_id: str
    problem: str
    affected_parties: Tuple[str, ...]
    lawful_basis: str
    licence_or_consent: str
    interface: str
    baseline: str
    expected_effect: str
    uncertainty: str
    risks_and_trade_offs: Tuple[str, ...]
    accountable_person: str
    stop_rule: str
    review_date: str


def validate_integration_task(task: IntegrationTask) -> ValidationResult:
    issues = []
    _check_id(issues, "task_id", task.task_id)
    for name in ("problem", "lawful_basis", "licence_or_consent", "interface", "baseline",
                 "expected_effect", "uncertainty", "accountable_person", "stop_rule"):
        _check_text(issues, name, getattr(task, name))
    _check_date(issues, "review_date", task.review_date)
    _check_items(issues, "affected_parties", task.affected_parties)
    _check_items(issues, "risks_and_trade_offs", task.risks_and_trade_offs)
    return _result(issues)
