"""HTTPS transport adapter for proposal-only swarm treaties.

The mailbox core stays network-free. This adapter is the only piece that
talks HTTP to a peer gateway, and it grants no authority by itself:

- outgoing records leave only through ``Cell.release_approved`` (manual
  founder approval, daily limits, treaty window) and the peer receipt is
  verified against the treaty peer key before it is stored;
- incoming records go through ``Cell.receive_record`` (signature, treaty,
  scope, replay, quarantine) and the poll cursor advances only after that
  persistence succeeded;
- receipts for incoming records are posted back only after quarantine or
  rejection was persisted locally;
- the Bearer token comes from a caller-supplied provider, is sent only to
  the configured base URL, and is never logged or stored by this module;
- redirects are refused, response sizes are capped, and a metadata-only
  outbox (no record bodies) fails closed instead of advancing the cursor.

Peer contract (see the treaty annex):

    GET  /sik/outbox?after=<cursor>
         -> {"cursor": int, "messages": [{"cursor": int, "record": {...}}]}
    POST /sik/inbox    body: one sik-swarm-record/1 object
         -> {"receipt": sik-swarm-receipt/2 object}
    POST /sik/receipts body: one sik-swarm-receipt/2 object -> 2xx
    POST /sik/revocations body: one sik-swarm-revocation/1 object -> 2xx

Revocation records (decision D-G6) are signed by the applying cell over the
canonical body without ``signature`` and verified with the treaty peer key.
Applying one locally is the monotonic ``install_treaty(revoked=True)`` path;
this module only creates, verifies and transports the record.
"""

from __future__ import annotations

import contextlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from sik.crypto import Ed25519Root

from .mailbox import Cell, canonical_bytes

REVOCATION_FORMAT = "sik-swarm-revocation/1"
MAX_RESPONSE_BYTES = 1_048_576
MAX_MESSAGES_PER_POLL = 100

# (method, path, body_bytes_or_None) -> (http_status, response_bytes)
Transport = Callable[[str, str, Optional[bytes]], Tuple[int, bytes]]


class AdapterError(RuntimeError):
    """Transport or peer-contract failure; local treaty state is unchanged
    except for records already persisted by the core receive path."""


class UrllibTransport:
    """Bearer-authenticated HTTPS transport with redirects refused.

    ``token_provider`` is called per request so a rotated or surrogate
    credential is picked up without storing it here. Plain HTTP is accepted
    only for loopback test servers.
    """

    def __init__(self, base_url: str, token_provider: Callable[[], str], *,
                 timeout: float = 15.0, max_response_bytes: int = MAX_RESPONSE_BYTES):
        parsed = urllib.parse.urlparse(base_url)
        loopback = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and loopback):
            raise ValueError("peer base URL must be https (http only for loopback tests)")
        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("peer base URL must name a host without embedded credentials")
        self.base_url = base_url.rstrip("/")
        self.token_provider = token_provider
        self.timeout = timeout
        self.max_response_bytes = max_response_bytes

    def __call__(self, method: str, path: str, body: Optional[bytes]) -> Tuple[int, bytes]:
        token = self.token_provider()
        if not token:
            raise AdapterError("peer token provider returned no credential")
        request = urllib.request.Request(
            self.base_url + path, data=body, method=method,
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "application/json",
                     "Accept": "application/json"})
        opener = urllib.request.build_opener(_NoRedirect())
        try:
            with opener.open(request, timeout=self.timeout) as response:
                return response.status, response.read(self.max_response_bytes + 1)
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read(self.max_response_bytes + 1)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise AdapterError(f"peer unreachable: {type(exc).__name__}") from None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise AdapterError(f"peer attempted a redirect (HTTP {code}); refusing")


class HttpsPeerAdapter:
    """One cell, one https-peer treaty, one peer gateway."""

    def __init__(self, cell: Cell, treaty_id: str, transport: Transport, *,
                 state_dir: Optional[Path] = None):
        treaty = cell.treaty(treaty_id)  # raises if not installed
        meta = cell.treaty_meta(treaty_id)
        kind = (meta.get("transport") or {}).get("kind", "file-mailbox")
        if kind != "https-peer":
            raise PermissionError(f"treaty {treaty_id} is bound to {kind}, not https-peer")
        self.cell = cell
        self.treaty_id = treaty_id
        self.peer_id = treaty.peer_of(cell.cell_id)
        self.transport = transport
        self.state_dir = Path(state_dir) if state_dir else cell.home / "https_adapter"
        self.state_path = self.state_dir / f"{treaty_id}.json"

    # -- state ---------------------------------------------------------------
    def _state(self) -> Dict[str, Any]:
        if self.state_path.exists():
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
            if state.get("treaty_id") != self.treaty_id:
                raise AdapterError("adapter state belongs to another treaty")
            return state
        return {"treaty_id": self.treaty_id, "peer_id": self.peer_id,
                "cursor": 0, "peer_receipts": {}, "revocations": []}

    def _save_state(self, state: Dict[str, Any]) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            self.state_dir.chmod(0o700)
        tmp = self.state_path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(json.dumps(state, sort_keys=True, ensure_ascii=False).encode("utf-8"))
        os.replace(tmp, self.state_path)

    @property
    def cursor(self) -> int:
        return int(self._state().get("cursor", 0))

    def peer_receipt(self, message_id: str) -> Optional[dict]:
        receipt = self._state().get("peer_receipts", {}).get(message_id)
        if receipt is None:
            return None
        return self.cell.verify_peer_receipt(receipt, treaty_id=self.treaty_id,
                                             expected_message_id=message_id)

    # -- transport helpers -----------------------------------------------------
    def _request_json(self, method: str, path: str,
                      body: Optional[dict] = None) -> Dict[str, Any]:
        raw = canonical_bytes(body) if body is not None else None
        status, payload = self.transport(method, path, raw)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise AdapterError("peer response larger than adapter limit")
        if status in (401, 403):
            raise AdapterError(f"peer refused the credential (HTTP {status})")
        if not 200 <= status < 300:
            raise AdapterError(f"peer returned HTTP {status} for {method} {path.split('?')[0]}")
        if not payload:
            return {}
        try:
            data = json.loads(payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise AdapterError("peer response is not JSON") from None
        if not isinstance(data, dict):
            raise AdapterError("peer response is not a JSON object")
        return data

    # -- outgoing --------------------------------------------------------------
    def send_approved(self, message_id: str, approver: str) -> Dict[str, Any]:
        """Release one manually approved pending record to the peer inbox.

        Approval and limits are enforced by the core before any network
        call. The peer receipt must verify against the treaty peer key and
        name this message; anything else is reported, not stored as proof.
        """
        released = self.cell.release_approved(message_id, approver)
        if released["treaty_id"] != self.treaty_id:
            raise AdapterError("pending record belongs to another treaty")
        data = self._request_json("POST", "/sik/inbox", released["record"])
        receipt = data.get("receipt")
        if not isinstance(receipt, dict):
            raise AdapterError("peer inbox response carries no receipt object")
        checked = self.cell.verify_peer_receipt(
            receipt, treaty_id=self.treaty_id, expected_message_id=message_id)
        if not checked["verified"]:
            raise AdapterError("peer receipt does not verify against the treaty peer key")
        state = self._state()
        state.setdefault("peer_receipts", {})[message_id] = receipt
        self._save_state(state)
        return {"message_id": message_id, "treaty_id": self.treaty_id,
                "peer_id": self.peer_id, "receipt": checked}

    def resend_released(self, message_id: str) -> Dict[str, Any]:
        """Re-deliver an already approved record from the sent log.

        Crash recovery only: no new approval is recorded and the peer inbox
        must be idempotent on ``message_id``. A stored verified receipt
        short-circuits the network call.
        """
        existing = self.peer_receipt(message_id)
        if existing is not None and existing["verified"]:
            return {"message_id": message_id, "treaty_id": self.treaty_id,
                    "peer_id": self.peer_id, "receipt": existing, "resent": False}
        record = None
        for entry in self.cell.sent(self.treaty_id):
            if entry["message_id"] == message_id:
                record = entry.get("record")
                break
        if record is None:
            raise FileNotFoundError(f"no released record {message_id} in the sent log")
        data = self._request_json("POST", "/sik/inbox", record)
        receipt = data.get("receipt")
        if not isinstance(receipt, dict):
            raise AdapterError("peer inbox response carries no receipt object")
        checked = self.cell.verify_peer_receipt(
            receipt, treaty_id=self.treaty_id, expected_message_id=message_id)
        if not checked["verified"]:
            raise AdapterError("peer receipt does not verify against the treaty peer key")
        state = self._state()
        state.setdefault("peer_receipts", {})[message_id] = receipt
        self._save_state(state)
        return {"message_id": message_id, "treaty_id": self.treaty_id,
                "peer_id": self.peer_id, "receipt": checked, "resent": True}

    # -- incoming --------------------------------------------------------------
    def poll_once(self) -> List[Dict[str, Any]]:
        """Fetch new peer records, quarantine them, post receipts back.

        The cursor advances per message only after ``receive_record`` has
        persisted quarantine/rejection locally. A failure mid-batch keeps
        the cursor at the last persisted message; re-delivery is idempotent
        in the core. Receipt posting failure does not roll back quarantine:
        the receipt is returned in the result for a later retry.
        """
        state = self._state()
        cursor = int(state.get("cursor", 0))
        data = self._request_json("GET", f"/sik/outbox?after={cursor}")
        messages = data.get("messages")
        if messages is None:
            raise AdapterError(
                "peer outbox carries no record bodies (metadata only); "
                "refusing to advance the cursor")
        if not isinstance(messages, list) or len(messages) > MAX_MESSAGES_PER_POLL:
            raise AdapterError("peer outbox messages must be a bounded list")
        results: List[Dict[str, Any]] = []
        for item in messages:
            if not isinstance(item, dict) or not isinstance(item.get("record"), dict) \
                    or not isinstance(item.get("cursor"), int):
                raise AdapterError("peer outbox item lacks cursor or record object")
            if item["cursor"] <= cursor:
                raise AdapterError("peer outbox cursor did not advance")
            raw = canonical_bytes(item["record"])
            result = self.cell.receive_record(raw, treaty_id=self.treaty_id,
                                              transport="https-peer")
            receipt_posted = False
            receipt_error = None
            if result.receipt is not None:
                try:
                    self._request_json("POST", "/sik/receipts", result.receipt)
                    receipt_posted = True
                except AdapterError as exc:
                    receipt_error = str(exc)
            cursor = item["cursor"]
            state["cursor"] = cursor
            self._save_state(state)
            results.append({
                "cursor": cursor, "message_id": result.message_id,
                "status": result.status, "issues": list(result.issues),
                "flags": list(result.flags), "receipt": result.receipt,
                "receipt_posted": receipt_posted, "receipt_error": receipt_error})
        return results

    # -- revocation (D-G6) -------------------------------------------------------
    def make_revocation(self, reason: str, *, at: Optional[int] = None) -> Dict[str, Any]:
        body = {"format": REVOCATION_FORMAT, "treaty_id": self.treaty_id,
                "revoking_cell": self.cell.cell_id, "peer_id": self.peer_id,
                "reason": reason[:500], "at": int(at if at is not None else time.time())}
        body["signature"] = self.cell._sign(body)
        return body

    def verify_revocation(self, record: dict) -> bool:
        if not isinstance(record, dict) or record.get("format") != REVOCATION_FORMAT:
            return False
        if record.get("treaty_id") != self.treaty_id \
                or record.get("revoking_cell") != self.peer_id \
                or record.get("peer_id") != self.cell.cell_id:
            return False
        treaty = self.cell.treaty(self.treaty_id)
        root = Ed25519Root(bytes.fromhex(treaty.cells[self.peer_id]["public_key"]))
        body = {k: v for k, v in record.items() if k != "signature"}
        return root.verify(body, record.get("signature", ""))

    def send_revocation(self, reason: str) -> Dict[str, Any]:
        """Create, store and post a signed revocation record.

        Local enforcement stays with the founder: stop polling and install
        the revoked treaty copy (monotonic) on this side, rotate the token.
        """
        record = self.make_revocation(reason)
        self._request_json("POST", "/sik/revocations", record)
        state = self._state()
        state.setdefault("revocations", []).append(record)
        self._save_state(state)
        return record


