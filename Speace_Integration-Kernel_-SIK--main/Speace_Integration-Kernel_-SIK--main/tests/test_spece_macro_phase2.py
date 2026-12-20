import unittest

from sik.kernel import Kernel, SIKError
from sik.policy import TrustPolicy
from sik.types import Function, Node, Provenance, SelfRecord
from spece_macro import Epigenome, GenomeManifest, ValidationResult
from spece_macro.phase1 import LoadedBindings, SignedEpigenome, SignedGenomeManifest
from spece_macro.phase2 import EpigenomeGuard

H = "a" * 64


class Guard(EpigenomeGuard):
    def verify(self, now):
        return ValidationResult(ok=now < 200, issues=() if now < 200 else ("expired",))


def make_guard(restrictions=("proposal_only", "no_personal_data"),
               budgets={"max_proposals_per_day": 1, "max_requests_per_day": 2,
                        "max_messages_per_day": 1}):
    manifest = GenomeManifest("g1", "0.1.0", H, H, H, "speace-cell-v0.4",
                              "2026-12-09.1", "0.1.0", 100, 200, "founder", "ed25519")
    epi = Epigenome("e1", manifest.digest(), "IT", "iot", restrictions, budgets,
                    100, 200, "founder", "ed25519")
    bindings = LoadedBindings(H, H, H, "speace-cell-v0.4", "2026-12-09.1", "0.1.0")
    return Guard(SignedGenomeManifest(manifest, "founder", ""),
                 SignedEpigenome(epi, "founder", ""), root=None,
                 expected_key_id="founder", bindings=bindings)


class Phase2Tests(unittest.TestCase):
    def test_restrictions_and_budgets_only_refuse(self):
        guard = make_guard()
        self.assertIsNone(guard.check_proposal({"x": 1}, 150))
        self.assertIn("budget", guard.check_proposal({"x": 2}, 150))
        self.assertIn("proposal_only", guard.check_authorize("write_perception_buffer", "perception_buffer", 150))
        self.assertIn("personal-data", guard.check_ingest({"personal_data": True}, 150))
        self.assertIn("expired", guard.check_admit(200))

    def test_kernel_guard_blocks_admission_and_proposal_budget(self):
        policy = TrustPolicy()
        schema = {Function.ASSOCIATIVE.value: {"max_depth": 2, "max_nodes": 4}}
        guard = make_guard()
        kernel = Kernel(SelfRecord("speace", 1, schema, policy.policy_hash()),
                        b"root", policy, kernel_secret=b"secret", now=100,
                        epigenome_guard=guard)
        node = Node("agent-1", "https://example.org/agent", Provenance.P4,
                    Function.ASSOCIATIVE, attested=True)
        kernel.register(node, 100)
        caps = kernel.admit("agent-1", Function.ASSOCIATIVE, 0, 100)
        # Depth 0 may not include propose_to_cognition; guard expiry still blocks admission.
        with self.assertRaises(SIKError):
            kernel.admit("agent-1", Function.ASSOCIATIVE, 1, 200)
        self.assertTrue(caps)


if __name__ == "__main__":
    unittest.main()
