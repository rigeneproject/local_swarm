"""Probes for the OGC SensorThings parser, catalogue paging and the Hamburg EV-charging entry (charter §18).
Offline: the fixture replays two pages of a `Things` response."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import SPEACE_CELL_V0_2, SPEACE_CELL_V0_3, DiscoveryBot, KernelProfile, ProfileError  # noqa: E402
from sik.discovery import (  # noqa: E402
    CATALOG_UPSTREAMS, STARTING_CATALOGS, TERMS_PHRASES, next_page, parse_ogc_sensorthings, screen,
)

FIXTURE = REPO_ROOT / "tests" / "fixtures" / "hamburg_sta_things.json"
SPEC = STARTING_CATALOGS["cat-hamburg-e-charging"]


def pages():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["fixture_pages"]


class TestParser(unittest.TestCase):
    def test_things_become_p0_entries_under_the_catalogue(self):
        cands = parse_ogc_sensorthings(SPEC, pages()[0])
        self.assertEqual([c["entry_id"] for c in cands], ["101", "102", "103"])
        self.assertEqual(cands[0]["endpoint"], "https://iot.hamburg.de/v1.1/Things(101)")
        self.assertTrue(all(c["provenance"] == "P0" and screen(c, SPEC) is None for c in cands))

    def test_private_installations_are_flagged(self):
        flags = {c["entry_id"]: c["personal_data"] for c in parse_ogc_sensorthings(SPEC, pages()[0])}
        self.assertEqual(flags, {"101": False, "102": False, "103": True})

    def test_ids_that_could_rewrite_the_url_are_dropped(self):
        ids = [c["entry_id"] for c in parse_ogc_sensorthings(SPEC, pages()[1])]
        self.assertEqual(ids, ["104"])
        self.assertEqual(parse_ogc_sensorthings(SPEC, {"value": [{"@iot.id": "a b"}, {"@iot.id": None}]}), [])
        self.assertEqual(parse_ogc_sensorthings(SPEC, [{"@iot.id": 1}]), [])  # not a STA collection

    def test_string_ids_are_quoted(self):
        c = parse_ogc_sensorthings(SPEC, {"value": [{"@iot.id": "st-1"}]})[0]
        self.assertEqual(c["endpoint"], "https://iot.hamburg.de/v1.1/Things('st-1')")


class TestPaging(unittest.TestCase):
    def test_next_link_followed_only_under_the_endpoint(self):
        p = pages()
        self.assertEqual(next_page(SPEC, p[0]), "https://iot.hamburg.de/v1.1/Things?$skip=3&$top=3")
        self.assertIsNone(next_page(SPEC, p[1]))  # elsewhere.example
        self.assertIsNone(next_page(SPEC, {"@iot.nextLink": "https://iot.hamburg.de/v1.10/Things"}))
        self.assertIsNone(next_page(SPEC, {"@iot.nextLink": "https://iot.hamburg.de.evil.example/v1.1/Things"}))

    def test_bot_reads_at_most_max_pages(self):
        k = SPEACE_CELL_V0_3.derive("t", "t", catalogs=("cat-hamburg-e-charging",)).build_kernel(b"r" * 32)
        k.register(SPEC.node("0" * 64, "2026-12-08"), 1)
        fetched = []

        def fetch(url):
            fetched.append(url)
            return {"value": [], "@iot.nextLink": SPEC.endpoint + f"/Things?$skip={len(fetched)}"}

        DiscoveryBot(k, fetch, {SPEC.catalog_id: SPEC}).run(2)
        self.assertEqual(len(fetched), SPEC.max_pages)
        self.assertTrue(all(u.startswith(SPEC.endpoint + "/") for u in fetched))


class TestCatalogueEntry(unittest.TestCase):
    def test_entry_terms_and_upstreams(self):
        self.assertTrue(SPEC.endpoint.startswith("https://") and SPEC.licence_url.startswith("https://"))
        self.assertIn("DL-DE-BY-2.0", SPEC.licence_name)
        self.assertIn("Behörde für Wirtschaft und Innovation", SPEC.licence_name)  # required attribution
        self.assertEqual(TERMS_PHRASES[SPEC.catalog_id], "govdata.de/dl-de/by-2-0")
        self.assertIn(SPEC.licence_url, CATALOG_UPSTREAMS[SPEC.catalog_id])
        self.assertIn("HH_STA_E-Ladestationen", SPEC.queries[0])

    def test_v03_is_a_new_root_and_v02_is_unchanged(self):
        self.assertIsNone(SPEACE_CELL_V0_3.parent_sha256)
        self.assertNotIn("cat-hamburg-e-charging", SPEACE_CELL_V0_2.catalogs)
        with self.assertRaises(ProfileError):  # adding a catalogue loosens v0.2
            SPEACE_CELL_V0_2.derive("x", "x", catalogs=SPEACE_CELL_V0_3.catalogs)
        text = (REPO_ROOT / "profiles" / "speace-cell-v0.3.json").read_text(encoding="utf-8")
        self.assertEqual(KernelProfile.from_json(text).sha256(), SPEACE_CELL_V0_3.sha256())


class TestMappingRun(unittest.TestCase):
    def test_fixture_run(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_catalogue_mapping as mod
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "run"
            s = mod.main(["--catalog", "cat-hamburg-e-charging", "--out", str(out), "--proxy", "none",
                          "--fixture", str(FIXTURE)])
            self.assertEqual(s["aggregate"]["entries"], 4)
            self.assertEqual(s["aggregate"]["personal_flagged"], 1)
            self.assertEqual(sum(s["aggregate"]["grid_cells"].values()), 3)
            self.assertEqual(s["aggregate"]["phenomena"], {"Status": 3})
            self.assertFalse(s["aggregate"]["parser_drift"])
            self.assertEqual(len(s["discovery"]["proposals"]), 3)
            self.assertTrue(s["ledger"]["chain_ok"])
            for f in out.iterdir():
                text = f.read_text(encoding="utf-8")
                for leak in ("Secretname", "Wallbox", "10.0101", "53.5701", "Never Fetched", "evil"):
                    self.assertNotIn(leak, text, f"{leak} in {f.name}")

    def test_sensorthings_format_change_is_drift(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_catalogue_mapping as mod
        self.assertTrue(mod.aggregate(SPEC, [{"value": [{"id": 1, "title": "renamed"}]}])["parser_drift"])
        self.assertFalse(mod.aggregate(SPEC, [{"value": []}])["parser_drift"])

    def test_bbox_adds_a_spatial_clause_to_the_dataset_filter(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_catalogue_mapping as mod
        q = mod.queries_for(SPEC, mod.parse_bbox("9.9,53.5,10.1,53.6"))[0]
        self.assertTrue(q.startswith("/Things?$filter=%28Datastreams/properties/serviceName"))
        self.assertIn("st_within%28Locations/location", q)
        self.assertIn("&$expand=Locations", q)
        self.assertNotIn(" ", q)


if __name__ == "__main__":
    unittest.main()
