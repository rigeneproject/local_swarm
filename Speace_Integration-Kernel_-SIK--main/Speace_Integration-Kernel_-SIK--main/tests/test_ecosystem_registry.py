"""Probes for docs/spece-macro/ecosystem-registry.v0.json (brain-body-kernel.md §5).

The registry is descriptive. These probes keep it from turning into an
admission list: no record may claim admission, every record has one stable id,
a known kind and function, an https source and a verification date.
"""
import json
import pathlib
import re
import unittest

PATH = pathlib.Path(__file__).resolve().parents[1] / "docs" / "spece-macro" / "ecosystem-registry.v0.json"

KINDS = {"registry", "platform", "framework", "protocol", "identity_layer"}
FUNCTIONS = {
    "scout", "memory", "coordination", "audit", "metabolism",
    "cooperation", "coevolution", "social_interface", "actuation", "transport",
}
STATUSES = {"discovered", "documented", "assessed", "proposed", "excluded", "out_of_scope"}
FIELDS = {
    "id", "name", "kind", "operator", "url", "functions", "protocols",
    "access", "risks", "status", "verified_on", "notes",
}


class EcosystemRegistryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(PATH.read_text(encoding="utf-8"))
        cls.records = cls.doc["records"]

    def test_registry_authorises_nothing(self):
        self.assertIs(self.doc["authorises"], False)
        self.assertEqual(self.doc["schema"], "sik-ecosystem-registry/0")

    def test_records_have_exactly_the_schema_fields(self):
        for rec in self.records:
            self.assertEqual(set(rec), FIELDS, rec.get("id"))

    def test_ids_are_unique_and_stable(self):
        ids = [rec["id"] for rec in self.records]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertRegex(i, r"^eco-[a-z0-9-]+$")

    def test_one_record_per_candidate(self):
        names = [rec["name"].lower() for rec in self.records]
        self.assertEqual(len(names), len(set(names)))

    def test_kinds_functions_and_status_are_known(self):
        for rec in self.records:
            self.assertIn(rec["kind"], KINDS, rec["id"])
            self.assertIn(rec["status"], STATUSES, rec["id"])
            self.assertTrue(rec["functions"], rec["id"])
            self.assertLessEqual(set(rec["functions"]), FUNCTIONS, rec["id"])

    def test_no_record_claims_admission(self):
        for rec in self.records:
            self.assertNotIn("admit", rec["status"], rec["id"])

    def test_sources_are_https_and_dated(self):
        for rec in self.records:
            self.assertTrue(rec["url"].startswith("https://"), rec["id"])
            self.assertRegex(rec["verified_on"], r"^\d{4}-\d{2}-\d{2}$")

    def test_payment_or_wallet_access_is_out_of_scope(self):
        for rec in self.records:
            if re.search(r"wallet|payment_gated", rec["access"]):
                self.assertEqual(rec["status"], "out_of_scope", rec["id"])

    def test_actuation_has_no_candidate_yet(self):
        # brain-body-kernel.md §2: efferent stays at d0 under speace-cell-v0.4.
        for rec in self.records:
            self.assertNotIn("actuation", rec["functions"], rec["id"])


if __name__ == "__main__":
    unittest.main()
