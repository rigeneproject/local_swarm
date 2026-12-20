"""Probes for charter §20, regulatory and industrial alignment (proposed invariant SIK-I13).

SIK-I13: alignment only adds requirements. It mints nothing, changes no node, profile, policy or
Self, is read by neither the policy module nor the kernel, and more facts never mean fewer
requirements.
"""

import ast
import random
import unittest
from pathlib import Path

from sik import SPEACE_CELL_V0_4, Function, Node, Provenance, SIKError, regulatory_register as al
from sik.crypto import sign

REPO_ROOT = Path(__file__).resolve().parent.parent
ROOT_KEY = b"founder-root-key-for-tests-only"


def kernel():
    k = SPEACE_CELL_V0_4.build_kernel(ROOT_KEY, kernel_secret=b"k" * 32)
    k.register(Node("own-1", "tls://own-1.local", Provenance.P4, Function.AFFERENT, attested=True), 1)
    return k


class TestRegister(unittest.TestCase):
    def test_register_is_well_formed(self):
        self.assertEqual(al.check_register(), [])

    def test_broken_register_is_reported(self):
        bad = al.REGISTER + (al.Framework("eu-ai-act", "dup", "EU", al.Kind.LAW, (al.Domain.DATA,),
                                          (al.Trigger.ALWAYS,), "x", "x",
                                          (al.Requirement("r", "s", ("C-NOPE",)),), url="ftp://x"),)
        problems = al.check_register(bad)
        self.assertTrue(any("duplicate framework id eu-ai-act" in p for p in problems))
        self.assertTrue(any("unknown control C-NOPE" in p for p in problems))
        self.assertTrue(any("url must be https" in p for p in problems))

    def test_register_covers_every_domain_of_the_request(self):
        covered = {d for f in al.REGISTER for d in f.domains}
        self.assertEqual(covered, set(al.Domain))

    def test_no_entry_claims_a_founder_check_it_did_not_have(self):
        # §9: the check, its date and the source text are recorded by the founder, not by the drafter.
        self.assertTrue(all(f.verified_on is None for f in al.REGISTER))

    def test_register_hash_is_stable_and_content_bound(self):
        h = al.register_sha256()
        self.assertEqual(h, al.register_sha256())
        changed = al.with_control_status(al.CONTROLS, C_SBOM=al.ControlStatus.IMPLEMENTED)
        self.assertNotEqual(h, al.register_sha256(controls=changed))

    def test_diff_registers_names_changes(self):
        old = al.register_canonical()
        new = al.register_canonical(al.REGISTER[1:], al.with_control_status(al.CONTROLS, C_SBOM=al.ControlStatus.SPECIFIED))
        d = al.diff_registers(old, new)
        self.assertEqual(d["removed"], [al.REGISTER[0].framework_id])
        self.assertEqual(d["control_status_changed"], ["C-SBOM"])


class TestSIKI13OnlyAddsRequirements(unittest.TestCase):
    def test_requirements_are_monotone_in_facts(self):
        rng = random.Random(13)
        triggers = list(al.Trigger)
        for _ in range(300):
            base = frozenset(rng.sample(triggers, rng.randint(0, 6)))
            extra = base | {rng.choice(triggers)}
            small = al.required_controls(al.Deployment("u", Function.AFFERENT, 0, base))
            large = al.required_controls(al.Deployment("u", Function.AFFERENT, 0, extra))
            self.assertTrue(set(small) <= set(large), (base, extra))
            self.assertLessEqual(len(al.assess(al.Deployment("u", Function.AFFERENT, 0, base))["blocking"]),
                                 len(al.assess(al.Deployment("u", Function.AFFERENT, 0, extra))["blocking"]))

    def test_declared_band_raises_never_lowers(self):
        pay = al.Deployment("u", Function.EFFERENT, 1, frozenset({al.Trigger.PAYMENT}), band=al.Band.B1)
        self.assertEqual(pay.effective_band(), al.Band.B3)
        read = al.Deployment("u", Function.AFFERENT, 0, frozenset(), band=al.Band.B2)
        self.assertEqual(read.effective_band(), al.Band.B2)

    def test_assessment_and_record_change_no_kernel_state(self):
        k = kernel()
        before = (k.policy.policy_hash(), k.self_record.canonical(), SPEACE_CELL_V0_4.sha256(),
                  [n.record() for n in k.registry.nodes()], k.replay_live_capabilities())
        a = al.assess(al.DLT_STAGES[-1].deployment, profile=SPEACE_CELL_V0_4)
        entry = al.record(k, a, 2)
        after = (k.policy.policy_hash(), k.self_record.canonical(), SPEACE_CELL_V0_4.sha256(),
                 [n.record() for n in k.registry.nodes()], k.replay_live_capabilities())
        self.assertEqual(before, after)
        self.assertEqual(entry["kind"], "alignment_assessment")
        self.assertTrue(k.ledger.verify_chain())

    def test_alignment_note_kind_cannot_forge_gate_entries(self):
        k = kernel()
        for kind in ("admit", "cap_mint", "release_self", "alignmentadmit"):
            with self.assertRaises(SIKError):
                k.note(kind, {}, 2)

    def test_policy_kernel_and_profile_do_not_read_alignment(self):
        for name in ("policy.py", "kernel.py", "profile.py", "registry.py", "belief.py"):
            tree = ast.parse((REPO_ROOT / "sik" / name).read_text(encoding="utf-8"))
            mods = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    mods.add(node.module or "")
                    mods.update(a.name for a in node.names)
                elif isinstance(node, ast.Import):
                    mods.update(a.name for a in node.names)
            self.assertFalse({m for m in mods if "alignment" in m or "regulatory_register" in m}, name)

    def test_alignment_module_has_no_network_code(self):
        tree = ast.parse((REPO_ROOT / "sik" / "regulatory_register.py").read_text(encoding="utf-8"))
        mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        mods |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertFalse(mods & {"socket", "urllib", "http", "requests", "ssl", "asyncio", "httpx", "aiohttp"})


class TestAssessment(unittest.TestCase):
    def test_current_mapping_use_is_ready_for_research(self):
        use = al.Deployment("catalogue-mapping", Function.AFFERENT, 1, frozenset({al.Trigger.ITALY, al.Trigger.PUBLIC_SECTOR_DATA}))
        a = al.assess(use, profile=SPEACE_CELL_V0_4)
        self.assertTrue(a["ready"], a["blocking"])
        self.assertIn("it-cp-615ter", [f["framework_id"] for f in a["applicable"]])

    def test_unverified_binding_framework_blocks_use_beyond_research(self):
        use = al.Deployment("u", Function.AFFERENT, 1, frozenset({al.Trigger.PUBLIC_SECTOR_DATA}), research_only=False)
        a = al.assess(use)
        self.assertFalse(a["ready"])
        self.assertIn("source-check", [b["control"] for b in a["blocking"]])

    def test_voluntary_gaps_are_advisory(self):
        a = al.assess(al.Deployment("u", Function.ASSOCIATIVE, 1, frozenset()))
        self.assertTrue(a["ready"])
        self.assertIn("C-ACCOUNTABLE-PERSON", [x["control"] for x in a["advisory"]])

    def test_profile_cap_blocks(self):
        a = al.assess(al.Deployment("u", Function.EFFERENT, 1, frozenset()), profile=SPEACE_CELL_V0_4)
        self.assertIn("profile-cap", [b["control"] for b in a["blocking"]])

    def test_payment_needs_the_economic_controls(self):
        a = al.assess(al.Deployment("u", Function.EFFERENT, 1, frozenset({al.Trigger.CRYPTO_TRANSFER, al.Trigger.PAYMENT})))
        blocking = {b["control"] for b in a["blocking"]}
        self.assertTrue({"C-TRAVEL-RULE", "C-ACCOUNTABLE-PERSON", "C-AML-SCREENING", "C-FOUNDER-ENVELOPE",
                         "C-COMPENSATION", "C-KEY-CUSTODY", "C-SPEND-LIMITS"} <= blocking)

    def test_economic_rule_binds_even_without_a_binding_framework(self):
        # x402 alone is a voluntary protocol; SIK's own economic rule still blocks.
        a = al.assess(al.Deployment("u", Function.EFFERENT, 1, frozenset({al.Trigger.AUTONOMOUS_AGENT_TRANSACTION})))
        self.assertIn("C-SPEND-LIMITS", {b["control"] for b in a["blocking"]})

    def test_requirement_scope_narrows_within_a_framework(self):
        plain = al.required_controls(al.Deployment("u", Function.ASSOCIATIVE, 1, frozenset({al.Trigger.EU_MARKET})))
        ai_act = [s for sources in plain.values() for s in sources if s.startswith("eu-ai-act")]
        self.assertEqual(ai_act, [])
        talking = al.required_controls(al.Deployment("u", Function.ASSOCIATIVE, 1,
                                                     frozenset({al.Trigger.EU_MARKET, al.Trigger.AI_INTERACTS_WITH_PEOPLE})))
        self.assertIn("eu-ai-act Art. 50", talking["C-AI-TRANSPARENCY"])
        high = al.required_controls(al.Deployment("u", Function.ASSOCIATIVE, 1,
                                                  frozenset({al.Trigger.EU_MARKET, al.Trigger.HIGH_RISK_AI})))
        self.assertIn("eu-ai-act Art. 73", high["C-INCIDENT-REPORTING"])

    def test_internal_credits_select_payment_and_crypto_scope_rules(self):
        # SREIL E0: the rules that decide whether an internal credit stays a unit of account.
        use = al.Deployment("sreil-e0", Function.REGULATORY, 2, frozenset({al.Trigger.INTERNAL_CREDITS, al.Trigger.ITALY}))
        a = al.assess(use)
        applicable = {f["framework_id"] for f in a["applicable"]}
        self.assertTrue({"eu-psd2", "eu-emd2", "eu-mica"} <= applicable)
        self.assertIn("C-CREDIT-SCOPE", {b["control"] for b in a["blocking"]})
        # Scope rules only: no white paper, CASP licence or payment authorisation for credits alone.
        for c in ("C-TOKEN-DISCLOSURE", "C-AUTHORISATION", "C-KEY-CUSTODY"):
            self.assertNotIn(c, a["required_controls"])
        paid = al.required_controls(al.Deployment("u", Function.EFFERENT, 1,
                                                  frozenset({al.Trigger.INTERNAL_CREDITS, al.Trigger.PAYMENT})))
        self.assertIn("eu-psd2 Title II", paid["C-AUTHORISATION"])

    def test_smart_contract_data_sharing_maps_data_act_article_36(self):
        a = al.assess(al.Deployment("u", Function.REGULATORY, 1, frozenset({al.Trigger.SMART_CONTRACT_DATA_SHARING})))
        self.assertTrue({"C-SC-TERMINATION", "C-SC-ACCESS-CONTROL", "C-SC-ARCHIVING", "C-SC-AUDIT"}
                        <= set(a["required_controls"]))


class TestHarmonisation(unittest.TestCase):
    def test_baseline_is_shared_across_regimes(self):
        rows = al.harmonised_baseline()
        ids = [r["control"] for r in rows]
        self.assertIn("C-LEDGER", ids)
        for r in rows:
            self.assertGreaterEqual(r["frameworks"], 3)
            self.assertGreaterEqual(len(r["jurisdictions"]), 2)
            self.assertGreaterEqual(len(r["domains"]), 2)

    def test_crosswalk_lists_only_known_controls(self):
        self.assertTrue(set(al.crosswalk()) <= set(al.CONTROLS))


class TestDLTStages(unittest.TestCase):
    def test_no_dlt_stage_is_ready_under_v0_4_without_decisions(self):
        for stage in al.DLT_STAGES:
            r = al.stage_readiness(stage, SPEACE_CELL_V0_4)
            self.assertFalse(r["ready"], stage.stage_id)

    def test_s0_needs_only_its_decision(self):
        s0 = al.DLT_STAGES[0]
        self.assertTrue(al.stage_readiness(s0, SPEACE_CELL_V0_4, frozenset({"DLT-S0"}))["ready"])

    def test_s1_and_s3_stay_blocked_by_band_b3_under_v0_4(self):
        for stage in (al.DLT_STAGES[1], al.DLT_STAGES[3]):
            r = al.stage_readiness(stage, SPEACE_CELL_V0_4, frozenset(stage.decisions))
            self.assertEqual(r["band"], "B3")
            self.assertTrue(any("band B3 unreachable" in b for b in r["blockers"]), r["blockers"])

    def test_decisions_need_a_founder_signature_bound_to_decision_and_system(self):
        d2 = al.FounderDecision("D2", "accept W3C VC registry X", "2026-12-09")
        d14 = al.FounderDecision("D14", "accountable person", "2026-12-09")
        good = sign(ROOT_KEY, d2.signing_body("speace"))
        ids = al.verified_decisions(ROOT_KEY, "speace", [(d2, good), (d14, good), (d2, "00")])
        self.assertEqual(ids, frozenset({"D2"}))
        self.assertEqual(al.verified_decisions(ROOT_KEY, "q_speace", [(d2, good)]), frozenset())
        self.assertEqual(al.verified_decisions(b"not-the-root", "speace", [(d2, good)]), frozenset())


class TestReportScript(unittest.TestCase):
    def test_report_renders_with_lf_and_names_every_stage(self):
        import sys
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_alignment_report as report
        text = report.render(SPEACE_CELL_V0_4, "2026-12-09")
        self.assertNotIn("\r", text)
        for stage in al.DLT_STAGES:
            self.assertIn(f"### {stage.stage_id}:", text)
        self.assertIn(al.register_sha256(), text)


if __name__ == "__main__":
    unittest.main()
