"""Snapshot of a catalogue's terms page, the founder's step before registering it (charter §18).

The registry refuses a P1 node without a licence snapshot hash. This helper produces that hash
from the operator's own page, with the same limits as catalogue reads:

- HTTPS only; redirects only to the same host (a terms page that moves elsewhere is re-checked by
  the founder, not followed);
- size cap, timeout, the SIK User-Agent;
- optional `phrase`: the licence wording expected on the page. If it is missing the snapshot is
  refused, so a maintenance page or a changed licence never gets registered silently.

Run it inside an `EgressGuard(..., extra_urls=[url])` so the page is the only extra destination.
"""

from __future__ import annotations

import hashlib
import urllib.request
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

from .http_catalog import USER_AGENT


class TermsError(ValueError):
    """The terms page could not be snapshotted as required."""


class _SameHostRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, host: str):
        self._host = host

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urlsplit(newurl)
        if parts.scheme != "https" or (parts.hostname or "").lower() != self._host:
            raise TermsError(f"terms page redirects off {self._host} ({newurl}); check it by hand")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_terms(url: str, phrase: Optional[str] = None, *, max_bytes: int = 2_000_000, timeout_s: float = 20.0,
                contact_log: Optional[List[Dict[str, Any]]] = None) -> Tuple[bytes, str]:
    """Return (body, sha256 hex) of the terms page at `url`."""
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise TermsError(f"terms page must be an https URL: {url!r}")
    opener = urllib.request.build_opener(_SameHostRedirects(parts.hostname.lower()))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with opener.open(req, timeout=timeout_s) as resp:
        body = resp.read(max_bytes + 1)
    if len(body) > max_bytes:
        raise TermsError(f"terms page exceeds {max_bytes} bytes")
    if phrase is not None and phrase.lower() not in body.decode("utf-8", "replace").lower():
        raise TermsError(f"expected licence wording {phrase!r} not found on {url}")
    digest = hashlib.sha256(body).hexdigest()
    if contact_log is not None:
        contact_log.append({"terms_snapshot": url, "bytes": len(body), "sha256": digest})
    return body, digest
