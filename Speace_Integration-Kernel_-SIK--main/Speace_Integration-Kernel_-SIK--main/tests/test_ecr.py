import copy
import unittest

from spece_macro.ecr import load_scenario, simulate, unique_object


class ECRTests(unittest.TestCase):
    def setUp(self):
        self.data = load_scenario()
        self.items = self.data["capabilities"]

    def result(self, key):
        return next(r for r in simulate(self.data)["results"] if r["id"] == key)

    def test_reference_run(self):
        original = copy.deepcopy(self.data)
        report = simulate(self.data)
        self.assertEqual(self.data, original)
        self.assertEqual(report, simulate(self.data))
        self.assertEqual([r["outcome"] for r in report["results"]],
                         ["proposed", "proposed", "research", "proposed", "blocked"])
        self.assertEqual(report["remaining"], dict(cpu_seconds=1, storage_mib=4, cost_cents=1))
        self.assertEqual(self.result("catalogue")["missing"], ["open-terms"])
        self.assertEqual(self.result("dispatch")["missing"], ["messages", "twin"])
        self.assertEqual(self.result("dispatch")["deficits"], {"cpu_seconds": 2})
        self.assertFalse(report["authorises_execution"])

    def test_inventory_changes(self):
        before = simulate(self.data)
        self.data["available"] += ["messages", "twin"]
        self.assertEqual(self.result("messages")["outcome"], "present")
        self.assertEqual(self.result("dispatch")["outcome"], "proposed")
        self.assertNotEqual(before["scenario_sha256"], simulate(self.data)["scenario_sha256"])

    def test_inactive_overrides_inventory(self):
        self.data["available"] += ["messages", "twin"]
        for status in ("latent", "suspended", "revoked"):
            self.items[0]["status"] = status
            self.assertEqual(self.result("messages")["outcome"], status)
            self.assertEqual(self.result("dispatch")["missing"], ["messages"])

    def test_maturity_never_grants_authority(self):
        self.items[2]["maturity"] = "C7"
        self.assertEqual(self.result("catalogue")["outcome"], "blocked")
        self.data["available"].append("open-terms")
        self.assertEqual(self.result("catalogue")["outcome"], "proposed")
        report = simulate(self.data)
        self.assertFalse(report["authorises_execution"])
        self.assertEqual(report["human_review"], "pending")
        self.assertEqual(report["verification"], "pending")

    def test_order_and_budget(self):
        self.data["budget"]["cpu_seconds"] = 5
        self.assertEqual(self.result("twin")["outcome"], "blocked")
        self.data["mission_order"].reverse()
        self.assertEqual(self.result("twin")["outcome"], "proposed")
        self.assertEqual(self.result("memory")["outcome"], "blocked")
        self.assertEqual(simulate(self.data)["remaining"]["cpu_seconds"], 0)

    def test_malformed_inputs(self):
        for obj, field, invalid in [
            (self.data["roles"], "verifier", "gptdot"),
            (self.data["roles"], "human_reviewer", "local"),
            (self.items[0], "id", "memory"), (self.items[0], "maturity", "C8"),
            (self.items[1], "status", "enabled"), (self.items[2], "requires", ["catalogue"]),
            (self.items[1], "check", "capacity"), (self.data, "mission_order", ["memory"]),
            (self.data, "available", ["audit", "audit"]), (self.data, "budget", {}),
            (self.items[0]["needs"], "cpu_seconds", -1),
            (self.data["budget"], "storage_mib", True),
            (self.data["budget"], "cost_cents", float("nan")),
        ]:
            with self.subTest(field=field):
                old = obj[field]
                obj[field] = invalid
                with self.assertRaises(ValueError):
                    simulate(self.data)
                obj[field] = old

    def test_reject_permission_injection(self):
        self.items[1]["authorises_execution"] = True
        with self.assertRaises(ValueError):
            simulate(self.data)
        with self.assertRaises(ValueError):
            unique_object([("budget", 1), ("budget", 2)])
