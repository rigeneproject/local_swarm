"""Probes for the fixes from the speace-auditor report of 2026-12-07 (reports/audit/2026-12-07.md).

Each test names the finding (F*) or surviving mutant (M*) it closes, and fails if that defect returns.
Network tests use loopback and reserved documentation addresses only.
"""

import dataclasses
import socket
import sys
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import (  # noqa: E402
    SPEACE_CELL_V0_1, SPEACE_CELL_V0_2, BeliefStore, CatalogSpec, Function, Kernel, KernelProfile, Node,
    NodeStatus, ProfileError, Provenance, RegistryError, SelfRecord, SIKError, TrustPolicy, sign,
)
from sik.discovery import screen  # noqa: E402
from sik.policy import DAY, Cell  # noqa: E402
from transport import LoopbackBroker  # noqa: E402
from transport.egress import EgressDenied, EgressGuard  # noqa: E402
from transport.http_catalog import _SameEndpointRedirects  # noqa: E402
from transport.mqtt_min import MqttClient  # noqa: E402

ROOT_KEY = b"founder-root-key-for-tests-only"
FAIL = mock.patch("sik.ledger.Ledger.append", side_effect=OSError("disk full"))


def kernel(**kw):
    policy = TrustPolicy()
    schema = {f.value: {"max_depth": 3, "max_nodes": 10} for f in Function}
    return Kernel(SelfRecord("q_speace", 1, schema, policy.policy_hash()), ROOT_KEY, policy, kernel_secret=b"k" * 32, **kw)


def owned(node_id, function=Function.AFFERENT, endpoint=None):
    return Node(node_id, endpoint or f"tls://{node_id}.local", Provenance.P4, function, attested=True)


def climb(k, node_id, function, to_depth, t=0):
    caps = {}
    for d in range(k.registry.get(node_id).depth + 1, to_depth + 1):
        t += k.policy.dwell.get(d, 0)
        k.registry.get(node_id).observed_function = function
        caps[d] = k.admit(node_id, function, d, t)
    return caps, t


def cap(caps, action):
    return next(c for group in caps.values() for c in group if c.action == action)


def held_delta(k):
    """A belief writer at d3 proposes a change above kappa, so it waits for governance."""
    k.add_belief_store(BeliefStore("world", "kv", kappa=0.0, initial={"a": 1}), 0)
    k.register(owned("w", Function.ASSOCIATIVE), 0)
    caps, t = climb(k, "w", Function.ASSOCIATIVE, 3)
    status, delta_id, _ = k.belief_update(cap(caps, "update_belief"), "world", {"b": 2}, t + 1)
    assert status == "pending_governance"
    return delta_id, t + 2


class TestF3ApprovalReplay(unittest.TestCase):
    def test_signature_approves_this_change_in_this_kernel_only(self):
        k1, k2 = kernel(), kernel()
        d1, t1 = held_delta(k1)
        d2, t2 = held_delta(k2)
        self.assertEqual(d1, d2)  # same id in both kernels: the replay the audit found
        sig = sign(ROOT_KEY, k1.approval_body(d1))
        with self.assertRaises(SIKError):
            k2.governance_approve(d2, sig, t2)
        self.assertEqual(k2.belief.stores["world"].view(), {"a": 1})
        k1.governance_approve(d1, sig, t1)
        self.assertEqual(k1.belief.stores["world"].view(), {"a": 1, "b": 2})

    def test_old_unbound_signature_is_refused_and_logged(self):
        k = kernel()
        d, t = held_delta(k)
        with self.assertRaises(SIKError):
            k.governance_approve(d, sign(ROOT_KEY, {"approve": d}), t)
        self.assertEqual(k.ledger.entries("governance_refused")[-1]["payload"]["delta_id"], d)

    def test_unknown_delta_refusal_is_logged(self):  # F13
        k = kernel()
        with self.assertRaises(SIKError):
            k.governance_approve("delta-999999", "00", 1)
        self.assertTrue(k.ledger.entries("governance_refused"))


class TestF2BeliefStoreRegistration(unittest.TestCase):
    def test_store_not_registered_when_ledger_fails(self):
        k = kernel()
        with FAIL, self.assertRaises(SIKError):
            k.add_belief_store(BeliefStore("mem", "kv", 1.0, {"a": 1}), 1)
        self.assertNotIn("mem", k.belief.stores)

    def test_store_names_are_never_reused(self):
        k = kernel()
        k.add_belief_store(BeliefStore("mem", "kv", 1.0, {"a": 1}), 1)
        with self.assertRaises(SIKError):
            k.add_belief_store(BeliefStore("mem", "kv", 1.0, {"a": 999}), 2)
        self.assertEqual(k.belief.stores["mem"].view(), {"a": 1})


class TestF1F7GrantsNeedARecord(unittest.TestCase):
    """Every grant path: with the ledger failing, nothing takes effect (kills M01-M05)."""

    def test_admit_leaves_no_live_capability(self):  # M05
        k = kernel()
        k.register(owned("s"), 0)
        with FAIL, self.assertRaises(SIKError):
            k.admit("s", Function.AFFERENT, 0, 1)
        self.assertEqual(k._caps, {})

    def setUp(self):
        self.k = kernel()
        self.k.register(owned("s"), 0)
        self.caps, self.t = climb(self.k, "s", Function.AFFERENT, 1)
        self.k.register(owned("a", Function.ASSOCIATIVE), 0)
        self.acaps, self.ta = climb(self.k, "a", Function.ASSOCIATIVE, 2)

    def test_perception_write(self):  # M01
        with FAIL, self.assertRaises(SIKError):
            self.k.write_perception(cap(self.caps, "write_perception_buffer"), {"x": 1}, self.t + 1)
        self.assertEqual(self.k.perception_buffer, [])

    def test_proposal(self):  # M02
        with FAIL, self.assertRaises(SIKError):
            self.k.propose_to_cognition(cap(self.acaps, "propose_to_cognition"), {"x": 1}, self.ta + 1)
        self.assertEqual(self.k.proposals, [])

    def test_self_release(self):  # M03
        rec = self.k.self_record
        nxt = SelfRecord(rec.system_id, rec.version + 1, rec.body_schema, rec.policy_hash)
        with FAIL, self.assertRaises(SIKError):
            self.k.release_self(nxt, sign(ROOT_KEY, nxt.canonical()), 5)
        self.assertEqual(self.k.self_record.version, rec.version)

    def test_governance_approval(self):  # M04
        k = kernel()
        d, t = held_delta(k)
        sig = sign(ROOT_KEY, k.approval_body(d))
        with FAIL, self.assertRaises(SIKError):
            k.governance_approve(d, sig, t)
        self.assertEqual(k.belief.stores["world"].view(), {"a": 1})


class TestF10DepthAndHalt(unittest.TestCase):
    def test_anomaly_at_current_depth_blocks_promotion(self):  # M13
        k = kernel()
        k.register(owned("s", Function.ASSOCIATIVE), 0)
        _, t = climb(k, "s", Function.ASSOCIATIVE, 1)
        node = k.registry.get("s")
        node.anomalies_at_depth = 1  # anomaly seen at d1, trust still above threshold
        node.observed_function = Function.ASSOCIATIVE
        with self.assertRaises(SIKError) as e:
            k.admit("s", Function.ASSOCIATIVE, 2, t + 8 * DAY)
        self.assertIn("anomalies at current depth", str(e.exception))

    def test_halt_disables_depth_one_capabilities(self):  # M15
        k = kernel()
        k.register(owned("s"), 0)
        caps, t = climb(k, "s", Function.AFFERENT, 1)
        k.halted = True
        self.assertFalse(k.authorize(cap(caps, "write_perception_buffer"), "write_perception_buffer", "perception_buffer", t + 1))

    def test_halt_blocks_register_and_ingest(self):  # F14
        k = kernel()
        k.register(owned("s"), 0)
        k.admit("s", Function.AFFERENT, 0, 1)
        k.halted = True
        with self.assertRaises(SIKError):
            k.register(owned("t"), 2)
        with self.assertRaises(SIKError):
            k.ingest("s", {"x": 1}, 2)

    def test_revoke_drops_proposals(self):  # M19
        k = kernel()
        k.register(owned("a", Function.ASSOCIATIVE), 0)
        caps, t = climb(k, "a", Function.ASSOCIATIVE, 2)
        k.propose_to_cognition(cap(caps, "propose_to_cognition"), {"x": 1}, t + 1)
        k.revoke("a", "test", t + 2)
        self.assertEqual(k.proposals, [])

    def test_revoked_endpoints_are_refused(self):  # M18
        k = kernel()
        k.register(owned("h", endpoint="https://h.example"), 0)
        k.revoke("h", "test", 1)
        with self.assertRaises(RegistryError):
            k.registry.check_endpoint("https://h.example")
        with self.assertRaises(RegistryError):
            k.registry.check_url("https://h.example/x")


class TestF8Profiles(unittest.TestCase):
    def test_remaining_loosenings_are_refused(self):  # M09-M11, omitted keys
        p = SPEACE_CELL_V0_1.policy
        dwell = dict(p.dwell)
        dwell.pop(1)
        trust = dict(p.base_trust)
        trust.pop(Provenance.P0)
        cases = {
            "unattested_factor": dict(policy=dataclasses.replace(p, unattested_factor=0.95)),
            "anomaly_decay": dict(policy=dataclasses.replace(p, anomaly_decay=0.9)),
            "max_proposals": dict(max_proposals=SPEACE_CELL_V0_1.max_proposals + 1),
            "dwell omitted": dict(policy=dataclasses.replace(p, dwell=dwell)),
            "base_trust omitted": dict(policy=dataclasses.replace(p, base_trust=trust)),
        }
        for name, change in cases.items():
            with self.subTest(name), self.assertRaises(ProfileError):
                SPEACE_CELL_V0_1.derive("x", "x", **change)

    def test_edited_and_rehashed_derived_profile_does_not_load(self):
        child = SPEACE_CELL_V0_1.derive("q", "q_speace", max_proposals=5)
        loose = dataclasses.replace(child, body_schema={**child.body_schema, "efferent": {"max_depth": 2, "max_nodes": 4}})
        text = loose.to_json()  # hash recomputed over the edited content
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text)  # no parent given
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text, parent=SPEACE_CELL_V0_1)  # parent given: loosening found
        self.assertEqual(KernelProfile.from_json(child.to_json(), parent=SPEACE_CELL_V0_1).sha256(), child.sha256())

    def test_founder_signature_checked_when_root_given(self):
        good = SPEACE_CELL_V0_2.to_json(sign(ROOT_KEY, SPEACE_CELL_V0_2.signing_body()))
        self.assertEqual(KernelProfile.from_json(good, root=ROOT_KEY).sha256(), SPEACE_CELL_V0_2.sha256())
        for text in (SPEACE_CELL_V0_2.to_json(), SPEACE_CELL_V0_2.to_json(sign(b"other", SPEACE_CELL_V0_2.signing_body()))):
            with self.assertRaises(ProfileError):
                KernelProfile.from_json(text, root=ROOT_KEY)


class TestF9Screen(unittest.TestCase):
    SPEC = CatalogSpec("cat", "https://tdd.example", "op", "l", "https://tdd.example/l", "wot_directory", ("/t",))

    def cand(self, endpoint):
        return {"raw": {}, "endpoint": endpoint, "provenance": "P1", "licence": {"url": "https://x.example/l"}}

    def test_local_and_numeric_hosts_rejected(self):  # M21
        for host in ("printer.localhost", "2130706433", "0x7f000001", "0177.0.0.1", "router.home.arpa",
                     "10.0.0.1.nip.io", "nas.local", "intranet", "localhost."):
            with self.subTest(host):
                self.assertIsNotNone(screen(self.cand(f"https://{host}/td"), self.SPEC))
        self.assertIsNone(screen(self.cand("https://things.example/t1"), self.SPEC))


class TestF6Redirects(unittest.TestCase):
    def test_redirect_must_stay_on_the_same_node(self):  # M08
        k = kernel()
        k.register(owned("cat", endpoint="https://cat.example"), 0)
        k.register(owned("dev", endpoint="https://device.example"), 0)
        handler = _SameEndpointRedirects(k.registry, "cat")
        req = urllib.request.Request("https://cat.example/a")
        self.assertIsNotNone(handler.redirect_request(req, None, 302, "Found", {}, "https://cat.example/b"))
        for target in ("https://device.example/actuate", "https://elsewhere.example/"):
            with self.subTest(target), self.assertRaises(RegistryError):
                handler.redirect_request(req, None, 302, "Found", {}, target)


class TestFetcherUsesTheRedirectGuard(unittest.TestCase):
    def test_opener_is_built_with_the_same_node_handler(self):  # M08
        from transport import CatalogFetcher
        k = kernel()
        k.register(owned("cat", endpoint="https://cat.example"), 0)
        with mock.patch("urllib.request.build_opener", side_effect=RuntimeError("stop")) as build:
            with self.assertRaises(RuntimeError):
                CatalogFetcher(k.registry, min_interval_s=0).get_json("https://cat.example/x")
        handlers = build.call_args.args
        self.assertTrue(any(isinstance(h, _SameEndpointRedirects) and h._node_id == "cat" for h in handlers))


class TestStagedDeltaDiscarded(unittest.TestCase):
    def test_failed_record_leaves_nothing_staged(self):  # M25
        k = kernel()
        k.add_belief_store(BeliefStore("world", "kv", kappa=1.0, initial={"a": 1}), 0)
        k.register(owned("w", Function.ASSOCIATIVE), 0)
        caps, t = climb(k, "w", Function.ASSOCIATIVE, 3)
        with FAIL, self.assertRaises(SIKError):
            k.belief_update(cap(caps, "update_belief"), "world", {"b": 2}, t + 1)
        self.assertEqual(k.belief._staged, {})


class TestF4F5EgressAndTransports(unittest.TestCase):
    def setUp(self):
        self.k = kernel()
        self.k.register(owned("loc", endpoint="https://localhost:9"), 0)

    def test_name_and_reverse_lookups_refused(self):  # F4
        with EgressGuard(self.k.registry):
            with self.assertRaises(EgressDenied):
                socket.gethostbyname("unregistered.example")
            with self.assertRaises(EgressDenied):
                socket.gethostbyaddr("127.0.0.1")

    def test_udp_to_unresolved_address_refused(self):  # F4
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            with EgressGuard(self.k.registry):
                with self.assertRaises(EgressDenied):
                    s.sendto(b"x", ("192.0.2.1", 9))
        finally:
            s.close()

    def test_revocation_takes_effect_on_the_next_connect(self):  # F5
        with EgressGuard(self.k.registry):
            family, _, _, _, addr = socket.getaddrinfo("localhost", 9, type=socket.SOCK_STREAM)[0]
            self.k.revoke("loc", "test", 1)
            s = socket.socket(family, socket.SOCK_STREAM)
            try:  # connect to the already-resolved address directly: no new lookup to stop it
                with self.assertRaises(EgressDenied):
                    s.connect(addr)
            finally:
                s.close()

    def test_open_transport_stops_after_revocation(self):  # F5
        k = kernel()
        k.register(owned("b", endpoint="mqtts://broker.example:8883"), 0)
        b = LoopbackBroker(k.registry, "mqtts://broker.example:8883")
        b.connect()
        b.subscribe("t/#")
        k.revoke("b", "terms changed", 1)
        for op in (lambda: b.publish("t/x", b"1"), lambda: b.receive(0.1)):
            with self.assertRaises(RegistryError):
                op()

    def test_plain_mqtt_only_on_loopback(self):  # F11
        k = kernel()
        k.register(owned("p", endpoint="mqtt://broker.example:1883"), 0)
        with self.assertRaises(ValueError):
            MqttClient(k.registry, "mqtt://broker.example:1883", "c").connect()


if __name__ == "__main__":
    unittest.main()
