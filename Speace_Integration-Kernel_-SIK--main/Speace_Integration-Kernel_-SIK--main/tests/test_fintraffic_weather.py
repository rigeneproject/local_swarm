"""Probes for the Fintraffic Digitraffic road-weather catalogue (charter §18): GeoJSON station parser,
gzip decoding with a post-decompression cap, allowlisted request headers, v0.4 root profile and an
offline mapping run. Nothing here touches the network: the opener is replaced by a fake."""

import gzip
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import SPEACE_CELL_V0_3, SPEACE_CELL_V0_4, KernelProfile, ProfileError  # noqa: E402
from sik.discovery import CATALOG_UPSTREAMS, STARTING_CATALOGS, TERMS_PHRASES, parse_digitraffic_geojson, screen  # noqa: E402
from transport import http_catalog  # noqa: E402
from transport.http_catalog import CatalogFetcher, check_extra_headers, gunzip_capped  # noqa: E402

FIXTURE = REPO_ROOT / "tests" / "fixtures" / "digitraffic_weather_stations.json"
SPEC = STARTING_CATALOGS["cat-fintraffic-weather"]


def stations():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class TestParser(unittest.TestCase):
    def test_only_gathering_stations_with_integer_ids(self):
        cands = parse_digitraffic_geojson(SPEC, stations())
        self.assertEqual([c["entry_id"] for c in cands], ["1001", "1002", "1003"])
        self.assertEqual(cands[0]["endpoint"], "https://tie.digitraffic.fi/api/weather/v2/stations/1001")
        self.assertTrue(all(c["provenance"] == "P0" and not c["personal_data"] and screen(c, SPEC) is None for c in cands))

    def test_not_a_feature_collection(self):
        self.assertEqual(parse_digitraffic_geojson(SPEC, {"features": stations()["features"]}), [])
        self.assertEqual(parse_digitraffic_geojson(SPEC, stations()["features"]), [])


class TestGzip(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(gunzip_capped(gzip.compress(b'{"a": 1}'), 100), b'{"a": 1}')

    def test_exactly_one_byte_over_is_refused_by_the_cap(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            gunzip_capped(gzip.compress(b"x" * 1001), 1000)
        self.assertEqual(len(gunzip_capped(gzip.compress(b"x" * 1000), 1000)), 1000)

    def test_bomb_and_truncation_refused(self):
        with self.assertRaises(ValueError):
            gunzip_capped(gzip.compress(b"\0" * 5_000_000), 10_000)  # ~5 KB on the wire
        with self.assertRaises(ValueError):
            gunzip_capped(gzip.compress(b"x" * 1000)[:-12], 10_000)


class FakeResponse(io.BytesIO):
    def __init__(self, body, encoding):
        super().__init__(body)
        self.headers = {"Content-Encoding": encoding} if encoding else {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class TestFetcher(unittest.TestCase):
    def setUp(self):
        self.k = SPEACE_CELL_V0_4.derive("t", "t", catalogs=(SPEC.catalog_id,)).build_kernel(b"r" * 32)
        self.k.register(SPEC.node("0" * 64, "2026-12-08"), 1)
        self.sent = []

    def fetch(self, body, encoding, max_bytes=4_000_000):
        sent = self.sent

        class Opener:
            def open(self, req, timeout=None):
                sent.append(dict(req.header_items()))
                return FakeResponse(body, encoding)

        f = CatalogFetcher(self.k.registry, max_bytes=max_bytes, min_interval_s=0,
                           extra_headers=dict(SPEC.request_headers))
        with mock.patch.object(http_catalog.urllib.request, "build_opener", lambda *h: Opener()):
            return f.get_json(SPEC.endpoint + SPEC.queries[0]), f.contact_log

    def test_gzip_requested_and_decoded(self):
        data, log = self.fetch(gzip.compress(json.dumps(stations()).encode()), "gzip")
        self.assertEqual(len(data["features"]), 6)
        hdrs = {k.lower(): v for k, v in self.sent[0].items()}
        self.assertEqual(hdrs["accept-encoding"], "gzip")
        self.assertEqual(hdrs["digitraffic-user"], "SIK-discovery")
        self.assertLess(log[0]["bytes"], log[0]["decoded_bytes"])

    def test_cap_applies_after_decompression(self):
        body = gzip.compress(json.dumps({"pad": "x" * 50_000}).encode())
        self.assertLess(len(body), 10_000)
        with self.assertRaises(ValueError):
            self.fetch(body, "gzip", max_bytes=10_000)

    def test_unknown_encoding_refused(self):
        with self.assertRaisesRegex(ValueError, "Content-Encoding"):
            self.fetch(b'{"ok": 1}', "br")  # valid JSON: only the encoding check can refuse it

    def test_plain_body_still_accepted(self):
        data, _ = self.fetch(json.dumps({"ok": 1}).encode(), None)
        self.assertEqual(data, {"ok": 1})

    def test_extra_headers_are_allowlisted(self):
        for bad in ({"Authorization": "x"}, {"Digitraffic-User": "me@example.org"}, {"Digitraffic-User": "Mario Rossi"}):
            with self.assertRaises(ValueError):
                check_extra_headers(bad)
        with self.assertRaises(ValueError):
            CatalogFetcher(self.k.registry, extra_headers={"Cookie": "a"})


class TestEntryAndProfile(unittest.TestCase):
    def test_entry(self):
        self.assertTrue(SPEC.licence_url.startswith("https://www.digitraffic.fi/"))
        self.assertIn("CC-BY-4.0", SPEC.licence_name)
        self.assertEqual(TERMS_PHRASES[SPEC.catalog_id], "Source: Fintraffic / digitraffic.fi, license CC 4.0 BY")
        self.assertEqual(SPEC.queries, ("/api/weather/v2/stations",))  # v2; no cameras
        self.assertIn(SPEC.licence_url, CATALOG_UPSTREAMS[SPEC.catalog_id])
        check_extra_headers(dict(SPEC.request_headers))

    def test_v04_is_a_new_root(self):
        self.assertIsNone(SPEACE_CELL_V0_4.parent_sha256)
        self.assertNotIn(SPEC.catalog_id, SPEACE_CELL_V0_3.catalogs)
        with self.assertRaises(ProfileError):
            SPEACE_CELL_V0_3.derive("x", "x", catalogs=SPEACE_CELL_V0_4.catalogs)
        text = (REPO_ROOT / "profiles" / "speace-cell-v0.4.json").read_text(encoding="utf-8")
        self.assertEqual(KernelProfile.from_json(text).sha256(), SPEACE_CELL_V0_4.sha256())


class TestMappingRun(unittest.TestCase):
    def test_live_run_passes_the_catalogue_headers(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_catalogue_mapping as mod
        seen = {}

        class Fetcher:
            def __init__(self, registry, contacts, **kw):
                seen.update(kw)

            def get_json(self, url):
                return stations()

        def terms(url, phrase, contact_log=None, **kw):
            return b"t", "0" * 64

        with tempfile.TemporaryDirectory() as d, mock.patch.object(mod, "CatalogFetcher", Fetcher),                 mock.patch.object(mod, "fetch_terms", terms):
            s = mod.main(["--catalog", SPEC.catalog_id, "--out", str(Path(d) / "r"), "--proxy", "none"])
        self.assertEqual(s["status"], "ok")
        self.assertEqual(seen.get("extra_headers"), {"Digitraffic-User": "SIK-discovery"})


    def test_fixture_run(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_catalogue_mapping as mod
        with tempfile.TemporaryDirectory() as d:
            s = mod.main(["--catalog", SPEC.catalog_id, "--out", str(Path(d) / "r"), "--proxy", "none",
                          "--fixture", str(FIXTURE)])
            self.assertEqual(s["status"], "ok")
            self.assertEqual((s["aggregate"]["entries"], s["aggregate"]["personal_flagged"]), (3, 0))
            self.assertEqual(sum(s["aggregate"]["grid_cells"].values()), 3)
            self.assertFalse(s["aggregate"]["parser_drift"])
            self.assertEqual(len(s["discovery"]["proposals"]), 3)
            self.assertTrue(s["ledger"]["chain_ok"])
            self.assertTrue(mod.aggregate(SPEC, [{"type": "FeatureCollection", "features": [{"renamed": 1}]}])["parser_drift"])


if __name__ == "__main__":
    unittest.main()
