import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from sik.crypto import HAVE_ED25519, Ed25519Root, ed25519_keypair, ed25519_sign
from spece_macro import SwarmEnvelope, SwarmMessageKind
from spece_macro.phase45 import (
    EvolutionRelease, PersistentReplayGuard, QuarantineInbox, SignedSwarmEnvelope,
    Treaty, TreatyRegistry, swarm_signing_body, verify_evolution_release,
    verify_swarm_message,
)

H = "a" * 64


def message(scope=("proposal:announce",)):
    return SwarmEnvelope("msg-1", SwarmMessageKind.ANNOUNCE, "cell-a", "cell-b",
                         "treaty-1", scope, H, "nonce-1", 100, 200, "ed25519")


class Phase45Tests(unittest.TestCase):
    def test_persistent_replay_guard_survives_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "replay.jsonl"
            self.assertTrue(PersistentReplayGuard(path).check_and_record(message()).ok)
            self.assertFalse(PersistentReplayGuard(path).check_and_record(
                replace(message(), message_id="msg-2")).ok)

    def test_treaty_scope_allowlist(self):
        registry = TreatyRegistry()
        with self.assertRaises(ValueError):
            registry.register(Treaty("treaty-1", "cell-a", "operator",
                                     ("device:actuate",), 200), object())

    @unittest.skipUnless(HAVE_ED25519, "cryptography not installed")
    def test_signed_peer_message_quarantined_as_proposal_only(self):
        private, public = ed25519_keypair()
        registry = TreatyRegistry()
        registry.register(Treaty("treaty-1", "cell-a", "operator",
                                 ("proposal:announce",), 200), Ed25519Root(public))
        signed = SignedSwarmEnvelope(message(), ed25519_sign(private, swarm_signing_body(message())))
        self.assertTrue(verify_swarm_message(signed, registry, now=150).ok)
        with tempfile.TemporaryDirectory() as tmp:
            inbox = QuarantineInbox(PersistentReplayGuard(Path(tmp) / "replay.jsonl"))
            result = inbox.accept(signed, registry, now=150)
            self.assertTrue(result.ok)
            self.assertFalse(result.authorises_execution)
            self.assertFalse(inbox.accept(signed, registry, now=150).ok)

    @unittest.skipUnless(HAVE_ED25519, "cryptography not installed")
    def test_evolution_release_requires_founder_signature_and_rollback(self):
        private, public = ed25519_keypair()
        release = EvolutionRelease("rel-1", H, "b" * 64, H, "PR #30", "auditor",
                                   "canary-profile", "baseline:fixture", "founder")
        signed = replace(release, signature=ed25519_sign(private, release.signing_body()))
        self.assertTrue(verify_evolution_release(
            signed, root=Ed25519Root(public), expected_key_id="founder").ok)
        bad = replace(signed, rollback_manifest_digest="c" * 64)
        self.assertFalse(verify_evolution_release(
            bad, root=Ed25519Root(public), expected_key_id="founder").ok)
        for changed in (replace(release, new_manifest_digest=H),
                        replace(release, auditor_id="founder"),
                        replace(release, new_manifest_digest="z" * 64)):
            signed_changed = replace(changed, signature=ed25519_sign(private, changed.signing_body()))
            self.assertFalse(verify_evolution_release(
                signed_changed, root=Ed25519Root(public), expected_key_id="founder").ok)
        registry = TreatyRegistry()
        registry.register(Treaty("treaty-1", "cell-a", "operator",
                                 ("proposal:announce",), 200), Ed25519Root(public))
        _, other_public = ed25519_keypair()
        with self.assertRaises(ValueError):
            registry.register(Treaty("treaty-2", "cell-a", "operator",
                                     ("proposal:announce",), 200), Ed25519Root(other_public))


if __name__ == "__main__":
    unittest.main()
