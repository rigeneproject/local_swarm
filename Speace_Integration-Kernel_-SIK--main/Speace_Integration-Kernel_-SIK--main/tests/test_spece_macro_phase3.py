import unittest
from dataclasses import replace

from spece_macro import ImpactAssessment, ImpactDirection, IntegrationTask, Objective
from spece_macro.phase3 import (
    MissionOutcome, MissionProposal, PriorityRecord, rank_priorities,
    validate_mission_outcome, validate_mission_proposal, validate_priority,
)


def objective(objective_id="obj-1"):
    return Objective(objective_id, "Agenda 2030", "2015", 11, "11.6", "air quality",
                     ("residents",), "open catalogue", 42, "ug/m3", "PM2.5",
                     "calibration", ("coverage",), "founder", "2027-01-01",
                     ("catalogue:fixture",))


def impact(objective_id="obj-1"):
    return ImpactAssessment(objective_id, {"health": ImpactDirection.UNKNOWN},
                            ("report:fixture",), "no counterfactual")


class Phase3Tests(unittest.TestCase):
    def test_priorities_use_explicit_mission_order_without_score(self):
        a = PriorityRecord("mission-1", objective("obj-1"), impact("obj-1"), "budget-1")
        b = PriorityRecord("mission-1", objective("obj-2"), impact("obj-2"), "budget-1")
        ranked = rank_priorities((a, b), ("obj-2", "obj-1"))
        self.assertEqual([r.objective.objective_id for r in ranked], ["obj-2", "obj-1"])
        self.assertFalse(hasattr(ranked[0], "score"))
        with self.assertRaises(ValueError):
            rank_priorities((a,), ("obj-unknown",))

    def test_mission_proposal_requires_separation_and_alignment(self):
        task = IntegrationTask("task-1", "fragmented catalogue", ("residents",),
                               "open catalogue", "CC-BY-4.0", "catalogue metadata",
                               "no shared catalogue", "one proposal", "schema drift",
                               ("personal-data flags",), "founder",
                               "stop on licence withdrawal", "2027-01-01")
        proposal = MissionProposal("proposal-1", "scout", task, objective(), impact(),
                                   "aligned_for_proposal", "auditor", "founder")
        result = validate_mission_proposal(proposal)
        self.assertTrue(result.ok, result.issues)
        self.assertFalse(result.authorises_execution)
        self.assertFalse(validate_mission_proposal(replace(proposal, auditor_id="scout")).ok)
        self.assertFalse(validate_mission_proposal(replace(proposal, alignment_outcome="blocked")).ok)
        self.assertFalse(validate_mission_proposal(replace(proposal, approver_id="auditor")).ok)
        self.assertFalse(validate_priority(PriorityRecord(123, objective(), impact(), "budget-1")).ok)

    def test_outcome_requires_baseline_evidence_and_stop_state(self):
        outcome = MissionOutcome("proposal-1", "42 ug/m3", "40 ug/m3", impact(),
                                 False, ("report:fixture",))
        self.assertTrue(validate_mission_outcome(outcome).ok)
        self.assertFalse(validate_mission_outcome(replace(outcome, evidence_refs=())).ok)


if __name__ == "__main__":
    unittest.main()
