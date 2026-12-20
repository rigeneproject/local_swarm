"""Offline regression and negative cases for FED-MAP and ECR-03."""
from copy import deepcopy
import unittest

from spece_macro.ecr import EXAMPLE, load_scenario
from spece_macro.ecr_fed import FLAGS, MODEL, simulate
from spece_macro.fed_map import MAP, compare


class FederationTests(unittest.TestCase):
    def setUp(self):
        self.base = load_scenario()
        self.mapping = load_scenario(MAP)
        self.model = load_scenario(MODEL)
        self.records = self.mapping["current"]["records"]
        self.alpha = self.records["alpha"]
        self.offer = self.alpha["offers"]["twin"]
        self.t = self.model["treaty"]

    def cases(self):
        return simulate(self.base, self.mapping, self.model)["cases"]

    def test_reference_and_no_mutation(self):
        inputs = self.base, self.mapping, self.model
        before = deepcopy(inputs)
        for name, result in [("fed-map", compare(self.mapping)), ("ecr-03", simulate(*inputs))]:
            self.assertEqual(result, load_scenario(EXAMPLE.parents[1] / "reports" / (name + ".json")))
            self.assertFalse(result["authorises_execution"])
            self.assertFalse(result["contact_authorized"])
        self.assertEqual(inputs, before)

    def test_time_alone_invalidates_evidence(self):
        result = compare(self.mapping)
        self.assertEqual(result["changes"]["beta"], ["eligibility"])
        self.assertEqual(result["blockers"]["beta"]["twin"], ["stale"])
        self.assertEqual(result["blockers"]["gamma"]["twin"], ["exit", "unverified"])

    def test_unchanged_and_missing(self):
        self.mapping["previous"]["records"] = deepcopy(self.records)
        self.records.pop("alpha")
        self.assertEqual(compare(self.mapping)["changes"],
                         {"beta":["eligibility"], "alpha":["no-longer-observed"]})
        self.assertIsNone(self.cases()["cooperation"]["cooperative"])
        self.mapping["previous"]["records"] = self.records
        self.records.pop("beta")
        self.assertEqual(compare(self.mapping)["changes"], {})

    def test_evidence_not_self_attested(self):
        for level, reviewers in [("E3", ["operator-alpha"]), ("E4", ["lab-z"]),
                                 ("E4", ["lab-z", "lab-z"])]:
            self.offer.update(level=level, reviewers=reviewers)
            with self.assertRaises(ValueError):
                compare(self.mapping)
        self.offer.update(level="E4", reviewers=["lab-z", "lab-x"])
        self.assertFalse(compare(self.mapping)["blockers"]["alpha"]["twin"])

    def test_bad_input(self):
        for obj, key, bad in [
            (self.mapping, "synthetic", False), (self.model, "synthetic", 1),
            (self.alpha["source"], "type", "scan"), (self.alpha, "status", "admitted"),
            (self.mapping["current"], "date", "2026-12-11"),
            (self.offer, "reviewed_on", "2026-12-14"),
            (self.t, "gate_local", 1), (self.t["needs"], "cost_cents", -1),
            (self.model["cases"]["exit"], "event", "execute"),
        ]:
            with self.subTest(key=key):
                original = obj[key]
                obj[key] = bad
                with self.assertRaises(ValueError):
                    self.cases()
                obj[key] = original
        self.alpha["contact_authorized"] = True
        with self.assertRaises(ValueError):
            self.cases()

    def test_documentation_never_suffices(self):
        cases = self.cases()
        for name in ("isolated", "offline", "expired", "exit", "disagreement"):
            self.assertIsNone(cases[name]["cooperative"])
            self.assertFalse(cases[name]["local"]["feasible"])
        self.assertEqual(cases["isolated"]["offers"][0]["state"], "federable")

    def test_budget_and_fallback(self):
        cases = self.cases()
        normal = cases["cooperation"]
        self.assertTrue(normal["partner_dependent"])
        self.assertEqual(normal["local"]["deficit"], {"cpu_seconds":2})
        self.assertEqual(normal["cooperative"]["cost"], dict(cpu_seconds=4, storage_mib=3, cost_cents=4))
        self.assertEqual(cases["scarcity"]["cooperative"]["deficit"], {"cpu_seconds":1})
        self.assertTrue(cases["recovery"]["local"]["feasible"])
        self.assertIsNone(cases["recovery"]["cooperative"])
        self.base["budget"]["cost_cents"] = 3
        self.assertFalse(self.cases()["cooperation"]["cooperative"]["feasible"])

    def test_bilateral_constraints(self):
        for key, bad in [(k, False) for k in FLAGS] + [
            ("operator", "other"), ("terms", "v2"), ("purpose", "memory"),
            ("peer", "beta"), ("local", "third-party"), ("revoked", True),
            ("scope", "memory"), ("starts", "2026-12-14"),
        ]:
            with self.subTest(key=key):
                old = self.t[key]
                self.t[key] = bad
                self.assertIsNone(self.cases()["cooperation"]["cooperative"])
                self.t[key] = old

    def test_documentary_blocks_override_treaty(self):
        for key, value in [("status", "excluded"), ("status", "quarantine"),
                           ("kind", "framework"), ("risks", ["lock-in"]), ("terms", "unknown")]:
            old = self.alpha[key]
            self.alpha[key] = value
            self.assertIsNone(self.cases()["cooperation"]["cooperative"])
            self.alpha[key] = old
        self.alpha["controls"]["exit"] = "unknown"
        self.assertIsNone(self.cases()["cooperation"]["cooperative"])

    def test_local_policy_and_dependencies(self):
        twin = next(x for x in self.base["capabilities"] if x["id"] == "twin")
        twin["status"] = "suspended"
        self.assertIsNone(self.cases()["cooperation"]["cooperative"])
        twin["status"] = "candidate"
        twin["requires"].append("dispatch")
        with self.assertRaises(ValueError):
            self.cases()
        twin["requires"] = ["absent"]
        self.assertEqual(self.cases()["cooperation"]["cooperative"]["missing"], ["absent"])
