"""One catalogue-mapping run of a SIK node against a public, declared-open catalogue (charter §18).

    python scripts/run_catalogue_mapping.py --catalog cat-opensensemap --out runs/osm-rome
    python scripts/run_catalogue_mapping.py --catalog cat-opensensemap --bbox 9.10,45.40,9.30,45.55 --out runs/osm-milan
    python scripts/run_catalogue_mapping.py --catalog cat-opensensemap --fixture tests/fixtures/opensensemap_boxes.json --out runs/offline

What a run does, in order:

1. derives a mapping profile from `SPEACE_CELL_V0_4` (only this catalogue) and builds a kernel
   with an *ephemeral* root key: the run can propose, it can never adopt or admit anything;
2. activates the egress guard (proxy-aware: `--proxy env` by default, so `HTTPS_PROXY` is honoured
   and the CONNECT target is checked) with the terms page as the only extra destination;
3. snapshots the terms page, refusing it unless the expected licence wording is on it;
4. registers the catalogue as a P1 node with that snapshot, reads it through `CatalogFetcher`,
   and runs one `DiscoveryBot` pass;
5. writes `ledger.jsonl`, `licence_snapshot.html`, `summary.json` and `report.md` to `--out`.

Privacy: raw catalogue responses are never written. Entries the catalogue flags as possibly
personal (openSenseMap indoor/mobile boxes, Sensor.Community indoor sensors) are counted only:
their ids, names and positions appear nowhere, not even in the ledger. Positions of the other
entries are reported on a coarse 0.05° grid.

`--fixture` reads a saved catalogue response instead of the network; the guard stays active with
an empty allowlist, so a fixture run proves the script makes no contact at all.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import http.client
import json
import os
import sys
import time
import urllib.error
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik import SPEACE_CELL_V0_4, DiscoveryBot  # noqa: E402
from sik.canonical import sha256_canonical  # noqa: E402
from sik.discovery import PARSERS, STARTING_CATALOGS, TERMS_PHRASES, CatalogSpec  # noqa: E402
from sik.registry import RegistryError  # noqa: E402
from transport.egress import EgressDenied, EgressGuard  # noqa: E402
from transport.http_catalog import CatalogFetcher  # noqa: E402
from transport.terms import TermsError, fetch_terms  # noqa: E402

GRID = 0.05  # degrees; about 5 km, coarse enough not to locate a single household
FIXTURE_TERMS = b"fixture run: no terms page fetched\n"


class MappingBot(DiscoveryBot):
    """DiscoveryBot that drops possibly-personal entries before ranking, so their ids never reach
    the proposals or the ledger. Only their count is kept."""

    personal_withheld: int = 0

    def rank(self, cands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        self.personal_withheld = sum(1 for c in cands if c["personal_data"])
        return super().rank([c for c in cands if not c["personal_data"]])


def parse_bbox(text: str) -> Tuple[float, float, float, float]:
    """`min_lon,min_lat,max_lon,max_lat` (the GeoJSON order)."""
    parts = [float(x) for x in text.split(",")]
    if len(parts) != 4 or not (-180 <= parts[0] < parts[2] <= 180 and -90 <= parts[1] < parts[3] <= 90):
        raise argparse.ArgumentTypeError("bbox must be min_lon,min_lat,max_lon,max_lat")
    return parts[0], parts[1], parts[2], parts[3]


def queries_for(spec: CatalogSpec, bbox: Optional[Tuple[float, float, float, float]]) -> Tuple[str, ...]:
    if bbox is None:
        return spec.queries
    w, s, e, n = bbox
    if spec.parser == "opensensemap":
        return (f"/boxes?bbox={w},{s},{e},{n}&format=json",)
    if spec.parser == "sensor_community":
        return (f"/airrohr/v1/filter/box={s},{w},{n},{e}",)
    if spec.parser == "ogc_sensorthings":
        # Keep the catalogue's own selection ($filter on the dataset) and add a spatial clause.
        poly = f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"
        geo = f"st_within(Locations/location,geography'{poly}')"
        out = []
        for q in spec.queries:
            if "$filter=" in q:
                head, _, rest = q.partition("$filter=")
                flt, amp, tail = rest.partition("&")
                out.append(f"{head}$filter={quote('(')}{flt}{quote(') and ')}{quote(geo)}{amp}{tail}")
            else:
                out.append(q + ("&" if "?" in q else "?") + "$filter=" + quote(geo))
        return tuple(out)
    # digitraffic_geojson: the station list has no spatial filter; one request covers Finland.
    raise SystemExit(f"--bbox is not supported for parser {spec.parser}")


def position(spec: CatalogSpec, raw: Any) -> Optional[Tuple[float, float]]:
    """(lon, lat) of an entry, if the catalogue publishes one."""
    try:
        if spec.parser == "opensensemap":
            lon, lat = raw["currentLocation"]["coordinates"][:2]
        elif spec.parser == "sensor_community":
            lon, lat = raw["location"]["longitude"], raw["location"]["latitude"]
        elif spec.parser == "ogc_sensorthings":
            lon, lat = raw["Locations"][0]["location"]["coordinates"][:2]
        elif spec.parser == "digitraffic_geojson":
            lon, lat = raw["geometry"]["coordinates"][:2]
        else:
            return None
        return float(lon), float(lat)
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def phenomena(spec: CatalogSpec, raw: Any) -> List[str]:
    # EGK-E4: observed labels are capped data, never free-form instructions.
    if spec.parser == "opensensemap":
        values = [str(s.get("title", "?")) for s in raw.get("sensors") or [] if isinstance(s, dict)]
    elif spec.parser == "sensor_community":
        values = [str(v.get("value_type", "?")) for v in raw.get("sensordatavalues") or [] if isinstance(v, dict)]
    elif spec.parser == "ogc_sensorthings":
        values = [str((d.get("ObservedProperty") or {}).get("name") or d.get("name", "?"))
                  for d in raw.get("Datastreams") or [] if isinstance(d, dict)]
    else:
        values = []
    return [value[:120] for value in values]


def aggregate(spec: CatalogSpec, responses: List[Any]) -> Dict[str, Any]:
    """Counts only. Possibly-personal entries contribute to `personal_flagged` and nothing else."""
    total, personal, grid, phen = 0, 0, Counter(), Counter()
    for data in responses:
        for cand in PARSERS[spec.parser](spec, data):
            total += 1
            if cand["personal_data"]:
                personal += 1
                continue
            pos = position(spec, cand["raw"])
            if pos:
                lon, lat = pos
                grid[f"{(lat // GRID) * GRID:.2f},{(lon // GRID) * GRID:.2f}"] += 1
            phen.update(set(phenomena(spec, cand["raw"])))
    nonempty = any((isinstance(d, list) and d) or (isinstance(d, dict) and (d.get("value") or d.get("features")))
                   for d in responses)
    return {"entries": total, "personal_flagged": personal, "parser_drift": nonempty and total == 0,
            "grid_cells": dict(sorted(grid.items())), "phenomena": dict(phen.most_common(20))}


def write_report(out: Path, s: Dict[str, Any]) -> None:
    agg, run = s["aggregate"], s["discovery"]
    lines = [
        f"# Catalogue mapping run: {s['catalog_id']}",
        "",
        f"- Mode: {s['mode']}; started {s['started_utc']}",
        f"- Profile `{s['profile_id']}` ({s['profile_sha256'][:16]}), policy {s['policy_hash'][:16]}",
        f"- Terms: {s['licence']['name']} — {s['licence']['url']}",
        f"  snapshot sha256 `{s['licence']['snapshot_sha256']}`" + (f", wording checked: \"{s['licence']['phrase']}\"" if s['licence']['phrase'] else ""),
        f"- Queries: " + ", ".join(f"`{q}`" for q in s["queries"]),
        f"- Ledger: {s['ledger']['entries']} entries, chain {'verified' if s['ledger']['chain_ok'] else 'BROKEN'}, head `{s['ledger']['head'][:16]}`",
        "",
        "## What the catalogue lists",
        "",
        f"- Entries: {agg['entries']} (possibly personal, counted only: {agg['personal_flagged']})",
        *(["- **Parser drift:** the catalogue returned data but the parser found no entries; check `CATALOG_UPSTREAMS` for a format change."] if agg["parser_drift"] else []),
        f"- Screened: {run['screened']}; rejected: " + (", ".join(f"{k} ({v})" for k, v in run["rejected"].items()) or "none"),
        "",
        "| Phenomenon | Entries |",
        "| --- | --- |",
        *[f"| {json.dumps(k, ensure_ascii=False)} | {v} |" for k, v in agg["phenomena"].items()],
        "",
        f"Grid ({GRID}° cells, south-west corner lat,lon → entries, personal-flagged excluded):",
        "",
        "| Cell | Entries |",
        "| --- | --- |",
        *[f"| {k} | {v} |" for k, v in agg["grid_cells"].items()],
        "",
        "## Proposals (founder decides; nothing was adopted)",
        "",
        f"Possibly-personal entries withheld from ranking: {run['personal_withheld']}.",
        "",
        "| Candidate | Score | Digest |",
        "| --- | --- | --- |",
        *[f"| `{p['candidate_id']}` | {p['score']} | `{p['digest'][:16]}` |" for p in run["proposals"]],
        "",
        "## Contacts",
        "",
        *[f"- `{json.dumps(c, sort_keys=True)}`" for c in s["contacts"]],
        "",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def classify_failure(exc: BaseException) -> Dict[str, Any]:
    """Name the layer that failed, so a failed run says whether to fix the proxy, the server side
    or SIK itself. Never includes response bodies; messages are truncated."""
    inner = exc
    if isinstance(exc, urllib.error.URLError) and not isinstance(exc, urllib.error.HTTPError) \
            and isinstance(exc.reason, BaseException):
        inner = exc.reason  # urllib wraps the real cause
    msg = str(inner)[:300]
    out: Dict[str, Any] = {"type": type(inner).__name__, "message": msg}
    if isinstance(inner, EgressDenied):
        out["cause"] = "egress-guard"  # SIK refused the contact itself
    elif isinstance(inner, TermsError):
        out["cause"] = "terms"  # page reached, but wording missing, too big, or redirected off-host
    elif isinstance(inner, RegistryError):
        out["cause"] = "registry"
    elif isinstance(inner, urllib.error.HTTPError):
        out.update(cause="server-http-status", http_status=inner.code)
        if inner.headers and inner.headers.get("Retry-After"):
            out["retry_after"] = str(inner.headers.get("Retry-After"))[:40]
    elif isinstance(inner, OSError) and msg.startswith("Tunnel connection failed"):
        out["cause"] = "proxy-refused-tunnel"  # the egress proxy, not the catalogue, said no
        parts = msg.split(":", 1)[1].split() if ":" in msg else []
        if parts and parts[0].isdigit():
            out["proxy_status"] = int(parts[0])
    elif isinstance(inner, (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError)):
        out["cause"] = "connection-closed"  # by the server or by the proxy: compare with the contacts
    elif isinstance(inner, TimeoutError):
        out["cause"] = "timeout"
    elif isinstance(inner, (ValueError, http.client.HTTPException)):
        out["cause"] = "bad-response"  # not JSON, too large, or not HTTP
    else:
        out["cause"] = "other"
    return out


def write_failure_report(out: Path, s: Dict[str, Any]) -> None:
    err = s["error"]
    hints = {
        "proxy-refused-tunnel": "The egress proxy refused the CONNECT. The catalogue was never reached: the host must be allowed by the environment's proxy. Retrying will not help.",
        "server-http-status": "The catalogue answered with an HTTP error status. Retry later (see Retry-After if present).",
        "connection-closed": "The connection was closed without a response. If the tunnel was allowed in the contacts, the server or proxy dropped it (often a slow query).",
        "timeout": "No response in time. Consider a lighter query.",
        "terms": "The terms page did not pass the check. Nothing was registered.",
        "egress-guard": "SIK's own guard refused a contact. Check the registry and the proxy setting.",
    }
    lines = [
        f"# Catalogue mapping run: {s['catalog_id']} — FAILED",
        "",
        f"- Mode: {s['mode']}; started {s['started_utc']}",
        f"- Stage: {s['stage']}",
        f"- Cause: `{err['cause']}` ({err['type']}: {err['message']})",
        *([f"- HTTP status: {err['http_status']}"] if "http_status" in err else []),
        *([f"- Proxy status: {err['proxy_status']}"] if "proxy_status" in err else []),
        *([f"- Retry-After: {err['retry_after']}"] if "retry_after" in err else []),
        f"- Terms snapshot: " + (f"`{s['licence']['snapshot_sha256']}`" if s["licence"]["snapshot_sha256"] else "none"),
        f"- Ledger: {s['ledger']['entries']} entries, chain {'verified' if s['ledger']['chain_ok'] else 'BROKEN'}",
        "",
        hints.get(err["cause"], "See the error above."),
        "",
        "## Contacts",
        "",
        *[f"- `{json.dumps(c, sort_keys=True)}`" for c in s["contacts"]],
        "",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--catalog", required=True, choices=sorted(STARTING_CATALOGS))
    ap.add_argument("--bbox", type=parse_bbox, help="min_lon,min_lat,max_lon,max_lat (default: the catalogue's query)")
    ap.add_argument("--out", required=True, type=Path, help="new or empty directory")
    ap.add_argument("--phrase", help="licence wording the terms page must contain (default: TERMS_PHRASES)")
    ap.add_argument("--proxy", default="env", help='"env" (HTTPS_PROXY, default), "none", or a proxy URL')
    ap.add_argument("--max-proposals", type=int, default=10)
    ap.add_argument("--fixture", type=Path, help="saved catalogue response (JSON); no network")
    args = ap.parse_args(argv)

    out: Path = args.out
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty; each run gets its own directory")
    spec = dataclasses.replace(STARTING_CATALOGS[args.catalog], queries=queries_for(STARTING_CATALOGS[args.catalog], args.bbox))
    phrase = args.phrase if args.phrase is not None else TERMS_PHRASES.get(args.catalog)
    if phrase is None and not args.fixture:
        raise SystemExit(f"no confirmed licence wording for {args.catalog}; check its terms page and pass --phrase")
    out.mkdir(parents=True, exist_ok=True)

    profile = SPEACE_CELL_V0_4.derive(f"{args.catalog}-mapping", "speace-mapping",
                                      catalogs=(args.catalog,), max_proposals=args.max_proposals)
    now = int(time.time())
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Ephemeral root: never stored or printed, so nothing from this run can be adopted later by replay.
    kernel = profile.build_kernel(os.urandom(32), ledger_path=out / "ledger.jsonl", now=now)

    contacts: List[Dict[str, Any]] = []
    responses: List[Any] = []
    proxy = None if (args.fixture or args.proxy == "none") else args.proxy
    extra = () if args.fixture else (spec.licence_url,)
    state: Dict[str, Any] = {"stage": "terms", "terms_sha": None}
    guard = EgressGuard(kernel.registry, contacts, proxy=proxy, extra_urls=extra)
    try:
        run, bot = _run(args, spec, phrase, kernel, guard, contacts, responses, state, out, started, now)
    except Exception as exc:  # report, then exit non-zero; KeyboardInterrupt still propagates
        return _failed(args, spec, phrase, profile, kernel, guard, contacts, state, out, started, now, exc)
    return _succeeded(args, spec, phrase, profile, kernel, guard, contacts, responses, state, out, started, run, bot)


def _run(args, spec, phrase, kernel, guard, contacts, responses, state, out, started, now):
    with guard:
        if args.fixture:
            terms, terms_sha = FIXTURE_TERMS, hashlib.sha256(FIXTURE_TERMS).hexdigest()
            saved = json.loads(args.fixture.read_text(encoding="utf-8"))
            # A paged fixture is {"fixture_pages": [page, page, ...]}, served in order.
            pages = list(saved["fixture_pages"]) if isinstance(saved, dict) and "fixture_pages" in saved else None

            def fetch(url: str) -> Any:
                state["stage"] = f"catalogue page {len(responses) + 1}"
                kernel.registry.check_url(url)  # same gate as the live fetcher
                data = (pages.pop(0) if pages else {"value": []}) if pages is not None else saved
                responses.append(data)
                return data
        else:
            terms, terms_sha = fetch_terms(spec.licence_url, phrase, contact_log=contacts)
            fetcher = CatalogFetcher(kernel.registry, contacts, extra_headers=dict(spec.request_headers))

            def fetch(url: str) -> Any:
                state["stage"] = f"catalogue page {len(responses) + 1}"
                data = fetcher.get_json(url)
                responses.append(data)
                return data

        state["terms_sha"] = terms_sha
        (out / "licence_snapshot.html").write_bytes(terms)
        state["stage"] = "register"
        kernel.register(spec.node(terms_sha, started), now)
        bot = MappingBot(kernel, fetch, {spec.catalog_id: spec}, max_proposals=args.max_proposals)
        run = bot.run(now)
    return run, bot


def _ledger_info(kernel) -> Dict[str, Any]:
    entries = kernel.ledger.entries()
    return {"entries": len(entries), "chain_ok": kernel.ledger.verify_chain(),
            "head": entries[-1]["entry_hash"] if entries else ""}


def _failed(args, spec, phrase, profile, kernel, guard, contacts, state, out, started, now, exc) -> Dict[str, Any]:
    error = classify_failure(exc)
    try:  # the failure itself goes on the record, unless the ledger is what failed
        kernel.note("discovery_run_failed", {"catalog_id": spec.catalog_id, "stage": state["stage"], **error}, now)
    except Exception:
        pass
    summary = {
        "status": "failed", "stage": state["stage"], "error": error,
        "mode": "fixture" if args.fixture else "live",
        "catalog_id": spec.catalog_id, "operator": spec.operator, "started_utc": started,
        "profile_id": profile.profile_id, "profile_sha256": profile.sha256(), "policy_hash": profile.policy.policy_hash(),
        "licence": {"name": spec.licence_name, "url": spec.licence_url, "snapshot_sha256": state["terms_sha"], "phrase": phrase},
        "queries": list(spec.queries), "proxy_used": guard.proxy is not None, "contacts": contacts,
        "ledger": _ledger_info(kernel),
    }
    summary["summary_sha256"] = sha256_canonical(summary)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    write_failure_report(out, summary)
    return summary


def _succeeded(args, spec, phrase, profile, kernel, guard, contacts, responses, state, out, started, run, bot) -> Dict[str, Any]:
    run["personal_withheld"] = bot.personal_withheld
    summary = {
        "status": "ok",
        "mode": "fixture" if args.fixture else "live",
        "catalog_id": spec.catalog_id, "operator": spec.operator, "started_utc": started,
        "profile_id": profile.profile_id, "profile_sha256": profile.sha256(), "policy_hash": profile.policy.policy_hash(),
        "licence": {"name": spec.licence_name, "url": spec.licence_url, "snapshot_sha256": state["terms_sha"], "phrase": phrase},
        "queries": list(spec.queries), "proxy_used": guard.proxy is not None,
        "contacts": contacts, "aggregate": aggregate(spec, responses), "discovery": run,
        "ledger": _ledger_info(kernel),
    }
    summary["summary_sha256"] = sha256_canonical(summary)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    write_report(out, summary)
    return summary


if __name__ == "__main__":
    s = main()
    if s["status"] != "ok":
        e = s["error"]
        print(f"{s['catalog_id']}: FAILED at {s['stage']}: {e['cause']} ({e['type']}: {e['message']})", file=sys.stderr)
        sys.exit(2)
    print(f"{s['catalog_id']}: {s['aggregate']['entries']} entries, {len(s['discovery']['proposals'])} proposals; "
          f"ledger chain {'ok' if s['ledger']['chain_ok'] else 'BROKEN'}")
