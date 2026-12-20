"""Probes for charter §14: ecosystem map, catalogue-only discovery (SIK-I9), kernel profiles (SIK-I10)
and the agent handle (SIK-I11). Each test fails if the property it names is broken."""

import dataclasses
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import (  # noqa: E402
    SPEACE_CELL_V0_1, AgentHandle, CatalogSpec, DiscoveryBot, Function, KernelProfile, Node, NodeStatus,
    ProfileError, Provenance, RegistryError, SIKError, build_map, sign, to_mermaid,
)
from sik.agent import AGENT_RULES, AGENT_SURFACE  # noqa: E402
from sik.policy import DAY, Cell  # noqa: E402
from sik.profile import loosenings  # noqa: E402
from sik.types import NOT_ADMITTED  # noqa: E402
from transport import CatalogFetcher  # noqa: E402

ROOT_KEY = b"founder-root-key-for-tests-only"
SNAP = "cd" * 32

OSM = CatalogSpec("cat-osm", "https://api.osm.example", "test operator", "PDDL-1.0", "https://osm.example/terms",
                  "opensensemap", ("/boxes?bbox=1,2,3,4",))
WOT = CatalogSpec("cat-wot", "https://tdd.example", "test directory", "per-thing", "https://tdd.example/terms",
                  "wot_directory", ("/things",), data_classes=("wot",))

OSM_DATA = [
    {"_id": "b1", "name": "roof station", "exposure": "outdoor"},
    {"_id": "b2", "name": "living room", "exposure": "indoor"},
    {"_id": "b3", "name": "leaky", "exposure": "outdoor", "mqtt": {"url": "mqtt://x", "password": "admin"}},
    {"_id": "b4", "name": "roof station 2", "exposure": "outdoor"},
    {"name": "no id"},
]
WOT_DATA = [
    {"id": "urn:t1", "title": "weather", "base": "https://things.example/t1",
     "links": [{"rel": "license", "href": "https://things.example/licence", "title": "CC-BY-4.0"}],
     "properties": {"temperature": {}}},
    {"id": "urn:t2", "title": "no licence", "base": "https://things.example/t2", "properties": {}},
    {"id": "urn:t3", "title": "raw ip", "base": "https://203.0.113.7/t3",
     "links": [{"rel": "license", "href": "https://x.example/l"}]},
    {"id": "urn:t4", "title": "plain http", "base": "http://things.example/t4",
     "links": [{"rel": "license", "href": "https://x.example/l"}]},
    {"id": "urn:t5", "title": "cam", "base": "https://things.example/t5",
     "links": [{"rel": "license", "href": "https://x.example/l"}], "properties": {"camera": {}}},
]


def make_kernel():
    k = SPEACE_CELL_V0_1.build_kernel(ROOT_KEY, kernel_secret=b"k" * 32)
    for spec in (OSM, WOT):
        k.register(spec.node(SNAP, "2026-12-07"), 1)
    return k


def make_bot(k, catalogs=(OSM, WOT)):
    calls = []

    def fetch(url):
        k.registry.check_url(url)
        calls.append(url)
        return {"https://api.osm.example/boxes?bbox=1,2,3,4": OSM_DATA, "https://tdd.example/things": WOT_DATA}[url]

    return DiscoveryBot(k, fetch, {c.catalog_id: c for c in catalogs}), calls


class TestEcosystemMap(unittest.TestCase):
    def test_map_is_derived_and_hash_tracks_registry(self):
        k = make_kernel()
        m1 = build_map(k)
        m1["nodes"].append({"node_id": "forged"})  # editing a snapshot changes nothing in the kernel
        self.assertEqual(build_map(k)["map_sha256"], build_map(k)["map_sha256"])
        self.assertNotIn("forged", [n["node_id"] for n in build_map(k)["nodes"]])
        before = build_map(k)["map_sha256"]
        k.register(Node("own-1", "tls://own-1.local", Provenance.P4, Function.ASSOCIATIVE, attested=True), 2)
        self.assertNotEqual(build_map(k)["map_sha256"], before)

    def test_gaps_and_edges(self):
        k = make_kernel()
        k.admit("cat-osm", Function.AFFERENT, 0, 2)
        m = build_map(k)
        self.assertEqual(m["functions"]["afferent"]["active"], 1)
        self.assertIn("associative", m["gaps"]["functions_without_members"])
        self.assertNotIn("afferent", m["gaps"]["functions_without_members"])
        self.assertIn("cat_osm", to_mermaid(m))


class TestSIKI9Discovery(unittest.TestCase):
    def test_run_changes_no_registry_state_and_screens_entries(self):
        k = make_kernel()
        bot, calls = make_bot(k)
        before = [n.record() for n in k.registry.nodes()]
        summary = bot.run(10)
        self.assertEqual([n.record() for n in k.registry.nodes()], before)
        self.assertEqual(sorted(calls), ["https://api.osm.example/boxes?bbox=1,2,3,4", "https://tdd.example/things"])
        ids = set(bot.pending)
        self.assertEqual(ids, {"cat-osm:b1", "cat-osm:b2", "cat-osm:b4", "cat-wot:urn:t1", "cat-wot:urn:t5"})
        reasons = " | ".join(summary["rejected"])
        for fragment in ("credentials", "licence", "bare IP", "unencrypted"):
            self.assertIn(fragment, reasons)
        self.assertTrue(k.ledger.entries("discovery_run"))
        self.assertTrue(k.audit(11)["ok"])

    def test_personal_data_flagged_and_ranked_down(self):
        k = make_kernel()
        bot, _ = make_bot(k)
        bot.run(10)
        self.assertTrue(bot.pending["cat-osm:b2"]["personal_data"])
        self.assertTrue(bot.pending["cat-wot:urn:t5"]["personal_data"])
        order = list(bot.pending)
        self.assertLess(order.index("cat-osm:b1"), order.index("cat-osm:b2"))

    def test_unregistered_or_revoked_catalogue_is_never_fetched(self):
        k = SPEACE_CELL_V0_1.build_kernel(ROOT_KEY, kernel_secret=b"k" * 32)
        k.register(OSM.node(SNAP, "2026-12-07"), 1)
        k.register(WOT.node(SNAP, "2026-12-07"), 1)
        k.revoke("cat-wot", "test", 2)
        unregistered = dataclasses.replace(OSM, catalog_id="cat-other", endpoint="https://other.example")
        bot, calls = make_bot(k, (OSM, WOT, unregistered))
        summary = bot.run(3)
        self.assertEqual(calls, ["https://api.osm.example/boxes?bbox=1,2,3,4"])
        self.assertEqual(set(summary["skipped_catalogs"]), {"cat-wot", "cat-other"})

    def test_adoption_needs_founder_signature_and_stays_behind_the_gate(self):
        k = make_kernel()
        bot, _ = make_bot(k)
        bot.run(10)
        n_before = len(k.registry.nodes())
        with self.assertRaises(PermissionError):
            bot.adopt("cat-osm:b1", sign(b"not-the-root", bot.adoption_body("cat-osm:b1")), 11)
        self.assertEqual(len(k.registry.nodes()), n_before)
        node = bot.adopt("cat-osm:b1", sign(ROOT_KEY, bot.adoption_body("cat-osm:b1")), 12)
        self.assertEqual((node.provenance, node.via, node.depth), (Provenance.P0, "cat-osm", NOT_ADMITTED))
        k.admit("cat-osm:b1", Function.AFFERENT, 0, 13)
        node.observed_function = Function.AFFERENT
        with self.assertRaises(SIKError):
            k.admit("cat-osm:b1", Function.AFFERENT, 1, 13 + 2 * DAY)  # P0 stays at depth 0
        k.revoke("cat-osm", "catalogue withdrew openness", 14 + 2 * DAY)
        self.assertEqual(node.status, NodeStatus.REVOKED)  # cascades through `via`

    def test_thing_with_own_licence_needs_licence_snapshot(self):
        k = make_kernel()
        bot, _ = make_bot(k)
        bot.run(10)
        with self.assertRaises(RegistryError):  # signed, but without the licence snapshot a P1 entry is refused
            bot.adopt("cat-wot:urn:t1", sign(ROOT_KEY, bot.adoption_body("cat-wot:urn:t1")), 11)
        with self.assertRaises(PermissionError):  # the snapshot hash is part of what the founder signs
            bot.adopt("cat-wot:urn:t1", sign(ROOT_KEY, bot.adoption_body("cat-wot:urn:t1")), 12,
                      licence_snapshot_sha256=SNAP, retrieved="2026-12-07")
        node = bot.adopt("cat-wot:urn:t1", sign(ROOT_KEY, bot.adoption_body("cat-wot:urn:t1", SNAP)), 12,
                         licence_snapshot_sha256=SNAP, retrieved="2026-12-07")
        self.assertEqual(node.provenance, Provenance.P1)

    def test_check_url_respects_endpoint_boundary(self):
        k = make_kernel()
        self.assertEqual(k.registry.check_url("https://api.osm.example/boxes/1").node_id, "cat-osm")
        for bad in ("https://api.osm.example.evil.net/x", "https://api.osm.examplex/", "https://elsewhere.example/"):
            with self.assertRaises(RegistryError):
                k.registry.check_url(bad)

    def test_fetcher_checks_registry_before_opening_a_connection(self):
        k = make_kernel()
        with mock.patch("urllib.request.build_opener") as opener:
            with self.assertRaises(RegistryError):
                CatalogFetcher(k.registry).get_json("https://shodan.example/search?q=webcam")
            opener.assert_not_called()

    def test_note_cannot_forge_gate_entries(self):
        k = make_kernel()
        for kind in ("admit", "cap_revoke", "register", "self_release"):
            with self.assertRaises(SIKError):
                k.note(kind, {}, 5)


class TestSIKI10Profiles(unittest.TestCase):
    def test_tightening_variant_is_accepted_and_linked(self):
        stricter = dict(SPEACE_CELL_V0_1.policy.matrix)
        stricter[(Function.AFFERENT, 1)] = Cell(0.5, stricter[(Function.AFFERENT, 1)].min_provenance,
                                               stricter[(Function.AFFERENT, 1)].actions)
        policy = dataclasses.replace(SPEACE_CELL_V0_1.policy, matrix=stricter)
        q = SPEACE_CELL_V0_1.derive("q_speace-cell-v0.1", "q_speace", policy=policy,
                                    catalogs=("cat-opensensemap",), max_proposals=5)
        self.assertEqual(q.parent_sha256, SPEACE_CELL_V0_1.sha256())
        k = q.build_kernel(ROOT_KEY)
        self.assertEqual(k.self_record.system_id, "q_speace")
        self.assertEqual(k.ledger.entries("discovery_profile")[0]["payload"]["parent_sha256"], SPEACE_CELL_V0_1.sha256())

    def test_every_loosening_is_refused(self):
        base = SPEACE_CELL_V0_1
        p = base.policy
        m = dict(p.matrix)
        a1 = m[(Function.AFFERENT, 1)]
        cases = {
            "theta": dataclasses.replace(p, matrix={**m, (Function.AFFERENT, 1): Cell(0.1, a1.min_provenance, a1.actions)}),
            "provenance": dataclasses.replace(p, matrix={**m, (Function.AFFERENT, 1): Cell(a1.theta, Provenance.P0, a1.actions)}),
            "actions": dataclasses.replace(p, matrix={**m, (Function.AFFERENT, 1): Cell(a1.theta, a1.min_provenance, a1.actions + ("update_belief",))}),
            "dwell": dataclasses.replace(p, dwell={**p.dwell, 1: 0}),
            "ttl": dataclasses.replace(p, capability_ttl=p.capability_ttl * 2),
            "base": dataclasses.replace(p, base_trust={**p.base_trust, Provenance.P0: 0.5}),
        }
        for name, policy in cases.items():
            with self.subTest(name), self.assertRaises(ProfileError):
                base.derive("x", "x", policy=policy)
        with self.assertRaises(ProfileError):
            base.derive("x", "x", body_schema={**base.body_schema, "efferent": {"max_depth": 2, "max_nodes": 4}})
        with self.assertRaises(ProfileError):
            base.derive("x", "x", catalogs=base.catalogs + ("cat-new",))
        self.assertEqual(loosenings(base, base), [])

    def test_json_roundtrip_is_hash_locked(self):
        text = SPEACE_CELL_V0_1.to_json()
        self.assertEqual(KernelProfile.from_json(text).sha256(), SPEACE_CELL_V0_1.sha256())
        with self.assertRaises(ProfileError):
            KernelProfile.from_json(text.replace('"max_nodes": 32', '"max_nodes": 99'))


class TestSIKI11AgentHandle(unittest.TestCase):
    def setUp(self):
        self.k = make_kernel()
        self.k.register(Node("agent-1", "tls://agent-1.local", Provenance.P4, Function.ASSOCIATIVE, attested=True), 1)
        self.h = AgentHandle(self.k, "agent-1")

    def test_surface_is_fixed(self):
        public = {n for n in dir(self.h) if not n.startswith("_")}
        self.assertEqual(public, AGENT_SURFACE)
        for forbidden in ("admit", "register", "revoke", "release_self", "governance_approve", "belief_update"):
            self.assertNotIn(forbidden, public)

    def test_handle_only_for_associative_nodes(self):
        with self.assertRaises(SIKError):
            AgentHandle(self.k, "cat-osm")

    def test_guide_carries_rules_and_map(self):
        g = self.h.guide()
        self.assertIn(build_map(self.k)["map_sha256"], g)
        for rule in AGENT_RULES:
            self.assertIn(rule, g)

    def test_suggestions_are_notes_not_state(self):
        before = [n.record() for n in self.k.registry.nodes()]
        ok = self.h.suggest_catalog({"endpoint": "https://open.example/api", "licence_url": "https://open.example/terms"}, 2)
        bad = self.h.suggest_catalog({"endpoint": "http://198.51.100.4:1883", "licence_url": ""}, 2)
        self.h.request_promotion("cat-osm", "afferent", 3, {"why": "please"}, 3)
        self.assertEqual((ok["accepted_for_review"], bad["accepted_for_review"]), (True, False))
        self.assertEqual([n.record() for n in self.k.registry.nodes()], before)
        self.assertEqual(len(self.k.ledger.entries("agent_suggest_catalog_refused")), 1)

    def test_agents_md_matches_runtime_rules(self):
        text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for rule in AGENT_RULES:
            self.assertIn(f"**{rule[:2]}** {rule[3:]}", text)

    def test_propose_requires_own_capability(self):
        caps = self.k.admit("cat-osm", Function.AFFERENT, 0, 2)
        with self.assertRaises(SIKError):
            self.h.propose(caps[0], {"x": 1}, 3)


if __name__ == "__main__":
    unittest.main()
