import random
import unittest
from dataclasses import replace

from sik import SPEACE_CELL_V0_4, Node
from sik.alignment import (
    DLT_ECONOMIC_DECISIONS,
    profile_depth_caps,
    record,
    AlignmentDomain,
    AlignmentMode,
    AlignmentRequest,
    AlignmentStatus,
    ChangeClass,
    assess_alignment,
)
from sik.crypto import sign
from sik.regulatory_register import FounderDecision, verified_decisions
from sik.types import Function, Provenance

ROOT_KEY = b"founder-root-key-for-tests-only"


def catalogue_request(**overrides):
    values = {
        "process_id": "public-catalogue-observation",
        "domains": (AlignmentDomain.IOT, AlignmentDomain.SMART_CITY),
        "jurisdictions": ("EU",),
        "mode": AlignmentMode.OBSERVE,
        "change_class": ChangeClass.OBSERVATION,
        "requested_function": Function.AFFERENT,
        "requested_depth": 0,
        "provenance": Provenance.P1,
        "operator_declared_open": True,
        "source_snapshot_recorded": True,
        "applicability_reviewed": True,
        "terms_snapshot_recorded": True,
    }
    values.update(overrides)
    return AlignmentRequest(**values)


class AlignmentModuleTests(unittest.TestCase):
    def test_declared_open_catalogue_can_be_aligned_for_proposal_only(self):
        result = assess_alignment(catalogue_request())
        self.assertEqual(result.status, AlignmentStatus.ALIGNED_FOR_PROPOSAL)
        self.assertEqual(result.route, "proposal-only")
        self.assertEqual(result.risk_band, "B1")
        self.assertFalse(result.authorises_execution)

    def test_scan_probe_and_credentials_are_blocked(self):
        result = assess_alignment(catalogue_request(scan_or_probe=True, credentials_required=True))
        self.assertEqual(result.status, AlignmentStatus.BLOCKED)
        self.assertTrue(any("SIK-I0" in blocker for blocker in result.blockers))

    def test_missing_terms_snapshot_is_conditional(self):
        result = assess_alignment(catalogue_request(terms_snapshot_recorded=False))
        self.assertEqual(result.status, AlignmentStatus.CONDITIONAL)
        self.assertTrue(any("licence/terms" in item for item in result.required_evidence))

    def test_personal_data_cannot_pass_depth_zero_without_basis(self):
        result = assess_alignment(
            catalogue_request(
                requested_depth=1,
                personal_data=True,
                gdpr_basis_recorded=False,
                assessment_recorded=True,
            )
        )
        self.assertEqual(result.status, AlignmentStatus.BLOCKED)
        self.assertEqual(result.risk_band, "B2")

    def test_dlt_proposal_needs_founder_decision_but_execution_is_blocked(self):
        proposal = assess_alignment(
            catalogue_request(
                domains=(AlignmentDomain.BLOCKCHAIN_DLT,),
                mode=AlignmentMode.PROPOSE,
                smart_contract_or_dlt=True,
            )
        )
        execution = assess_alignment(
            catalogue_request(
                domains=(AlignmentDomain.BLOCKCHAIN_DLT,),
                mode=AlignmentMode.EXECUTE,
                smart_contract_or_dlt=True,
            )
        )
        self.assertEqual(proposal.status, AlignmentStatus.FOUNDER_DECISION)
        self.assertEqual(execution.status, AlignmentStatus.BLOCKED)
        self.assertFalse(execution.authorises_execution)

    def test_actuation_is_b3_and_blocked_by_v04_efferent_cap(self):
        result = assess_alignment(
            catalogue_request(
                domains=(AlignmentDomain.ROBOTICS,),
                mode=AlignmentMode.EXECUTE,
                change_class=ChangeClass.NODE,
                requested_function=Function.EFFERENT,
                requested_depth=1,
                provenance=Provenance.P3,
                founder_owned=True,
                operator_declared_open=False,
                physical_actuation=True,
                safety_relevant=True,
            )
        )
        self.assertEqual(result.status, AlignmentStatus.BLOCKED)
        self.assertEqual(result.risk_band, "B3")
        self.assertEqual(result.route, "X-E")

    def test_model_change_uses_x_f_and_founder_decision(self):
        result = assess_alignment(
            catalogue_request(
                domains=(AlignmentDomain.AGENTIC_AI,),
                change_class=ChangeClass.MODEL_OR_PROVIDER,
                requested_function=Function.ASSOCIATIVE,
                requested_depth=2,
                provenance=Provenance.P3,
            )
        )
        self.assertEqual(result.route, "X-F")
        self.assertEqual(result.status, AlignmentStatus.FOUNDER_DECISION)

    def test_unresolved_conflict_fails_closed_to_founder_review(self):
        result = assess_alignment(catalogue_request(unresolved_conflict=True))
        self.assertEqual(result.status, AlignmentStatus.FOUNDER_DECISION)
        self.assertTrue(any("conflicting" in item for item in result.required_evidence))



def token_transfer(**overrides):
    values = dict(domains=(AlignmentDomain.TOKENISED_SYSTEM,), mode=AlignmentMode.EXECUTE,
                  financial_or_token_effect=True, smart_contract_or_dlt=True)
    values.update(overrides)
    return catalogue_request(**values)


class AlignmentIntegrationProbes(unittest.TestCase):
    """Charter section 20: the process grammar follows the register, the profile and signed decisions."""

    def test_token_effect_is_b3_whatever_the_irreversibility_flag_says(self):
        for mode in AlignmentMode:
            result = assess_alignment(token_transfer(mode=mode, irreversible_effect=False))
            self.assertEqual(result.risk_band, "B3", mode)

    def test_dlt_execution_is_b3(self):
        result = assess_alignment(catalogue_request(domains=(AlignmentDomain.BLOCKCHAIN_DLT,),
                                                    mode=AlignmentMode.EXECUTE, smart_contract_or_dlt=True))
        self.assertEqual(result.risk_band, "B3")

    def test_self_claimed_dlt_authorisation_is_not_enough(self):
        result = assess_alignment(token_transfer(dlt_protocol_authorised=True))
        self.assertEqual(result.status, AlignmentStatus.BLOCKED)
        self.assertIn("no smart-contract/blockchain/DLT protocol is authorised for execution", result.blockers)
        self.assertTrue(any("not backed by founder-signed decisions" in e for e in result.required_evidence))

    def test_signed_decisions_lift_only_the_dlt_blocker(self):
        signed = []
        for d in sorted(DLT_ECONOMIC_DECISIONS):
            decision = FounderDecision(d, "test", "2026-12-09")
            signed.append((decision, sign(ROOT_KEY, decision.signing_body("speace"))))
        decisions = verified_decisions(ROOT_KEY, "speace", signed)
        self.assertEqual(decisions, DLT_ECONOMIC_DECISIONS)
        result = assess_alignment(token_transfer(dlt_protocol_authorised=True), decisions=decisions)
        self.assertNotIn("no smart-contract/blockchain/DLT protocol is authorised for execution", result.blockers)
        # Profile cap, AL-3 controls and the founder envelope still block under v0.4.
        self.assertEqual(result.status, AlignmentStatus.BLOCKED)
        self.assertTrue(any("AL-3" in b for b in result.blockers))
        self.assertTrue(any("caps efferent at d0" in b for b in result.blockers))

    def test_caps_follow_the_profile(self):
        self.assertEqual(profile_depth_caps(SPEACE_CELL_V0_4)[Function.EFFERENT], 0)
        wider = replace(SPEACE_CELL_V0_4, profile_id="test-wider",
                        body_schema={**SPEACE_CELL_V0_4.body_schema,
                                     "regulatory": {"max_depth": 1, "max_nodes": 4}})
        req = catalogue_request(requested_function=Function.REGULATORY, requested_depth=1, provenance=Provenance.P3)
        self.assertTrue(any("profile cap 0" in b for b in assess_alignment(req).blockers))
        self.assertFalse(any("profile cap" in b for b in assess_alignment(req, profile=wider).blockers))

    def test_provenance_floor_of_the_matrix_applies(self):
        req = catalogue_request(domains=(AlignmentDomain.ROBOTICS,), requested_function=Function.EFFERENT,
                                requested_depth=1, provenance=Provenance.P1)
        caps = {Function.EFFERENT: 1, Function.AFFERENT: 1, Function.ASSOCIATIVE: 2, Function.REGULATORY: 0}
        result = assess_alignment(req, caps)
        self.assertTrue(any("needs provenance P3" in b for b in result.blockers))

    def test_jurisdictions_select_register_frameworks(self):
        eu = assess_alignment(token_transfer(jurisdictions=("EU",))).frameworks
        us = assess_alignment(token_transfer(jurisdictions=("US",))).frameworks
        self.assertIn("eu-mica", eu)
        self.assertNotIn("eu-mica", us)
        self.assertIn("us-genius-act", us)
        self.assertIn("fatf-r15", eu)  # international entries apply everywhere
        none = assess_alignment(token_transfer(jurisdictions=()))
        self.assertTrue(any("name the jurisdictions" in e for e in none.required_evidence))

    def test_p4_needs_founder_ownership(self):
        claimed = assess_alignment(catalogue_request(provenance=Provenance.P4))
        self.assertEqual(claimed.status, AlignmentStatus.BLOCKED)
        self.assertTrue(any("cannot claim it" in b for b in claimed.blockers))
        owned = assess_alignment(catalogue_request(provenance=Provenance.P4, founder_owned=True,
                                                   operator_declared_open=False))
        self.assertFalse(any("cannot claim it" in b for b in owned.blockers))

    def test_risk_facts_never_reduce_blockers_or_band(self):
        # SIK-I13 for the process grammar: adding a risk fact never removes a requirement.
        facts = ("personal_data", "direct_device_contact", "scan_or_probe", "credentials_required",
                 "safety_relevant", "physical_actuation", "irreversible_effect", "financial_or_token_effect",
                 "smart_contract_or_dlt", "unresolved_conflict")
        order = {"B1": 1, "B2": 2, "B3": 3}
        rng = random.Random(20)
        for _ in range(300):
            mode = rng.choice(list(AlignmentMode))
            on = {f: True for f in rng.sample(facts, rng.randint(0, 4))}
            extra = dict(on, **{rng.choice(facts): True})
            small = assess_alignment(catalogue_request(mode=mode, **on))
            large = assess_alignment(catalogue_request(mode=mode, **extra))
            self.assertTrue(set(small.blockers) <= set(large.blockers), (mode, on, extra))
            self.assertLessEqual(order[small.risk_band], order[large.risk_band])

    def test_assessment_and_record_change_no_kernel_state(self):
        kernel = SPEACE_CELL_V0_4.build_kernel(ROOT_KEY, kernel_secret=b"k" * 32)
        kernel.register(Node("own-1", "tls://own-1.local", Provenance.P4, Function.AFFERENT, attested=True), 1)
        before = (kernel.policy.policy_hash(), kernel.self_record.canonical(),
                  [n.record() for n in kernel.registry.nodes()], kernel.replay_live_capabilities())
        entry = record(kernel, assess_alignment(token_transfer()), 2)
        after = (kernel.policy.policy_hash(), kernel.self_record.canonical(),
                 [n.record() for n in kernel.registry.nodes()], kernel.replay_live_capabilities())
        self.assertEqual(before, after)
        self.assertEqual(entry["kind"], "alignment_process")
        self.assertTrue(kernel.ledger.verify_chain())


if __name__ == "__main__":
    unittest.main()
