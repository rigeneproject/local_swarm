"""Probes for failed mapping runs (charter §18): a failure still leaves a summary and a report that name
the failing layer (egress proxy, catalogue server, terms page, SIK guard). The fetchers are patched,
so nothing here touches the network."""

import email.message
import hashlib
import http.client
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_catalogue_mapping as mod  # noqa: E402
from transport.egress import EgressDenied  # noqa: E402
from transport.terms import TermsError  # noqa: E402

TERMS = b"<html>opendatacommons.org/licenses/dbcl/1-0</html>"


def fake_terms(url, phrase, contact_log=None, **kw):
    contact_log.append({"terms_snapshot": url})
    return TERMS, hashlib.sha256(TERMS).hexdigest()


def failing_fetcher(exc):
    class Fetcher:
        def __init__(self, registry, contacts, **kw):
            self.registry = registry

        def get_json(self, url):
            self.registry.check_url(url)
            raise exc
    return Fetcher


def http_error(code, retry_after=None):
    hdrs = email.message.Message()
    if retry_after:
        hdrs["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://api.example/x", code, "err", hdrs, None)


class TestFailedRuns(unittest.TestCase):
    def run_live(self, out, fetch_exc=None, terms=fake_terms):
        with mock.patch.object(mod, "fetch_terms", terms), \
                mock.patch.object(mod, "CatalogFetcher", failing_fetcher(fetch_exc or RuntimeError("unused"))):
            return mod.main(["--catalog", "cat-sensor-community", "--out", str(out), "--proxy", "none"])

    def assert_failed_run(self, out, s):
        self.assertEqual(s["status"], "failed")
        self.assertTrue({"ledger.jsonl", "summary.json", "report.md"} <= {p.name for p in out.iterdir()})
        self.assertTrue(s["ledger"]["chain_ok"])
        on_disk = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk["error"], s["error"])
        kinds = [json.loads(l)["kind"] for l in (out / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(kinds[-1], "discovery_run_failed")
        self.assertIn("FAILED", (out / "report.md").read_text(encoding="utf-8"))

    def test_proxy_refusing_the_tunnel_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r"
            exc = urllib.error.URLError(OSError("Tunnel connection failed: 503 Service Unavailable"))
            s = self.run_live(out, exc)
            self.assert_failed_run(out, s)
            self.assertEqual((s["stage"], s["error"]["cause"], s["error"]["proxy_status"]),
                             ("catalogue page 1", "proxy-refused-tunnel", 503))
            self.assertIsNotNone(s["licence"]["snapshot_sha256"])
            self.assertIn("Retrying will not help", (out / "report.md").read_text(encoding="utf-8"))

    def test_server_status_is_named_with_retry_after(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r"
            s = self.run_live(out, http_error(503, "3600"))
            self.assert_failed_run(out, s)
            self.assertEqual((s["error"]["cause"], s["error"]["http_status"], s["error"]["retry_after"]),
                             ("server-http-status", 503, "3600"))
            self.assertNotIn("proxy_status", s["error"])

    def test_dropped_connection_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r"
            s = self.run_live(out, http.client.RemoteDisconnected("Remote end closed connection without response"))
            self.assert_failed_run(out, s)
            self.assertEqual(s["error"]["cause"], "connection-closed")

    def test_terms_failure_registers_nothing(self):
        def bad_terms(url, phrase, contact_log=None, **kw):
            raise TermsError("expected licence wording not found")
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r"
            s = self.run_live(out, terms=bad_terms)
            self.assert_failed_run(out, s)
            self.assertEqual((s["stage"], s["error"]["cause"]), ("terms", "terms"))
            self.assertIsNone(s["licence"]["snapshot_sha256"])
            self.assertFalse((out / "licence_snapshot.html").exists())
            kinds = [json.loads(l)["kind"] for l in (out / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertNotIn("register", kinds)

    def test_messages_are_truncated(self):
        e = mod.classify_failure(ValueError("x" * 5000))
        self.assertEqual((e["cause"], len(e["message"])), ("bad-response", 300))


class TestClassify(unittest.TestCase):
    def test_causes(self):
        cases = [
            (urllib.error.URLError(EgressDenied("SIK-I0: no")), "egress-guard"),
            (EgressDenied("SIK-I0: no"), "egress-guard"),
            (urllib.error.URLError(TimeoutError("timed out")), "timeout"),
            (urllib.error.URLError(ConnectionResetError("reset")), "connection-closed"),
            (http_error(404), "server-http-status"),
            (KeyError("x"), "other"),
        ]
        for exc, cause in cases:
            self.assertEqual(mod.classify_failure(exc)["cause"], cause, repr(exc))


class TestCli(unittest.TestCase):
    def test_failed_run_exits_non_zero(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "run_catalogue_mapping.py"),
                                "--catalog", "cat-opensensemap", "--fixture", str(bad), "--proxy", "none",
                                "--out", str(Path(d) / "r")], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 2)
            self.assertIn("FAILED", r.stderr)
            s = json.loads((Path(d) / "r" / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual((s["status"], s["error"]["cause"]), ("failed", "bad-response"))


if __name__ == "__main__":
    unittest.main()
