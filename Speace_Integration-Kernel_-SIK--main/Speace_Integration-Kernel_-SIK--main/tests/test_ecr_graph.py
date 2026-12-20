import json
import unittest

from spece_macro.ecr import EXAMPLE, load_scenario, simulate
from spece_macro.ecr_graph import GRAPH, analyze


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.base = load_scenario()
        self.model = load_scenario(GRAPH)

    def report(self):
        return analyze(self.base, self.model)

    def test_golden_reports(self):
        for name, result in [("01", simulate(self.base)), ("02", self.report())]:
            path = EXAMPLE.parents[1] / "reports" / f"ecr-{name}.json"
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), result)

    def test_edges(self):
        report = self.report()
        self.assertEqual(report["enabling_potential"]["messages"], 0.9)
        self.assertEqual(report["descendants"]["twin"], ["dispatch"])
        case = report["cases"]["baseline"]
        self.assertEqual(case["initial"]["messages"]["satisfied"], ["identity"])
        self.assertEqual(case["initial"]["catalogue"]["missing"], ["open-terms"])
        self.assertEqual(case["bottlenecks"], {"messages":["dispatch"], "twin":["dispatch"]})

    def test_cycle_stops_planning(self):
        self.base["capabilities"][0]["requires"].append("dispatch")
        self.model["probabilities"]["dispatch"] = {"messages":0.1}
        report = self.report()
        self.assertEqual(report["cyclic_nodes"], ["dispatch", "messages"])
        self.assertEqual(report["cases"], {})

    def test_alternatives_and_strategies(self):
        case = self.report()["cases"]["baseline"]
        self.assertEqual([p["utility"] for p in case["roadmaps"]], [2.2, 2.0])
        self.assertEqual(case["roadmaps"][0]["steps"], ["messages", "twin", "dispatch"])
        self.assertEqual(len({p["steps"][0] for p in case["comparison"].values()}), 2)
        self.assertEqual(case["comparison"]["dependency"]["steps"][1], "twin")

    def test_feasibility(self):
        items = {v["id"]: v for v in self.base["capabilities"]}
        for case in self.report()["cases"].values():
            for plan in case["roadmaps"] + list(case["comparison"].values()):
                seen = set(case["present"])
                balance = case["budget"].copy()
                for key in plan["steps"]:
                    self.assertNotIn(key, seen)
                    self.assertTrue(set(items[key]["requires"]) <= seen)
                    seen.add(key)
                    for unit, need in items[key]["needs"].items():
                        balance[unit] -= need
                        self.assertGreaterEqual(balance[unit], 0)
                self.assertEqual(plan["remaining"], balance)

    def test_losses(self):
        cases = self.report()["cases"]
        self.assertEqual(cases["reduced"]["budget"]["cpu_seconds"], 6)
        self.assertEqual(cases["relay-loss"]["present"], ["fixtures"])
        self.assertEqual(cases["worker-loss"]["initial"]["twin"]["deficits"]["cpu_seconds"], 3)
        self.assertIn("dispatch", cases["expanded"]["comparison"]["static"]["steps"])
        self.model["cases"]["blackout"] = dict(lost=["worker", "relay"], percent=100)
        self.assertEqual(self.report()["cases"]["blackout"]["roadmaps"][0]["steps"], [])

    def test_status_is_never_permission(self):
        for state in ("authorized", "latent", "suspended", "revoked"):
            self.model["states"]["messages"] = state
            report = self.report()
            self.assertFalse(report["authorises_execution"])
            for p in report["cases"]["expanded"]["roadmaps"]:
                self.assertNotIn("messages", p["steps"])
                self.assertNotIn("dispatch", p["steps"])

    def test_base_revocation_precedes_overlay(self):
        self.base["capabilities"][0]["status"] = "revoked"
        self.assertEqual(self.report()["cases"]["baseline"]["states"]["messages"], "revoked")

    def test_invalid_assumptions(self):
        for obj, key, value in [
            (self.model["probabilities"]["messages"], "dispatch", 1.1),
            (self.model["cases"]["baseline"], "lost", ["unknown"]),
            (self.model["cases"]["baseline"], "percent", -1),
            (self.model["factors"]["memory"], "F", True),
            (self.model["nodes"]["relay"]["share"], "cost_cents", 9),
            (self.model["states"], "twin", "execute"),
        ]:
            before = obj[key]
            obj[key] = value
            with self.assertRaises(ValueError):
                self.report()
            obj[key] = before
