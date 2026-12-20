"""Phases 2.5 and 3: morphogenetic priorities and operational mission proposals.

Priorities are ranked only by an explicit, accountable mission order. There is
no global-need/fitness score, allocation, trust change or command. A mission
proposal is complete only with task, objective, per-dimension impact,
alignment outcome, independent auditor and responsible approver; validation
still authorises no execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

from .offline import (
    ImpactAssessment, IntegrationTask, Objective, ValidationResult,
    validate_impact, validate_integration_task, validate_objective,
)


def _result(issues) -> ValidationResult:
    issues = tuple(issues)
    return ValidationResult(ok=not issues, issues=issues, authorises_execution=False)


@dataclass(frozen=True)
class PriorityRecord:
    mission_id: str
    objective: Objective
    impact: ImpactAssessment
    budget_ref: str


def validate_priority(record: PriorityRecord) -> ValidationResult:
    issues = []
    if not isinstance(record.mission_id, str) or not record.mission_id or len(record.mission_id) > 128:
        issues.append("mission_id must be a bounded identifier")
    if not isinstance(record.budget_ref, str) or not record.budget_ref or len(record.budget_ref) > 128:
        issues.append("budget_ref must name a pre-approved budget")
    issues.extend(validate_objective(record.objective).issues)
    issues.extend(validate_impact(record.impact).issues)
    if record.impact.objective_id != record.objective.objective_id:
        issues.append("impact must belong to the priority objective")
    return _result(issues)


def rank_priorities(records: Iterable[PriorityRecord],
                    mission_order: Tuple[str, ...]) -> List[PriorityRecord]:
    """Return valid records in the accountable mission's explicit order.

    Unknown, duplicate or invalid records are refused rather than scored.
    """
    if len(set(mission_order)) != len(mission_order):
        raise ValueError("mission_order must not contain duplicates")
    by_id: Dict[str, PriorityRecord] = {}
    for record in records:
        result = validate_priority(record)
        if not result.ok:
            raise ValueError("; ".join(result.issues))
        if record.objective.objective_id in by_id:
            raise ValueError("duplicate priority objective")
        by_id[record.objective.objective_id] = record
    unknown = set(mission_order) - set(by_id)
    if unknown:
        raise ValueError(f"mission_order names unknown objectives: {sorted(unknown)}")
    return [by_id[objective_id] for objective_id in mission_order]


@dataclass(frozen=True)
class MissionProposal:
    proposal_id: str
    proposer_id: str
    task: IntegrationTask
    objective: Objective
    impact: ImpactAssessment
    alignment_outcome: str
    auditor_id: str
    approver_id: str


def validate_mission_proposal(proposal: MissionProposal) -> ValidationResult:
    issues = []
    for name in ("proposal_id", "proposer_id", "auditor_id", "approver_id"):
        value = getattr(proposal, name)
        if not isinstance(value, str) or not value.strip() or len(value) > 128:
            issues.append(f"{name} must be a bounded identifier")
    if proposal.alignment_outcome not in ("aligned_for_proposal", "conditional"):
        issues.append("alignment outcome must allow a proposal")
    if proposal.auditor_id == proposal.proposer_id:
        issues.append("auditor must differ from proposer")
    if proposal.approver_id == proposal.proposer_id:
        issues.append("approver must differ from proposer")
    if proposal.auditor_id == proposal.approver_id:
        issues.append("auditor must differ from approver")
    if proposal.task.accountable_person != proposal.objective.accountable_person:
        issues.append("task and objective accountable persons must match")
    if proposal.impact.objective_id != proposal.objective.objective_id:
        issues.append("impact must belong to the mission objective")
    issues.extend(validate_integration_task(proposal.task).issues)
    issues.extend(validate_objective(proposal.objective).issues)
    issues.extend(validate_impact(proposal.impact).issues)
    return _result(issues)


@dataclass(frozen=True)
class MissionOutcome:
    proposal_id: str
    baseline: str
    observed_indicator: str
    impact: ImpactAssessment
    stop_rule_triggered: bool
    evidence_refs: Tuple[str, ...]


def validate_mission_outcome(outcome: MissionOutcome) -> ValidationResult:
    issues = []
    if not outcome.proposal_id or len(outcome.proposal_id) > 128:
        issues.append("proposal_id must be a bounded identifier")
    if not outcome.baseline.strip() or not outcome.observed_indicator.strip():
        issues.append("baseline and observed indicator are required")
    if not isinstance(outcome.stop_rule_triggered, bool):
        issues.append("stop_rule_triggered must be boolean")
    if not outcome.evidence_refs or len(outcome.evidence_refs) > 64:
        issues.append("evidence_refs must be a non-empty bounded tuple")
    issues.extend(validate_impact(outcome.impact).issues)
    return _result(issues)
