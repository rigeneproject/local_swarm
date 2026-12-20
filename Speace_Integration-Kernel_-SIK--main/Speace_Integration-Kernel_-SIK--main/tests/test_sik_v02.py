"""Probes for charter revision v0.2: fail-closed ledger (SIK-I7), anomaly window and reachable cells (§5),
runtime egress guard (§4.0, SIK-I0) and the optional Ed25519 root key (decision D8)."""

import json
import socket
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import (  # noqa: E402
    SPEACE_CELL_V0_1, SPEACE_CELL_V0_2, BeliefStore, Function, Kernel, KernelProfile, Node, NodeStatus,
    ProfileError, Provenance, SelfRecord, SIKError, TrustPolicy, sign,
)
from sik.crypto import HAVE_ED25519  # noqa: E402
from sik.policy import DAY  # noqa: E402
from transport.egress import EgressDenied, EgressGuard  # noqa: E402

ROOT_KEY = b"founder-root-key-for-tests-only"
EXP_N1_POLICY_HASH = "02a152f3ba9b2a312045c656ed8c878d4ee0b7e9203a2a8a2a62481d59449f6f"

# Effective minimum provenance per cell (charter §5, column "reachable from"), default policy.
EFFECTIVE = {
    ("afferent", 0): "P0", ("afferent", 1): "P1",
    ("efferent", 0): "P0", ("efferent", 1): "P3", ("efferent", 2): "P4",
    ("associative", 0): "P0", ("associative", 1): "P1", ("associative", 2): "P3", ("associative", 3): "P4",
    ("regulatory", 0): "P0", ("regulatory", 1): "P3", ("regulatory", 2): "P4",
}


def make_kernel(policy=None, ledger_path=None, root=ROOT_KEY):
    policy = policy or TrustPolicy()
    schema = {f.value: {"max_depth": 3, "max_nodes": 10} for f in Function}
    return Kernel(SelfRecord("q_speace", 1, schema, policy.policy_hash()), root, policy,
                  ledger_path=ledger_path, kernel_secret=b"k" * 32)


def owned(node_id, function=Function.AFFERENT):
    return Node(node_id, f"tls://{node_id}.local", Provenance.P4, function, attested=True)


class TestFailClosedLedger(unittest.TestCase):
    def test_admit_grants_nothing_when_the_ledger_cannot_record(self):
        with tempfile.TemporaryDirectory() as d:
            k = make_kernel(ledger_path=Path(d) / "ledger.jsonl")
            k.register(owned("s1"), 1)
            n_before = len(k.ledger)
            with mock.patch("sik.ledger.open", side_effect=OSError("disk full"), create=True):
                with self.assertRaises(SIKError):
                    k.admit("s1", Function.AFFERENT, 0, 2)
            node = k.registry.get("s1")
            self.assertEqual((node.depth, node.status), (-1, NodeStatus.CANDIDATE))
            self.assertEqual(len(k.ledger), n_before)
            self.assertEqual(k.replay_live_capabilities(), set())
            self.assertTrue(k.halted)
            with self.assertRaises(SIKError):  # halted: no further grants even once the disk is back
                k.admit("s1", Function.AFFERENT, 0, 3)

    def test_belief_delta_not_applied_when_the_ledger_cannot_record(self):
        k = make_kernel()
        k.add_belief_store(BeliefStore("world", "kv", kappa=1.0, initial={"a": 1}), 0)
        k.register(owned("w", Function.ASSOCIATIVE), 0)
        t = 0
        for d in range(4):
            t += k.policy.dwell.get(d, 0)
            k.registry.get("w").observed_function = Function.ASSOCIATIVE
            caps = k.admit("w", Function.ASSOCIATIVE, d, t)
        cap = next(c for c in caps if c.action == "update_belief")
        with mock.patch.object(k.ledger, "append", side_effect=OSError("io")):
            with self.assertRaises(SIKError):
                k.belief_update(cap, "world", {"b": 2}, t + 1)
        self.assertEqual(k.belief.stores["world"].view(), {"a": 1})
        self.assertEqual(k.belief.applied(), [])

    def test_mirror_and_memory_agree(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger.jsonl"
            k = make_kernel(ledger_path=path)
            k.register(owned("s1"), 1)
            k.admit("s1", Function.AFFERENT, 0, 2)
            on_disk = [json.loads(line)["entry_hash"] for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(on_disk, [e["entry_hash"] for e in k.ledger.entries()])


class TestTrustCalibration(unittest.TestCase):
    def test_default_policy_hash_is_the_preregistered_one(self):
        self.assertEqual(TrustPolicy().policy_hash(), EXP_N1_POLICY_HASH)
        self.assertNotEqual(SPEACE_CELL_V0_2.policy.policy_hash(), EXP_N1_POLICY_HASH)

    def test_every_cell_is_reachable_and_matches_the_charter_table(self):
        p = TrustPolicy()
        got = {(f.value, d): p.effective_min_provenance(f, d).name for (f, d) in p.matrix}
        self.assertEqual(got, EFFECTIVE)

    def test_anomalies_expire_with_a_window(self):
        policy = TrustPolicy(anomaly_window=30 * DAY)
        k = make_kernel(policy)
        k.register(owned("s1"), 0)
        k.record_anomaly("s1", "spike", 10)
        node = k.registry.get("s1")
        self.assertAlmostEqual(policy.trust(node, 11), 0.45)
        self.assertAlmostEqual(policy.trust(node, 10 + 30 * DAY + 1), 0.9)
        self.assertAlmostEqual(TrustPolicy().trust(node, 10 + 365 * DAY), 0.45)  # v0.1 default: forever

    def test_v02_root_profile_is_not_a_derivation_of_v01(self):
        self.assertIsNone(SPEACE_CELL_V0_2.parent_sha256)
        with self.assertRaises(ProfileError):  # a finite window is a loosening of "forever"
            SPEACE_CELL_V0_1.derive("x", "x", policy=SPEACE_CELL_V0_2.policy)
        text = (REPO_ROOT / "profiles" / "speace-cell-v0.2.json").read_text(encoding="utf-8")
        self.assertEqual(KernelProfile.from_json(text).sha256(), SPEACE_CELL_V0_2.sha256())


class TestEgressGuard(unittest.TestCase):
    def setUp(self):
        self.k = make_kernel()
        self.k.register(Node("local", "https://localhost:9", Provenance.P4, Function.AFFERENT, attested=True), 0)
        self.k.register(Node("gone", "https://gone.example:443", Provenance.P4, Function.AFFERENT, attested=True), 0)
        self.k.revoke("gone", "test", 1)

    def test_unregistered_names_are_not_even_resolved(self):
        log = []
        with EgressGuard(self.k.registry, log):
            with self.assertRaises(EgressDenied):
                socket.getaddrinfo("unregistered.example", 443)
            with self.assertRaises(EgressDenied):
                socket.getaddrinfo("gone.example", 443)  # revoked endpoint
            with self.assertRaises(OSError):  # urllib wraps the refusal; no lookup happens
                urllib.request.urlopen("https://shodan.example/", timeout=2)
        self.assertTrue(all("denied" in e for e in log))
        self.assertEqual(len(log), 3)

    def test_raw_ip_connect_is_refused_before_any_packet(self):
        with EgressGuard(self.k.registry):
            with self.assertRaises(EgressDenied):
                socket.create_connection(("203.0.113.9", 1883), timeout=1)

    def test_registered_endpoint_passes_the_guard(self):
        log = []
        with EgressGuard(self.k.registry, log):
            try:
                socket.create_connection(("localhost", 9), timeout=1).close()
            except EgressDenied:
                self.fail("registered endpoint refused by the guard")
            except OSError:
                pass  # nothing listens on port 9; the guard let the attempt through
        self.assertTrue(any("connect" in e for e in log))

    def test_guard_is_inert_after_exit(self):
        with EgressGuard(self.k.registry):
            pass
        self.assertIs(socket.getaddrinfo.__module__, "socket")


@unittest.skipUnless(HAVE_ED25519, "optional dependency `cryptography` not installed")
class TestEd25519Root(unittest.TestCase):
    def test_public_key_verifies_but_cannot_sign(self):
        from sik.crypto import Ed25519Root, ed25519_keypair, ed25519_sign
        priv, pub = ed25519_keypair()
        policy = TrustPolicy()
        k = make_kernel(policy, root=Ed25519Root(pub))
        nxt = SelfRecord("q_speace", 2, k.self_record.body_schema, policy.policy_hash())
        with self.assertRaises(SIKError):  # holding the public key (or guessing HMAC) is not enough
            k.release_self(nxt, sign(pub, nxt.canonical()), 1)
        k.release_self(nxt, ed25519_sign(priv, nxt.canonical()), 2)
        self.assertEqual(k.self_record.version, 2)
        self.assertTrue(k.verify_founder({"adopt": "x"}, ed25519_sign(priv, {"adopt": "x"})))
        self.assertFalse(k.verify_founder({"adopt": "y"}, ed25519_sign(priv, {"adopt": "x"})))


if __name__ == "__main__":
    unittest.main()
