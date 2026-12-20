import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from cpm import run, observation, learn


class TestCPM(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())
        self.node = self.data["nodes"][1]

    def choice(self):
        return run(self.data, 1000)["candidate"]

    def test_demo(self):
        self.assertEqual(self.choice(), "notebook")

    def test_denied(self):
        self.data["allowed"] = []
        self.assertEqual(run(self.data, 1000)["status"], "DEFER")

    def test_gates(self):
        for change in (dict(veto=True),dict(local=False),dict(timestamp=969),
                       dict(timestamp=1001),dict(free_mib=1023),dict(model="other"),
                       dict(profiles={})):
            with self.subTest(change=change):
                old = self.node.copy()
                self.node.update(change)
                self.assertEqual(self.choice(), "desktop")
                self.node.update(old)

    def test_missing_veto(self):
        del self.node["veto"]
        self.assertEqual(self.choice(), "desktop")

    def test_bound(self):
        self.data["mode"] = "bounded"
        self.data["job"]["max_eta_s"] = 12
        self.assertIsNone(self.choice())

    def test_invalid(self):
        for x in (-1, True, float("nan"), float("inf")):
            self.node["wait_s"] = x
            with self.assertRaises(ValueError):
                self.choice()

    def test_duplicates(self):
        self.data["nodes"].append(self.node)
        with self.assertRaises(ValueError):
            self.choice()

    def test_feedback(self):
        self.data["memory"] = mem = {}
        event = observation(SimpleNamespace(total_seconds=13,eval_count=50),False)
        for _ in range(5):
            learn(mem,self.node,"other",event)
        self.assertEqual(self.choice(),"notebook")
        for _ in range(5):
            learn(mem,self.node,"review",event)
        self.assertEqual(self.choice(),"desktop")

    def test_verdict(self):
        with self.assertRaises(ValueError):
            observation(None,"ok")

    def test_no_overrides(self):
        for mode in ("fixed","load","adaptive","bounded"):
            self.data["mode"] = mode
            self.node["veto"] = True
            self.assertNotEqual(self.choice(),"notebook")
