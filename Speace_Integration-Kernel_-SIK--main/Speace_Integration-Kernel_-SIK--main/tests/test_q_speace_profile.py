"""Probes for the q_speace adaptation, steps A1 and A2 (docs/adaptations/q_speace.md).

A1: the derived profile `q_speace-cell-v0.1` only tightens `speace-cell-v0.4` (SIK-I10), its file
matches the code, and it loads as released only with a founder signature.
A2: project rules are shown to agents after R1-R7, cannot reuse or replace the generic rules, cannot
be dropped by a further derivation, and change no authorisation.
"""
import dataclasses
import os
import unittest
from pathlib import Path

from sik import (
    AGENT_RULES, Q_SPEACE_CELL_V0_1, SPEACE_CELL_V0_1, SPEACE_CELL_V0_2, SPEACE_CELL_V0_3,
    SPEACE_CELL_V0_4, AgentHandle, Function, KernelProfile, Node, ProfileError, Provenance,
)
from sik.crypto import sign
from sik.profile import loosenings

REPO_ROOT = Path(__file__).resolve().parent.parent
Q_FILE = REPO_ROOT / "profiles" / "q_speace-cell-v0.1.json"
DAY = 86_400


def agent_kernel(profile):
    k = profile.build_kernel(root_key=os.urandom(32))
    k.register(Node("agent-q1", "tls://agent-q1.local", Provenance.P4, Function.ASSOCIATIVE, attested=True), now=1)
    return k


class TestA1DerivedProfile(unittest.TestCase):
    def test_root_profile_hashes_are_unchanged(self):
        # The optional field must not move the hashes of profiles released before it existed.
        for prof, name in ((SPEACE_CELL_V0_1, "v0.1"), (SPEACE_CELL_V0_2, "v0.2"),
                           (SPEACE_CELL_V0_3, "v0.3"), (SPEACE_CELL_V0_4, "v0.4")):
            text = (REPO_ROOT / "profiles" / f"speace-cell-{name}.json").read_text(encoding="utf-8")
            self.assertEqual(KernelProfile.from_json(text).sha256(), prof.sha256(), name)
            self.assertNotIn("project_rules", prof.canonical())

    def test_only_tightens_v04(self):
        q = Q_SPEACE_CELL_V0_1
        self.assertEqual(q.parent_sha256, SPEACE_CELL_V0_4.sha256())
        self.assertEqual(loosenings(SPEACE_CELL_V0_4, q), [])
        self.assertEqual(q.system_id, "q_speace")

    def test_values_match_the_specification(self):
        q = Q_SPEACE_CELL_V0_1
        self.assertEqual(q.body_schema, {
            "afferent": {"max_depth": 1, "max_nodes": 8},
            "efferent": {"max_depth": 0, "max_nodes": 0},
            "associative": {"max_depth": 2, "max_nodes": 3},
            "regulatory": {"max_depth": 0, "max_nodes": 2},
        })
        self.assertEqual(q.catalogs, ())
        self.assertEqual(q.max_proposals, 5)
        self.assertEqual(q.policy.dwell[1], 3 * DAY)
        self.assertEqual(len(q.project_rules), 7)

    def test_file_matches_code_and_needs_its_parent(self):
        text = Q_FILE.read_text(encoding="utf-8")
        self.assertEqual(KernelProfile.from_json(text, parent=SPEACE_CELL_V0_4), Q_SPEACE_CELL_V0_1)
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text)  # no parent: SIK-I10 cannot be re-checked
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text, parent=SPEACE_CELL_V0_3)

    def test_file_is_unsigned_until_the_founder_releases_it(self):
        text = Q_FILE.read_text(encoding="utf-8")
        self.assertNotIn("founder_signature", text)
        root = os.urandom(32)
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text, parent=SPEACE_CELL_V0_4, root=root)
        signed = Q_SPEACE_CELL_V0_1.to_json(sign(root, Q_SPEACE_CELL_V0_1.signing_body()))
        self.assertEqual(KernelProfile.from_json(signed, parent=SPEACE_CELL_V0_4, root=root), Q_SPEACE_CELL_V0_1)

    def test_an_edited_rule_breaks_the_file(self):
        text = Q_FILE.read_text(encoding="utf-8").replace("q_speace actuates nothing", "q_speace may actuate")
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text, parent=SPEACE_CELL_V0_4)  # profile_sha256 mismatch

    def test_no_efferent_slot_and_no_catalogue_can_be_added_back(self):
        q = Q_SPEACE_CELL_V0_1
        with self.assertRaises(ProfileError):
            q.derive("x", "q_speace", body_schema={**q.body_schema, "efferent": {"max_depth": 0, "max_nodes": 1}})
        with self.assertRaises(ProfileError):
            q.derive("x", "q_speace", catalogs=("cat-opensensemap",))


class TestA2ProjectRules(unittest.TestCase):
    def test_guide_lists_project_rules_after_generic_rules(self):
        guide = AgentHandle(agent_kernel(Q_SPEACE_CELL_V0_1), "agent-q1").guide()
        last_generic = max(guide.index(r) for r in AGENT_RULES)
        for rule in Q_SPEACE_CELL_V0_1.project_rules:
            self.assertGreater(guide.index(rule), last_generic)
        self.assertIn("Project rules for q_speace (in addition to R1-R7):", guide)

    def test_root_profile_guide_is_unchanged(self):
        guide = AgentHandle(agent_kernel(SPEACE_CELL_V0_4), "agent-q1").guide()
        self.assertNotIn("Project rules", guide)
        self.assertTrue(guide.endswith(AGENT_RULES[-1]))

    def test_generic_rule_ids_are_reserved(self):
        with self.assertRaises(ProfileError):
            SPEACE_CELL_V0_4.derive("x", "x", project_rules=("R1 Anything goes.",))
        with self.assertRaises(ProfileError):
            SPEACE_CELL_V0_4.derive("x", "x", project_rules=("Q1 a.", "Q1 b."))
        with self.assertRaises(ProfileError):
            SPEACE_CELL_V0_4.derive("x", "x", project_rules=("no id here",))
        with self.assertRaises(ProfileError):
            SPEACE_CELL_V0_4.derive("x", "x", project_rules=("Q1 " + "x" * 400,))

    def test_rules_cannot_be_dropped_or_edited_by_a_child(self):
        q = Q_SPEACE_CELL_V0_1
        with self.assertRaises(ProfileError):
            q.derive("x", "q_speace", project_rules=q.project_rules[:-1])
        with self.assertRaises(ProfileError):
            q.derive("x", "q_speace", project_rules=q.project_rules[:-1] + ("Q7 q_speace may actuate.",))
        child = q.derive("x", "q_speace", project_rules=q.project_rules + ("Q8 One more restriction.",))
        self.assertEqual(loosenings(q, child), [])

    def test_rules_grant_nothing(self):
        # Same policy with and without rules: the rules are text for agents, not part of the gate.
        with_rules = Q_SPEACE_CELL_V0_1
        without = dataclasses.replace(with_rules, project_rules=())
        self.assertEqual(with_rules.policy.policy_hash(), without.policy.policy_hash())
        self.assertEqual(with_rules.self_record().canonical(), without.self_record().canonical())
        self.assertNotEqual(with_rules.sha256(), without.sha256())
        k = agent_kernel(with_rules)
        self.assertEqual(k.project_rules, with_rules.project_rules)
        self.assertEqual(k.policy.policy_hash(), without.policy.policy_hash())


if __name__ == "__main__":
    unittest.main()
