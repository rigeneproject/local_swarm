import json
import tempfile
import unittest
from pathlib import Path

from sik.crypto import HAVE_ED25519
from spece_macro import SwarmMessageKind
from spece_macro.https_adapter import AdapterError, HttpsPeerAdapter, UrllibTransport
from spece_macro.mailbox import Cell, canonical_bytes, treaty_template

T0 = 1_800_000_000


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def __call__(self):
        return self.t


def payload(**over):
    base = {"lang": "it", "topic": "sik-gateway-proposals", "subject": "Proposta gateway",
            "body": "Propongo un test proposal-only.", "refs": []}
    base.update(over)
    return base


class FakeGateway:
    """In-process peer: inbox/receipts/revocations over a second Cell."""

    def __init__(self, cell, treaty_id):
        self.cell = cell
        self.treaty_id = treaty_id
        self.queue = []          # (cursor, record dict) for the adapter to poll
        self.receipts = []
        self.revocations = []
        self.calls = []
        self.fail_inbox_status = None
        self.tamper_receipt = False
        self.metadata_only = False

    def __call__(self, method, path, body):
        self.calls.append((method, path))
        if method == "GET" and path.startswith("/sik/outbox"):
            after = int(path.split("after=")[1])
            if self.metadata_only:
                return 200, canonical_bytes(
                    {"cursor": after, "message_count": 0, "messages_metadata": []})
            messages = [{"cursor": c, "record": r} for c, r in self.queue if c > after]
            return 200, canonical_bytes(
                {"cursor": messages[-1]["cursor"] if messages else after,
                 "messages": messages})
        if method == "POST" and path == "/sik/inbox":
            if self.fail_inbox_status:
                return self.fail_inbox_status, b'{"detail":"no"}'
            result = self.cell.receive_record(body, treaty_id=self.treaty_id,
                                              transport="https-peer")
            receipt = dict(result.receipt or {})
            if self.tamper_receipt and receipt:
                receipt["status"] = "rejected" if receipt["status"] == "quarantined" \
                    else "quarantined"
            return 200, canonical_bytes({"receipt": receipt})
        if method == "POST" and path == "/sik/receipts":
            self.receipts.append(json.loads(body.decode("utf-8")))
            return 200, b"{}"
        if method == "POST" and path == "/sik/revocations":
            self.revocations.append(json.loads(body.decode("utf-8")))
            return 200, b"{}"
        return 404, b"{}"


@unittest.skipUnless(HAVE_ED25519, "cryptography not installed")
class HttpsAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.clock = Clock()
        pub_a = Cell.init(root / "a", "cell-a", "Muse")
        pub_g = Cell.init(root / "g", "cell-b-local-gateway", "Local gateway")
        treaty = treaty_template(
            "treaty-a-gateway", "Roberto",
            {"cell-a": {"public_key": pub_a, "runtime": "Muse"},
             "cell-b-local-gateway": {"public_key": pub_g, "runtime": "Local gateway"}},
            now=T0 - 10)
        treaty["limits"]["topics"] = ["sik-architecture-review", "sik-code-review",
                                      "sik-docs-proposal", "sik-gateway-proposals"]
        treaty["limits"]["max_messages_per_day"] = 10
        self.a = Cell(root / "a", root / "mailbox", clock=self.clock)
        self.g = Cell(root / "g", root / "mailbox", clock=self.clock)
        transport = {"kind": "https-peer", "connector": "custom.gateway"}
        self.a.install_treaty(treaty, transport=transport)
        self.g.install_treaty(treaty, transport=transport)
        self.gateway = FakeGateway(self.g, "treaty-a-gateway")
        self.adapter = HttpsPeerAdapter(self.a, "treaty-a-gateway", self.gateway)

    def tearDown(self):
        self.tmp.cleanup()

    def queue_from_gateway(self, **over):
        mid = self.g.compose(SwarmMessageKind.PROVIDE, payload(**over),
                             treaty_id="treaty-a-gateway")
        released = self.g.release_approved(mid, "Roberto")
        cursor = (self.gateway.queue[-1][0] + 1) if self.gateway.queue else 1
        self.gateway.queue.append((cursor, released["record"]))
        return mid

    def test_poll_quarantines_posts_receipt_and_advances_cursor(self):
        mid = self.queue_from_gateway()
        [result] = self.adapter.poll_once()
        self.assertEqual(result["status"], "quarantined")
        self.assertEqual(result["message_id"], mid)
        self.assertTrue(result["receipt_posted"])
        self.assertEqual(self.adapter.cursor, 1)
        self.assertEqual(self.a.quarantine("treaty-a-gateway")[0]["message_id"], mid)
        [receipt] = self.gateway.receipts
        checked = self.g.verify_peer_receipt(receipt, treaty_id="treaty-a-gateway",
                                             expected_message_id=mid)
        self.assertTrue(checked["verified"])
        self.assertEqual(receipt["format"], "sik-swarm-receipt/2")
        self.assertEqual(self.adapter.poll_once(), [])  # cursor honored

    def test_metadata_only_outbox_fails_closed(self):
        self.queue_from_gateway()
        self.gateway.metadata_only = True
        with self.assertRaisesRegex(AdapterError, "metadata only"):
            self.adapter.poll_once()
        self.assertEqual(self.adapter.cursor, 0)
        self.assertEqual(self.a.quarantine("treaty-a-gateway"), [])

    def test_send_approved_round_trip_and_receipt_stored(self):
        mid = self.a.compose(SwarmMessageKind.ANNOUNCE, payload(),
                             treaty_id="treaty-a-gateway")
        sent = self.adapter.send_approved(mid, "Roberto")
        self.assertTrue(sent["receipt"]["verified"])
        self.assertEqual(sent["receipt"]["status"], "quarantined")
        self.assertEqual(self.g.quarantine("treaty-a-gateway")[0]["message_id"], mid)
        calls = len(self.gateway.calls)
        again = self.adapter.resend_released(mid)
        self.assertFalse(again["resent"])  # stored receipt short-circuits
        self.assertEqual(len(self.gateway.calls), calls)

    def test_send_unknown_pending_never_touches_network(self):
        with self.assertRaises((FileNotFoundError, ValueError)):
            self.adapter.send_approved("cell-a.1800000000.deadbeef", "Roberto")
        self.assertEqual(self.gateway.calls, [])

    def test_inbox_401_keeps_record_recoverable_via_resend(self):
        mid = self.a.compose(SwarmMessageKind.REQUEST, payload(),
                             treaty_id="treaty-a-gateway")
        self.gateway.fail_inbox_status = 401
        with self.assertRaisesRegex(AdapterError, "401"):
            self.adapter.send_approved(mid, "Roberto")
        self.assertIsNone(self.adapter.peer_receipt(mid))
        self.gateway.fail_inbox_status = None
        resent = self.adapter.resend_released(mid)
        self.assertTrue(resent["resent"])
        self.assertTrue(resent["receipt"]["verified"])
        self.assertEqual(self.g.quarantine("treaty-a-gateway")[0]["message_id"], mid)

    def test_tampered_peer_receipt_refused_and_not_stored(self):
        mid = self.a.compose(SwarmMessageKind.ANNOUNCE, payload(),
                             treaty_id="treaty-a-gateway")
        self.gateway.tamper_receipt = True
        with self.assertRaisesRegex(AdapterError, "does not verify"):
            self.adapter.send_approved(mid, "Roberto")
        self.assertIsNone(self.adapter.peer_receipt(mid))

    def test_revocation_record_sign_verify_send_and_tamper(self):
        # Gateway-side adapter revokes; cell-a verifies with the peer key.
        gateway_adapter = HttpsPeerAdapter(
            self.g, "treaty-a-gateway", lambda m, p, b: (200, b"{}"))
        record = gateway_adapter.make_revocation("founder kill switch", at=T0)
        self.assertTrue(self.adapter.verify_revocation(record))
        self.assertFalse(self.adapter.verify_revocation(dict(record, reason="altro")))
        self.assertFalse(self.adapter.verify_revocation(
            dict(record, treaty_id="treaty-altro")))
        sent = self.adapter.send_revocation("stop locale")
        self.assertEqual(self.gateway.revocations[0]["revoking_cell"], "cell-a")
        self.assertEqual(sent["format"], "sik-swarm-revocation/1")

    def test_adapter_refuses_file_mailbox_treaty(self):
        root = Path(self.tmp.name)
        pub_x = Cell.init(root / "x", "cell-x", "X")
        treaty = treaty_template(
            "treaty-a-x", "Roberto",
            {"cell-a": {"public_key": self.a.public_hex, "runtime": "Muse"},
             "cell-x": {"public_key": pub_x, "runtime": "X"}},
            now=T0 - 10)
        self.a.install_treaty(treaty)  # file-mailbox by default
        with self.assertRaisesRegex(PermissionError, "file-mailbox"):
            HttpsPeerAdapter(self.a, "treaty-a-x", self.gateway)


class UrllibTransportTests(unittest.TestCase):
    def test_rejects_plain_http_and_embedded_credentials(self):
        with self.assertRaises(ValueError):
            UrllibTransport("http://gateway.example", lambda: "t")
        with self.assertRaises(ValueError):
            UrllibTransport("https://user:pass@gateway.example", lambda: "t")
        UrllibTransport("https://gateway.example", lambda: "t")
        UrllibTransport("http://127.0.0.1:8765", lambda: "t")


if __name__ == "__main__":
    unittest.main()
