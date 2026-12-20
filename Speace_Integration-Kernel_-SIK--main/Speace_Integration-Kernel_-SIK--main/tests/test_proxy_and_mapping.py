"""Probes for charter §18: proxy-aware egress (tunnel target checked), terms snapshot helper,
revised starting catalogues, and the catalogue-mapping script's privacy and no-contact guarantees.
No test touches the network: the proxy is a closed local port."""

import http.client
import json
import socket
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import Function, Kernel, Node, Provenance, SelfRecord, TrustPolicy  # noqa: E402
from sik.discovery import STARTING_CATALOGS, TERMS_PHRASES  # noqa: E402
from transport.egress import EgressDenied, EgressGuard  # noqa: E402
from transport.terms import TermsError, fetch_terms  # noqa: E402

PROXY = "http://localhost:9"  # nothing listens on the discard port


def make_kernel():
    policy = TrustPolicy()
    schema = {f.value: {"max_depth": 3, "max_nodes": 10} for f in Function}
    k = Kernel(SelfRecord("q_speace", 1, schema, policy.policy_hash()), b"r" * 32, policy, kernel_secret=b"k" * 32)
    k.register(Node("cat", "https://cat.example", Provenance.P4, Function.AFFERENT, attested=True), 0)
    return k


class TestProxyAwareGuard(unittest.TestCase):
    def setUp(self):
        self.k = make_kernel()

    def test_tunnel_to_unregistered_host_is_refused(self):
        log = []
        with EgressGuard(self.k.registry, log, proxy=PROXY):
            conn = http.client.HTTPSConnection("localhost", 9)
            with self.assertRaises(EgressDenied):
                conn.set_tunnel("evil.example", 443)
            conn.set_tunnel("cat.example", 443)  # registered: allowed
        self.assertIn({"denied": "tunnel", "host": "evil.example", "port": 443}, log)
        self.assertIn({"tunnel": "cat.example", "port": 443}, log)

    def test_absolute_form_request_to_unregistered_host_is_refused(self):
        with EgressGuard(self.k.registry, proxy=PROXY):
            conn = http.client.HTTPConnection("localhost", 9)
            with self.assertRaises(EgressDenied):
                conn.putrequest("GET", "http://evil.example/")

    def test_urllib_through_proxy_cannot_reach_unregistered_host(self):
        log = []
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({"https": PROXY}))
        with EgressGuard(self.k.registry, log, proxy=PROXY):
            with self.assertRaises(OSError):
                opener.open("https://evil.example/", timeout=2)
        self.assertTrue(any(e.get("denied") == "tunnel" for e in log))
        self.assertFalse(any("connect" in e for e in log))  # refused before the proxy socket opened

    def test_proxy_is_reachable_only_when_configured(self):
        with EgressGuard(self.k.registry):
            with self.assertRaises(EgressDenied):
                socket.getaddrinfo("localhost", 9)
        with EgressGuard(self.k.registry, proxy=PROXY):
            socket.getaddrinfo("localhost", 9)

    def test_env_proxy_and_restore(self):
        orig = (http.client.HTTPConnection.set_tunnel, http.client.HTTPConnection.putrequest)
        with unittest.mock.patch.dict("os.environ", {"HTTPS_PROXY": "http://proxy.internal:3128"}):
            with EgressGuard(self.k.registry, proxy="env") as g:
                self.assertEqual(g.proxy, ("proxy.internal", 3128))
        self.assertEqual((http.client.HTTPConnection.set_tunnel, http.client.HTTPConnection.putrequest), orig)

    def test_revoked_endpoint_cannot_be_tunnelled_to(self):
        with EgressGuard(self.k.registry, proxy=PROXY):
            self.k.revoke("cat", "test", 1)
            with self.assertRaises(EgressDenied):
                http.client.HTTPSConnection("localhost", 9).set_tunnel("cat.example", 443)

    def test_terms_pages_are_destinations_but_must_be_https(self):
        with EgressGuard(self.k.registry, proxy=PROXY, extra_urls=["https://terms.example/licence"]):
            http.client.HTTPSConnection("localhost", 9).set_tunnel("terms.example", 443)
        with self.assertRaises(ValueError):
            EgressGuard(self.k.registry, extra_urls=["http://terms.example/"])


class TestLedgerOwnsPayloads(unittest.TestCase):
    def test_mutating_a_noted_payload_does_not_rewrite_history(self):
        k = make_kernel()
        payload = {"proposals": [{"id": "a"}]}
        k.note("discovery_run", payload, 1)
        payload["proposals"].append({"id": "b"})
        k.ledger.entries()[-1]["payload"]["proposals"].clear()
        self.assertTrue(k.ledger.verify_chain())
        self.assertEqual(k.ledger.entries("discovery_run")[-1]["payload"], {"proposals": [{"id": "a"}]})


class TestTerms(unittest.TestCase):
    def test_non_https_refused_without_contact(self):
        with self.assertRaises(TermsError):
            fetch_terms("http://sensebox.example/terms")

    def test_terms_fetch_is_still_under_the_guard(self):
        k = make_kernel()
        with EgressGuard(k.registry):  # terms page not declared as extra URL
            with self.assertRaises(OSError):
                fetch_terms("https://undeclared.example/terms", timeout_s=2)


class TestStartingCatalogs(unittest.TestCase):
    def test_scout_corrections(self):
        osm, sc = STARTING_CATALOGS["cat-opensensemap"], STARTING_CATALOGS["cat-sensor-community"]
        self.assertNotIn("minimal=true", osm.queries[0])
        self.assertTrue(osm.licence_url.startswith("https://"))
        self.assertIn("box=", sc.queries[0])
        self.assertTrue(sc.licence_name.startswith("DbCL-1.0"))  # founder-confirmed 2026-12-07
        self.assertEqual(TERMS_PHRASES["cat-sensor-community"], "opendatacommons.org/licenses/dbcl/1-0")


class TestMappingScript(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import run_catalogue_mapping
        self.mod = run_catalogue_mapping

    def run_fixture(self, out):
        return self.mod.main(["--catalog", "cat-opensensemap", "--out", str(out), "--proxy", "none",
                              "--fixture", str(REPO_ROOT / "tests" / "fixtures" / "opensensemap_boxes.json")])

    def test_fixture_run_writes_report_without_personal_ids_or_contact(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "run"
            s = self.run_fixture(out)
            self.assertEqual({p.name for p in out.iterdir()},
                             {"ledger.jsonl", "licence_snapshot.html", "summary.json", "report.md"})
            self.assertEqual(s["aggregate"]["entries"], 5)
            self.assertEqual(s["aggregate"]["personal_flagged"], 2)
            self.assertEqual(sum(s["aggregate"]["grid_cells"].values()), 3)  # personal entries not even binned
            self.assertEqual(s["aggregate"]["phenomena"].get("PM10"), 2)
            self.assertEqual(s["discovery"]["personal_withheld"], 2)
            self.assertIn("credentials present in entry (SIK-I0: never use default or leaked credentials)",
                          s["discovery"]["rejected"])
            self.assertEqual(len(s["discovery"]["proposals"]), 2)
            self.assertTrue(s["ledger"]["chain_ok"])
            self.assertFalse(any("connect" in c or "tunnel" in c for c in s["contacts"]))
            for f in out.iterdir():
                text = f.read_text(encoding="utf-8")
                for leak in ("secret-id", "Private Flat", "Fixture Bike", "12.4777", "41.8801"):
                    self.assertNotIn(leak, text, f"{leak} leaked into {f.name}")

    def test_refuses_non_empty_out_and_unconfirmed_licence(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x").write_text("x")
            with self.assertRaises(SystemExit):
                self.run_fixture(Path(d))
            with unittest.mock.patch.dict(self.mod.TERMS_PHRASES, {"cat-sensor-community": None}):
                with self.assertRaises(SystemExit):  # unconfirmed wording: refused before any contact
                    self.mod.main(["--catalog", "cat-sensor-community", "--out", str(Path(d) / "new")])

    def test_format_change_is_flagged_as_drift(self):
        spec = STARTING_CATALOGS["cat-opensensemap"]
        self.assertTrue(self.mod.aggregate(spec, [[{"id": "renamed-field", "loc": [1, 2]}]])["parser_drift"])
        self.assertFalse(self.mod.aggregate(spec, [[]])["parser_drift"])

    def test_bbox_builds_catalogue_specific_queries(self):
        bbox = self.mod.parse_bbox("9.10,45.40,9.30,45.55")
        self.assertEqual(self.mod.queries_for(STARTING_CATALOGS["cat-opensensemap"], bbox),
                         ("/boxes?bbox=9.1,45.4,9.3,45.55&format=json",))
        self.assertEqual(self.mod.queries_for(STARTING_CATALOGS["cat-sensor-community"], bbox),
                         ("/airrohr/v1/filter/box=45.4,9.1,45.55,9.3",))


import unittest.mock  # noqa: E402

if __name__ == "__main__":
    unittest.main()
