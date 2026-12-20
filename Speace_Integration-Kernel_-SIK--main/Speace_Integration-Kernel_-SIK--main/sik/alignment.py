"""Offline alignment assessment for external governance and technology processes.

The module translates a described process into SIK routes, risk bands, blockers
and evidence requirements. It deliberately has no network code and no authority:
an assessment never admits a node, grants a capability, approves a change or
authorises execution. Those decisions remain with the SIK gate and the founder
(charter sections 14, 19.1 and 19.2).

Integration with the regulatory register (charter section 20):

- the risk band follows the facts by the letter of section 19.3: any token or
  financial effect, and any DLT or smart-contract execution, is irreversible and
  therefore B3; a declared flag can raise the band, never lower it;
- a DLT authorisation counts only when the founder decisions it needs are in
  `decisions`, the output of `regulatory_register.verified_decisions` (founder
  signatures). The `dlt_protocol_authorised` flag alone is a claim, not proof;
- depth caps and provenance floors come from the active profile, not constants;
- `jurisdictions` and `domains` select the applicable frameworks of the register;
- economic execution needs the controls of rule AL-3 to be implemented.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Tuple

from . import regulatory_register as rr
from .profile import SPEACE_CELL_V0_4, KernelProfile
from .types import Function, Provenance


class AlignmentDomain(str, Enum):
    AGENTIC_AI = "agentic_ai"
    SMART_CONTRACT = "smart_contract"
    BLOCKCHAIN_DLT = "blockchain_dlt"
    TOKENISED_SYSTEM = "tokenised_system"
    IOT = "iot"
    ROBOTICS = "robotics"
    INDUSTRY_4_0_5_0 = "industry_4_0_5_0"
    SMART_CITY = "smart_city"
    PUBLIC_GOVERNANCE = "public_governance"
    ENTERPRISE_GOVERNANCE = "enterprise_governance"


class AlignmentMode(str, Enum):
    OBSERVE = "observe"
    PROPOSE = "propose"
    EXECUTE = "execute"


class ChangeClass(str, Enum):
    OBSERVATION = "observation"
    BELIEF = "belief"
    SELF_OR_ROOT_PROFILE = "self_or_root_profile"
    DERIVED_PROFILE = "derived_profile"
    CODE_OR_DOCUMENT = "code_or_document"
    NODE = "node"
    MODEL_OR_PROVIDER = "model_or_provider"
    INVARIANT = "invariant"


class AlignmentStatus(str, Enum):
    ALIGNED_FOR_PROPOSAL = "aligned_for_proposal"
    CONDITIONAL = "conditional"
    FOUNDER_DECISION = "founder_decision"
    BLOCKED = "blocked"


DEFAULT_PROFILE: KernelProfile = SPEACE_CELL_V0_4


def profile_depth_caps(profile: KernelProfile) -> Dict[Function, int]:
    """Depth caps of a released profile, read from its body schema."""
    return {f: profile.body_schema.get(f.value, {}).get("max_depth", -1) for f in Function}


# Caps of speace-cell-v0.4, kept for callers of the first version. Read from the profile, so
# they cannot drift from it.
V0_4_DEPTH_CAPS: Dict[Function, int] = profile_depth_caps(SPEACE_CELL_V0_4)

# Register domains each alignment domain draws its frameworks from.
_REGISTER_DOMAINS: Dict["AlignmentDomain", Tuple[rr.Domain, ...]] = {}

# Founder decisions a DLT execution needs (charter section 20.5): economic acts are stage S3,
# any other ledger write is stage S1.
DLT_ECONOMIC_DECISIONS: FrozenSet[str] = frozenset({"D2", "D13", "D14"})
DLT_WRITE_DECISIONS: FrozenSet[str] = frozenset({"D1-anchor", "D12"})

_ROUTE_BY_CHANGE: Dict[ChangeClass, str] = {
    ChangeClass.OBSERVATION: "proposal-only",
    ChangeClass.BELIEF: "X-A",
    ChangeClass.SELF_OR_ROOT_PROFILE: "X-B",
    ChangeClass.DERIVED_PROFILE: "X-C",
    ChangeClass.CODE_OR_DOCUMENT: "X-D",
    ChangeClass.NODE: "X-E",
    ChangeClass.MODEL_OR_PROVIDER: "X-F",
    ChangeClass.INVARIANT: "X-G",
}

_DOMAIN_EVIDENCE: Dict[AlignmentDomain, Tuple[str, ...]] = {
    AlignmentDomain.AGENTIC_AI: (
        "agent role, autonomy envelope and human-oversight record",
        "model/provider identity and change record",
        "logging, evaluation and incident-response evidence",
    ),
    AlignmentDomain.SMART_CONTRACT: (
        "contract identity, version, audit and upgrade/pause authority",
        "key-custody, finality, replay and revocation analysis",
    ),
    AlignmentDomain.BLOCKCHAIN_DLT: (
        "DLT protocol authorisation and operator/validator governance record",
        "identity, key-custody, finality and data-erasure/conflict analysis",
    ),
    AlignmentDomain.TOKENISED_SYSTEM: (
        "token rights, issuer/operator role and consumer/financial applicability review",
        "custody, settlement, reversal and loss-allocation record",
    ),
    AlignmentDomain.IOT: (
        "device/operator identity, declared openness and terms snapshot",
        "firmware/update, credential and vulnerability-handling evidence",
    ),
    AlignmentDomain.ROBOTICS: (
        "safety case, operating envelope, interlocks and emergency-stop evidence",
        "human supervision, incident and compensation plan",
    ),
    AlignmentDomain.INDUSTRY_4_0_5_0: (
        "OT/IT zone-and-conduit map and safety/availability assessment",
        "human-centred work impact and change-management record",
    ),
    AlignmentDomain.SMART_CITY: (
        "public-purpose, procurement/accountability and data-governance record",
        "affected-community, accessibility and redress assessment",
    ),
    AlignmentDomain.PUBLIC_GOVERNANCE: (
        "legal basis, competent authority, jurisdiction and review/appeal route",
        "public accountability, transparency and records-retention record",
    ),
    AlignmentDomain.ENTERPRISE_GOVERNANCE: (
        "accountable owner, approval authority and segregation-of-duties record",
        "risk, audit, incident and supplier-management evidence",
    ),
}


_REGISTER_DOMAINS.update({
    AlignmentDomain.AGENTIC_AI: (rr.Domain.AGENTIC_AI,),
    AlignmentDomain.SMART_CONTRACT: (rr.Domain.DLT,),
    AlignmentDomain.BLOCKCHAIN_DLT: (rr.Domain.DLT,),
    AlignmentDomain.TOKENISED_SYSTEM: (rr.Domain.TOKENISATION,),
    AlignmentDomain.IOT: (rr.Domain.IOT,),
    AlignmentDomain.ROBOTICS: (rr.Domain.ROBOTICS,),
    AlignmentDomain.INDUSTRY_4_0_5_0: (rr.Domain.INDUSTRY,),
    AlignmentDomain.SMART_CITY: (rr.Domain.SMART_CITY,),
    AlignmentDomain.PUBLIC_GOVERNANCE: (rr.Domain.DATA, rr.Domain.CRIMINAL),
    AlignmentDomain.ENTERPRISE_GOVERNANCE: (rr.Domain.CYBER,),
})

# Register entries that apply wherever the process runs.
_GLOBAL_JURISDICTIONS = frozenset({"international", "open protocol"})


def applicable_frameworks(request: "AlignmentRequest",
                          register: Tuple[rr.Framework, ...] = rr.REGISTER) -> Tuple[str, ...]:
    """Register frameworks of the request's jurisdictions (plus international ones) and domains."""
    wanted = {j.strip().lower() for j in request.jurisdictions} | _GLOBAL_JURISDICTIONS
    domains = {d for a in request.domains for d in _REGISTER_DOMAINS[a]}
    return tuple(sorted(f.framework_id for f in register
                        if f.jurisdiction.lower() in wanted and domains & set(f.domains)))


@dataclass(frozen=True)
class AlignmentRequest:
    """A typed description of an external process to align with SIK.

    Boolean fields are evidence claims made by the proposer. The assessor does
    not verify them against the outside world; the auditor/founder route does.
    """

    process_id: str
    domains: Tuple[AlignmentDomain, ...]
    jurisdictions: Tuple[str, ...] = ()
    mode: AlignmentMode = AlignmentMode.PROPOSE
    change_class: ChangeClass = ChangeClass.OBSERVATION
    requested_function: Function = Function.ASSOCIATIVE
    requested_depth: int = 0
    provenance: Provenance = Provenance.P0

    founder_owned: bool = False
    operator_declared_open: bool = False
    source_snapshot_recorded: bool = False
    applicability_reviewed: bool = False
    terms_snapshot_recorded: bool = False
    unresolved_conflict: bool = False

    personal_data: bool = False
    gdpr_basis_recorded: bool = False
    assessment_recorded: bool = False

    direct_device_contact: bool = False
    scan_or_probe: bool = False
    credentials_required: bool = False

    safety_relevant: bool = False
    physical_actuation: bool = False
    irreversible_effect: bool = False
    financial_or_token_effect: bool = False
    smart_contract_or_dlt: bool = False
    dlt_protocol_authorised: bool = False
    founder_envelope_recorded: bool = False


@dataclass(frozen=True)
class AlignmentAssessment:
    process_id: str
    status: AlignmentStatus
    route: str
    risk_band: str
    blockers: Tuple[str, ...]
    required_evidence: Tuple[str, ...]
    controls: Tuple[str, ...]
    next_step: str
    authorises_execution: bool = False
    frameworks: Tuple[str, ...] = ()

    def record(self) -> Dict[str, object]:
        return {
            "process_id": self.process_id,
            "status": self.status.value,
            "route": self.route,
            "risk_band": self.risk_band,
            "blockers": list(self.blockers),
            "required_evidence": list(self.required_evidence),
            "controls": list(self.controls),
            "next_step": self.next_step,
            "authorises_execution": self.authorises_execution,
            "frameworks": list(self.frameworks),
        }


def _unique(items: Iterable[str]) -> Tuple[str, ...]:
    seen = set()
    out: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return tuple(out)


def assess_alignment(
    request: AlignmentRequest,
    depth_caps: Optional[Dict[Function, int]] = None,
    *,
    profile: Optional[KernelProfile] = None,
    decisions: FrozenSet[str] = frozenset(),
) -> AlignmentAssessment:
    """Assess alignment without granting authority or contacting any system.

    `profile` is the active profile (default: the newest root, speace-cell-v0.4); its caps and
    trust policy apply unless `depth_caps` overrides the caps. `decisions` holds the founder
    decision ids whose signatures verified (`regulatory_register.verified_decisions`).
    """

    if not request.process_id or any(ch.isspace() for ch in request.process_id):
        raise ValueError("process_id must be a non-empty token without whitespace")
    if not request.domains:
        raise ValueError("at least one alignment domain is required")
    if request.requested_depth < 0 or request.requested_depth > 3:
        raise ValueError("requested_depth must be between 0 and 3")

    active = profile if profile is not None else DEFAULT_PROFILE
    caps = dict(profile_depth_caps(active) if depth_caps is None else depth_caps)
    blockers: List[str] = []
    conditions: List[str] = []
    founder_decisions: List[str] = []
    evidence: List[str] = [
        "source identity, version, jurisdiction, applicability and check date",
        "SIK route, function, depth, provenance and risk-band assignment",
        "proposer/verifier separation and decision evidence",
    ]
    controls: List[str] = [
        "SIK-I0: reachable is not open",
        "SIK-I1/SIK-I2: complete mediation and no ambient authority",
        "SIK-I7: full record, fail closed",
        "EGK-E4: observed external content remains typed data",
        "EGK-E6: proposer is not verifier",
    ]

    for domain in request.domains:
        evidence.extend(_DOMAIN_EVIDENCE[domain])

    frameworks = applicable_frameworks(request)
    if not request.jurisdictions:
        conditions.append("name the jurisdictions where the process runs, so its frameworks can be selected")
    elif frameworks:
        evidence.append("applicability check against register frameworks: " + ", ".join(frameworks))

    if request.scan_or_probe:
        blockers.append("scans, probes and scan-index discovery are prohibited (SIK-I0/SIK-I9)")
    if request.credentials_required:
        blockers.append("credentials or API keys are not an authorised discovery/access path")
    if request.provenance == Provenance.X:
        blockers.append("provenance X is never admitted (SIK-I0)")
    if request.provenance == Provenance.P4 and not request.founder_owned:
        blockers.append("provenance P4 means founder-controlled keys and configuration; "
                        "a source not founder-owned cannot claim it (charter section 3.1)")
    if request.provenance == Provenance.P0 and request.requested_depth > 0:
        blockers.append("P0 sources remain at depth 0")

    legitimate_source = request.founder_owned or request.operator_declared_open
    if not legitimate_source:
        blockers.append("source is neither founder-owned nor declared open by its operator")
    if request.direct_device_contact and not request.founder_owned:
        blockers.append("direct contact with third-party catalogue devices is prohibited")
    if not request.source_snapshot_recorded:
        conditions.append("record an immutable source snapshot or versioned source reference")
    if not request.applicability_reviewed:
        conditions.append("record jurisdiction, actor role, applicability and review date")
    if request.operator_declared_open and not request.terms_snapshot_recorded:
        conditions.append("snapshot the operator licence/terms and required attribution")
    if request.unresolved_conflict:
        founder_decisions.append("resolve conflicting legal, contractual or jurisdictional requirements")
        evidence.append("conflict analysis and qualified legal/professional review where applicable")

    cap = caps.get(request.requested_function, -1)
    if request.requested_depth > cap:
        blockers.append(
            f"requested {request.requested_function.value} depth {request.requested_depth} "
            f"exceeds active profile cap {cap}; a founder-released profile change is required"
        )
    floor = active.policy.effective_min_provenance(request.requested_function, request.requested_depth)
    if floor is None:
        blockers.append(f"{request.requested_function.value} depth {request.requested_depth} is "
                        f"unreachable under the trust policy of {active.profile_id}")
    elif request.provenance != Provenance.X and request.provenance < floor:
        blockers.append(f"{request.requested_function.value} depth {request.requested_depth} needs "
                        f"provenance {floor.name} or higher; request has {request.provenance.name} (charter section 5)")

    # Band from the facts (charter section 19.3). A token or financial effect moves value, and a
    # DLT or smart-contract execution writes a public record: both are irreversible, so B3.
    dlt_execution = request.smart_contract_or_dlt and request.mode == AlignmentMode.EXECUTE
    risk_band = "B1"
    if request.personal_data:
        risk_band = "B2"
    if (request.safety_relevant or request.physical_actuation or request.irreversible_effect
            or request.financial_or_token_effect or dlt_execution):
        risk_band = "B3"

    if request.personal_data:
        evidence.extend((
            "personal-data minimisation, retention and data-subject-rights record",
            "GDPR basis and DPIA where its conditions apply",
        ))
        if request.requested_depth > 0 and not request.gdpr_basis_recorded:
            blockers.append("personal data cannot pass depth 0 without a recorded GDPR basis")
        if not request.assessment_recorded:
            conditions.append("record the B2 privacy/security/dependency assessment")

    if risk_band == "B3":
        evidence.extend((
            "founder envelope and compensation/rollback plan recorded before action",
            "hardware interlocks, actuator allow-list and dual-use screening",
        ))
        if request.mode == AlignmentMode.EXECUTE and not request.founder_envelope_recorded:
            blockers.append("B3 execution requires a recorded founder envelope")
        elif request.mode != AlignmentMode.OBSERVE:
            founder_decisions.append("approve the B3 envelope, safety case and compensation plan")
        if request.mode == AlignmentMode.EXECUTE and caps.get(Function.EFFERENT, -1) < 1:
            blockers.append(f"B3 execution is unreachable while {active.profile_id} caps efferent "
                            f"at d{caps.get(Function.EFFERENT, -1)} (charter section 19.3)")

    if request.financial_or_token_effect:
        controls.append("AL-3: accountable person, ledger keys apart from the root key, per-agent spending caps")
        evidence.append("signed mandate naming the accountable person, cap, expiry and allowed counterparties")
        if request.mode == AlignmentMode.EXECUTE:
            missing = [c for c in rr.ECONOMIC_CONTROLS
                       if rr.CONTROLS[c].status != rr.ControlStatus.IMPLEMENTED]
            if missing:
                blockers.append("economic execution needs controls not yet implemented (AL-3): " + ", ".join(missing))

    dlt_in_scope = request.smart_contract_or_dlt or any(
        domain in {
            AlignmentDomain.SMART_CONTRACT,
            AlignmentDomain.BLOCKCHAIN_DLT,
            AlignmentDomain.TOKENISED_SYSTEM,
        }
        for domain in request.domains
    )
    needed = DLT_ECONOMIC_DECISIONS if request.financial_or_token_effect else DLT_WRITE_DECISIONS
    dlt_authorised = request.dlt_protocol_authorised and needed <= decisions
    if dlt_in_scope and request.dlt_protocol_authorised and not dlt_authorised:
        evidence.append("claimed DLT authorisation is not backed by founder-signed decisions: "
                        + ", ".join(sorted(needed - decisions)))
    if dlt_in_scope and not dlt_authorised:
        if request.mode == AlignmentMode.EXECUTE:
            blockers.append("no smart-contract/blockchain/DLT protocol is authorised for execution")
        else:
            founder_decisions.append(
                "decide whether any smart-contract/blockchain/DLT protocol may be authorised (D1/D2)"
            )
        controls.append("no wallet, transaction signing, on-chain identity or payment by alignment alone")

    if request.change_class in {
        ChangeClass.SELF_OR_ROOT_PROFILE,
        ChangeClass.DERIVED_PROFILE,
        ChangeClass.MODEL_OR_PROVIDER,
        ChangeClass.INVARIANT,
    }:
        founder_decisions.append("founder approval is required for this transformation route")
    if request.change_class == ChangeClass.NODE and request.mode == AlignmentMode.EXECUTE:
        founder_decisions.append("node adoption/admission requires founder-signed input and the SIK gate")

    if blockers:
        status = AlignmentStatus.BLOCKED
        next_step = "Do not execute; redesign the process or seek a founder charter/profile decision."
    elif founder_decisions:
        status = AlignmentStatus.FOUNDER_DECISION
        next_step = "Prepare the evidence pack for founder decision; alignment alone grants no authority."
    elif conditions:
        status = AlignmentStatus.CONDITIONAL
        next_step = "Complete the missing evidence, then reassess before any SIK route is used."
    else:
        status = AlignmentStatus.ALIGNED_FOR_PROPOSAL
        next_step = "Submit as a proposal through the named SIK route; the gate/founder still decides."

    return AlignmentAssessment(
        process_id=request.process_id,
        status=status,
        route=_ROUTE_BY_CHANGE[request.change_class],
        risk_band=risk_band,
        blockers=_unique(blockers),
        required_evidence=_unique(evidence + conditions + founder_decisions),
        controls=_unique(controls),
        next_step=next_step,
        authorises_execution=False,
        frameworks=frameworks,
    )


def record(kernel: Any, assessment: AlignmentAssessment, now: int) -> Dict[str, Any]:
    """Write an assessment to the ledger as a note. It grants nothing and changes no kernel state."""
    return kernel.note("alignment_process", assessment.record(), now)
