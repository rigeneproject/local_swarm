"""Catalogue-only discovery of declared-open IoT sources (charter §7.2, §14.2; invariant SIK-I9).

Design alias (non-normative, §11): the *bot di ricerca web-IoT* for *assimilazione organismica*.

What it does: it reads public catalogues whose operators publish device lists *for reuse*
(open-data portals, citizen-science networks, W3C WoT Thing Description directories), screens
each entry, ranks the survivors against gaps in the ecosystem map, and leaves them as
**proposals**. Nothing is registered until the founder signs an adoption, and nothing is admitted
except through `Kernel.admit` afterwards.

What it never does: port scans, scan-index searches (Shodan, Censys and the like), direct
contact with a device found in a catalogue, or use of credentials found anywhere. Network access
is injected as `fetch`, which must call `registry.check_url` first (see
`transport/http_catalog.py`); this module has no network code of its own.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

from .canonical import sha256_canonical

from .crypto import envelope
from .ecosystem_map import build_map
from .types import Function, Node, NodeStatus, Provenance

Fetch = Callable[[str], Any]

CREDENTIAL_KEYS = ("password", "passwd", "pwd", "passphrase", "username", "login", "token", "apikey", "api_key", "secret")
PERSONAL_HINTS = ("location", "position", "gps", "camera", "image", "video", "audio", "microphone", "occupancy", "presence", "face")
ALLOWED_SCHEMES = ("https", "mqtts", "wss", "coaps")


@dataclass(frozen=True)
class CatalogSpec:
    """A public catalogue the founder has chosen to read. Its terms are snapshotted at registration."""

    catalog_id: str
    endpoint: str  # API base URL; every request and every P0 entry endpoint must lie under it
    operator: str
    licence_name: str
    licence_url: str
    parser: str  # key into PARSERS
    queries: Tuple[str, ...]  # paths (with query strings) appended to `endpoint`
    data_classes: Tuple[str, ...] = ("environmental",)
    # Paged catalogues (OGC SensorThings `@iot.nextLink`): how many pages one run may read. A next
    # link is followed only if it stays under `endpoint`; 1 means the first page only.
    max_pages: int = 1
    # Request headers the operator asks for (see transport/http_catalog.ALLOWED_EXTRA_HEADERS):
    # names from an allowlist, plain token values, never personal data or credentials.
    request_headers: Tuple[Tuple[str, str], ...] = ()

    def node(self, snapshot_sha256: str, retrieved: str) -> Node:
        """The registry entry for the catalogue itself: declared-open (P1), terms on record."""
        return Node(
            self.catalog_id, self.endpoint, Provenance.P1, Function.AFFERENT,
            licence_ref={"name": self.licence_name, "url": self.licence_url,
                         "snapshot_sha256": snapshot_sha256, "retrieved": retrieved},
            data_classes=self.data_classes, attested=False,
        )


# ---------------------------------------------------------------------------- parsers
# Each parser maps one catalogue response to raw candidates. They read only fields the
# operator publishes for reuse; they never follow links to devices.

def _cand(spec: CatalogSpec, entry_id: str, title: str, endpoint: str, raw: Any, *,
          provenance: Provenance = Provenance.P0, personal: bool = False,
          data_classes: Optional[Tuple[str, ...]] = None, licence: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    return {
        "candidate_id": f"{spec.catalog_id}:{entry_id}",
        "catalog_id": spec.catalog_id,
        "entry_id": str(entry_id),
        "title": str(title)[:120],
        "endpoint": endpoint,
        "provenance": provenance.name,
        "via": spec.catalog_id if provenance == Provenance.P0 else None,
        "function": Function.AFFERENT.value,
        "data_classes": list(data_classes or spec.data_classes),
        "personal_data": personal,
        # P0 entries inherit the catalogue's declaration; a P1 entry (its own operator) must carry its own.
        "licence": licence if provenance != Provenance.P0 else {"name": spec.licence_name, "url": spec.licence_url, "scope": "catalogue"},
        "raw": raw,
    }


def parse_opensensemap(spec: CatalogSpec, data: Any) -> List[Dict[str, Any]]:
    out = []
    for box in data if isinstance(data, list) else []:
        if not isinstance(box, dict) or "_id" not in box:
            continue
        exposure = str(box.get("exposure", "")).lower()
        out.append(_cand(spec, box["_id"], box.get("name", ""), f'{spec.endpoint.rstrip("/")}/boxes/{box["_id"]}', box,
                         personal=exposure in ("indoor", "mobile")))
    return out


def parse_sensor_community(spec: CatalogSpec, data: Any) -> List[Dict[str, Any]]:
    out, seen = [], set()
    for rec in data if isinstance(data, list) else []:
        sensor = rec.get("sensor") if isinstance(rec, dict) else None
        if not isinstance(sensor, dict) or "id" not in sensor or sensor["id"] in seen:
            continue
        seen.add(sensor["id"])
        indoor = str((rec.get("location") or {}).get("indoor", 0)) in ("1", "true", "True")
        stype = ((sensor.get("sensor_type") or {}).get("name")) or "sensor"
        out.append(_cand(spec, sensor["id"], stype, f'{spec.endpoint.rstrip("/")}/airrohr/v1/sensor/{sensor["id"]}/', rec,
                         personal=indoor))
    return out


def parse_wot_directory(spec: CatalogSpec, data: Any) -> List[Dict[str, Any]]:
    """W3C WoT Thing Descriptions. A Thing is its own operator, so it needs its own licence link (P1)."""
    out = []
    for td in data if isinstance(data, list) else []:
        if not isinstance(td, dict) or "id" not in td:
            continue
        lic = next((l for l in td.get("links", []) if isinstance(l, dict) and l.get("rel") == "license"), None)
        names = " ".join(list((td.get("properties") or {}).keys()) + [str(td.get("@type", ""))]).lower()
        out.append(_cand(spec, td["id"], td.get("title", ""), str(td.get("base", "")), td,
                         provenance=Provenance.P1, personal=any(h in names for h in PERSONAL_HINTS),
                         data_classes=("wot",),
                         licence={"name": lic.get("title", ""), "url": lic.get("href", ""), "scope": "thing"} if lic else None))
    return out


PRIVATE_HINTS = ("privat", "private", "wallbox", "home")


def parse_ogc_sensorthings(spec: CatalogSpec, data: Any) -> List[Dict[str, Any]]:
    """OGC SensorThings API (v1.0/v1.1) `Things` collection: `{"value": [...], "@iot.nextLink": ...}`.

    The catalogue operator publishes each Thing for reuse under the catalogue's licence, so entries
    are P0 and reached through the catalogue (`/Things(<id>)`). Things whose name or properties
    suggest a private installation are flagged as possibly personal.
    """
    out = []
    things = data.get("value") if isinstance(data, dict) else None
    for thing in things if isinstance(things, list) else []:
        if not isinstance(thing, dict) or "@iot.id" not in thing:
            continue
        tid = thing["@iot.id"]
        if not isinstance(tid, (int, str)) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", str(tid)):
            continue  # ids are interpolated into a URL: accept only plain tokens
        ref = str(tid) if isinstance(tid, int) else "'" + str(tid) + "'"
        text = (str(thing.get("name", "")) + " " + str(thing.get("description", "")) + " "
                + str(thing.get("properties") or "")).lower()
        out.append(_cand(spec, tid, thing.get("name", ""), f'{spec.endpoint.rstrip("/")}/Things({ref})', thing,
                         personal=any(h in text for h in PRIVATE_HINTS)))
    return out


def parse_digitraffic_geojson(spec: CatalogSpec, data: Any) -> List[Dict[str, Any]]:
    """Fintraffic Digitraffic station lists: a GeoJSON FeatureCollection with integer `id`s.

    Only stations the operator reports as in collection (`collectionStatus` "GATHERING") become
    entries; the rest are listed infrastructure that produces no data. Road weather stations
    describe infrastructure, not people, so entries are not flagged as personal.
    """
    out = []
    features = data.get("features") if isinstance(data, dict) and data.get("type") == "FeatureCollection" else None
    for f in features if isinstance(features, list) else []:
        if not isinstance(f, dict):
            continue
        sid, props = f.get("id"), f.get("properties") or {}
        if isinstance(sid, bool) or not isinstance(sid, int) or sid < 0:
            continue  # ids go into a URL: integers only
        if not isinstance(props, dict) or props.get("collectionStatus") != "GATHERING":
            continue
        path = spec.queries[0].split("?", 1)[0].rstrip("/") if spec.queries else ""
        out.append(_cand(spec, sid, props.get("name", ""), f'{spec.endpoint.rstrip("/")}{path}/{sid}', f))
    return out


def next_page(spec: CatalogSpec, data: Any) -> Optional[str]:
    """The `@iot.nextLink` of a SensorThings page, if it stays under the catalogue endpoint."""
    link = data.get("@iot.nextLink") if isinstance(data, dict) else None
    base = spec.endpoint.rstrip("/")
    if isinstance(link, str) and link.startswith(base) and link[len(base):][:1] in ("/", "?"):
        return link
    return None


PARSERS: Dict[str, Callable[[CatalogSpec, Any], List[Dict[str, Any]]]] = {
    "opensensemap": parse_opensensemap,
    "sensor_community": parse_sensor_community,
    "wot_directory": parse_wot_directory,
    "ogc_sensorthings": parse_ogc_sensorthings,
    "digitraffic_geojson": parse_digitraffic_geojson,
}


# ---------------------------------------------------------------------------- screening
def _has_credentials(obj: Any) -> bool:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if any(c in str(k).lower() for c in CREDENTIAL_KEYS) and v not in (None, "", [], {}):
                return True
            if _has_credentials(v):
                return True
    elif isinstance(obj, list):
        return any(_has_credentials(v) for v in obj)
    return False


LOCAL_SUFFIXES = (".localhost", ".local", ".lan", ".internal", ".intranet", ".home", ".home.arpa", ".corp", ".private")
NUMERIC_LABEL = re.compile(r"^(0x[0-9a-f]+|[0-9]+)$")


def _host_problem(host: str) -> Optional[str]:
    """Reject hosts that point at local networks or encode a raw IP (audit F9). Nothing is resolved."""
    if not host:
        return "endpoint has no host"
    try:
        ipaddress.ip_address(host)
        return "bare IP endpoint (scan-index pattern; no operator declaration)"
    except ValueError:
        pass
    if host == "localhost" or host.endswith(LOCAL_SUFFIXES):
        return "local-network endpoint"
    labels = host.split(".")
    if len(labels) == 1:
        return "single-label host (local name)"
    if all(NUMERIC_LABEL.match(l) for l in labels):
        return "numeric host (an IP in decimal, octal or hex form)"
    for i in range(len(labels) - 3):  # wildcard-DNS names like 10.0.0.1.nip.io embed an IP
        if all(l.isdigit() for l in labels[i:i + 4]):
            return "host embeds an IP address (wildcard DNS)"
    return None


def screen(cand: Dict[str, Any], spec: CatalogSpec) -> Optional[str]:
    """Return the rejection reason, or None if the entry may become a proposal."""
    if _has_credentials(cand["raw"]):
        return "credentials present in entry (SIK-I0: never use default or leaked credentials)"
    parts = urlsplit(cand["endpoint"])
    if parts.username or parts.password:
        return "credentials embedded in endpoint URL"
    if parts.scheme not in ALLOWED_SCHEMES:
        return f"unencrypted or unsupported scheme {parts.scheme or '(none)'}"
    host = (parts.hostname or "").rstrip(".").lower()
    reason = _host_problem(host)
    if reason:
        return reason
    base = spec.endpoint.rstrip("/")
    if cand["provenance"] == Provenance.P0.name and not (cand["endpoint"].startswith(base) and cand["endpoint"][len(base):][:1] in ("/", "?")):
        return "anonymous entry must be reached through its catalogue, not contacted directly"
    lic = cand.get("licence") or {}
    if not lic.get("url"):
        return "no open-data declaration (licence link) for this entry"
    return None


# ---------------------------------------------------------------------------- the bot
@dataclass
class DiscoveryBot:
    kernel: Any
    fetch: Fetch
    catalogs: Dict[str, CatalogSpec]
    max_proposals: int = 10
    pending: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def run(self, now: int) -> Dict[str, Any]:
        """One discovery pass. Changes no registry state; writes `discovery_*` notes to the ledger."""
        registry = self.kernel.registry
        known = {n.endpoint for n in registry.nodes()}
        rejected: Dict[str, int] = {}
        survivors: List[Dict[str, Any]] = []
        skipped_catalogs: Dict[str, str] = {}
        for cid, spec in sorted(self.catalogs.items()):
            try:
                node = registry.get(cid)
            except Exception:
                skipped_catalogs[cid] = "catalogue not registered"
                continue
            if node.status == NodeStatus.REVOKED or node.provenance < Provenance.P1 or node.endpoint != spec.endpoint:
                skipped_catalogs[cid] = "catalogue revoked, below P1, or endpoint differs from registry"
                continue
            for q in spec.queries:
                url: Optional[str] = spec.endpoint.rstrip("/") + q
                pages = 0
                while url is not None and pages < max(1, spec.max_pages):
                    data = self.fetch(url)
                    pages += 1
                    url = next_page(spec, data)
                    survivors.extend(self._screen_page(spec, data, known, rejected))

        ranked = self.rank(survivors)[: self.max_proposals]
        self.pending = {}
        for c in ranked:
            c = {k: v for k, v in c.items() if k != "raw"} | {"raw_sha256": sha256_canonical(c["raw"])}
            c["digest"] = sha256_canonical(c)
            self.pending[c["candidate_id"]] = c
        summary = {
            "catalogs": sorted(self.catalogs), "skipped_catalogs": skipped_catalogs,
            "screened": len(survivors) + sum(rejected.values()), "rejected": dict(sorted(rejected.items())),
            "proposals": [{"candidate_id": c["candidate_id"], "digest": c["digest"], "score": c["score"]}
                          for c in self.pending.values()],
        }
        self.kernel.note("discovery_run", summary, now)
        return summary

    @staticmethod
    def _screen_page(spec: CatalogSpec, data: Any, known: set, rejected: Dict[str, int]) -> List[Dict[str, Any]]:
        out = []
        for cand in PARSERS[spec.parser](spec, data):
            reason = screen(cand, spec)
            if reason is None and cand["endpoint"] in known:
                reason = "already registered"
            if reason:
                rejected[reason] = rejected.get(reason, 0) + 1
                continue
            out.append(cand)
        return out

    def rank(self, cands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Prefer entries that fill gaps in the ecosystem map; penalise personal data."""
        m = build_map(self.kernel)
        covered = set(m["data_class_coverage"])
        free = set(m["gaps"]["functions_with_free_slots"])
        for c in cands:
            score = 0.0
            score += 1.0 if set(c["data_classes"]) - covered else 0.0
            score += 0.5 if c["function"] in free else 0.0
            score += 0.25 if c["provenance"] == Provenance.P1.name else 0.0
            score -= 0.5 if c["personal_data"] else 0.0
            c["score"] = score
        return sorted(cands, key=lambda c: (-c["score"], c["candidate_id"]))

    def adoption_body(self, candidate_id: str, licence_snapshot_sha256: Optional[str] = None) -> Dict[str, str]:
        """What the founder signs to adopt a proposal: this system, this candidate digest and, for
        entries with their own licence, the licence snapshot hash (audit F15)."""
        cand = self.pending[candidate_id]
        return envelope("discovery_adopt", self.kernel.self_record.system_id, candidate_id,
                        {"digest": cand["digest"], "licence_snapshot_sha256": licence_snapshot_sha256})

    def adopt(self, candidate_id: str, founder_signature: str, now: int,
              licence_snapshot_sha256: Optional[str] = None, retrieved: Optional[str] = None) -> Node:
        """Register a proposal as a candidate node. Requires the founder's signature over its digest.

        P1 entries (own licence) also need the founder's snapshot of that licence page. The node
        starts NOT_ADMITTED; integration still goes through `Kernel.admit`, one depth at a time.
        """
        cand = self.pending.get(candidate_id)
        if cand is None:
            raise KeyError(f"no pending proposal {candidate_id}")
        if not self.kernel.verify_founder(self.adoption_body(candidate_id, licence_snapshot_sha256), founder_signature):
            self.kernel.note("discovery_adopt_refused", {"candidate_id": candidate_id, "reason": "bad founder signature"}, now)
            raise PermissionError("adoption not signed by root key")
        licence_ref = {"name": cand["licence"]["name"], "url": cand["licence"]["url"], "scope": cand["licence"]["scope"]}
        if cand["provenance"] == Provenance.P1.name:
            licence_ref.update({"snapshot_sha256": licence_snapshot_sha256 or "", "retrieved": retrieved or ""})
        node = Node(
            node_id=candidate_id, endpoint=cand["endpoint"], provenance=Provenance[cand["provenance"]],
            claimed_function=Function(cand["function"]), licence_ref=licence_ref, via=cand["via"],
            data_classes=tuple(cand["data_classes"]), personal_data=cand["personal_data"],
        )
        self.kernel.register(node, now)  # registry rules (SIK-I0) still apply here
        self.kernel.note("discovery_adopt", {"candidate_id": candidate_id, "digest": cand["digest"]}, now)
        del self.pending[candidate_id]
        return node


# ---------------------------------------------------------------------------- starting catalogues
# Operators and licences as stated on their sites; the founder must snapshot each terms page
# (registry rule for P1) before the catalogue can be registered. Verify before first use.
# Revised from the catalogue scout report of 2026-12-07 (charter §18):
# - openSenseMap: the PDDL-1.0 statement is on the senseBox page, not on the API docs; full box
#   records (no `minimal=true`) so each entry lists its sensors.
# - Sensor.Community: DbCL-1.0, not ODbL. The founder confirmed on 2026-12-07 that the footer of
#   https://sensor.community/en/ links "DB Contents License" to the DbCL 1.0 text. The `box=`
#   filter replaces `area=`, as the operator asks.
STARTING_CATALOGS: Dict[str, CatalogSpec] = {
    "cat-opensensemap": CatalogSpec(
        "cat-opensensemap", "https://api.opensensemap.org", "openSenseMap (reedu GmbH / Univ. Münster)",
        "PDDL-1.0 (stated by operator; verify)", "https://sensebox.github.io/en/osem",
        "opensensemap", ("/boxes?bbox=12.40,41.85,12.60,41.95&format=json",),
    ),
    "cat-sensor-community": CatalogSpec(
        "cat-sensor-community", "https://data.sensor.community", "Sensor.Community (OK Lab Stuttgart)",
        "DbCL-1.0 (stated by operator)", "https://sensor.community/en/",
        "sensor_community", ("/airrohr/v1/filter/box=41.85,12.40,41.95,12.60",),
    ),
    # Hamburg Urban Data Platform (OGC SensorThings v1.1, FROST server run by LGV). The licence is
    # per dataset, so each dataset is its own catalogue entry (founder decision 3 of the scout report).
    # This one: public EV charging sites, one Thing per site, one Datastream per charging point. The
    # Things are selected through their Datastreams' `serviceName`, as in the operator's own links
    # (MetaVer 07302A1A-3250-4F0F-9F6E-96C508288D03). Attribution required by DL-DE-BY-2.0:
    # "Freie und Hansestadt Hamburg, Behörde für Wirtschaft und Innovation".
    "cat-hamburg-e-charging": CatalogSpec(
        "cat-hamburg-e-charging", "https://iot.hamburg.de/v1.1",
        "Freie und Hansestadt Hamburg (BWAI; Urban Data Platform, LGV)",
        "DL-DE-BY-2.0 (stated by operator; attribution: Freie und Hansestadt Hamburg, Behörde für Wirtschaft und Innovation)",
        "https://suche.transparenz.hamburg.de/dataset/elektro-ladestandorte-hamburg40",
        "ogc_sensorthings",
        ("/Things?$filter=Datastreams/properties/serviceName%20eq%20%27HH_STA_E-Ladestationen%27"
         "&$expand=Locations,Datastreams($expand=ObservedProperty)&$top=100",),
        data_classes=("mobility", "energy"),
        max_pages=20,
    ),
    # Fintraffic Digitraffic road weather stations (Finland). CC BY 4.0 for all Fintraffic open data,
    # stated on the terms-of-service page with the required attribution string. v2 station list
    # (v1 is removed after 2027-04-13). The operator requires gzip and recommends `Digitraffic-User`,
    # which must carry no personal data. Cameras are deliberately not included (founder decision pending).
    "cat-fintraffic-weather": CatalogSpec(
        "cat-fintraffic-weather", "https://tie.digitraffic.fi", "Fintraffic (Digitraffic)",
        "CC-BY-4.0 (stated by operator; attribution: Source: Fintraffic / digitraffic.fi, license CC 4.0 BY)",
        "https://www.digitraffic.fi/en/terms-of-service/",
        "digitraffic_geojson", ("/api/weather/v2/stations",),
        data_classes=("environmental", "road-weather"),
        request_headers=(("Digitraffic-User", "SIK-discovery"),),
    ),
}

# Wording each terms page must contain for `transport.terms.fetch_terms` to accept the snapshot.
# Licence URLs rather than link text where possible: they survive translation and rewording.
# None: no confirmed wording yet, so the founder must pass one explicitly.
TERMS_PHRASES: Dict[str, Optional[str]] = {
    "cat-opensensemap": "Public Domain Dedication and License",
    "cat-sensor-community": "opendatacommons.org/licenses/dbcl/1-0",
    "cat-hamburg-e-charging": "govdata.de/dl-de/by-2-0",
    "cat-fintraffic-weather": "Source: Fintraffic / digitraffic.fi, license CC 4.0 BY",
}

# Upstream sources to watch for API, response-format or terms changes before each run (charter §18).
# openSenseMap is being rewritten (openSenseMap/openSenseMap, which still defaults to the legacy API
# host); a format change would make the parser return nothing, which mapping runs flag as drift.
CATALOG_UPSTREAMS: Dict[str, Tuple[str, ...]] = {
    "cat-opensensemap": (
        "https://github.com/openSenseMap/openSenseMap",
        "https://github.com/sensebox/openSenseMap-API/releases",
        "https://docs.opensensemap.org/",
    ),
    "cat-sensor-community": ("https://github.com/opendata-stuttgart",),
    # The dataset id ends in a version number (…hamburg40): a new version means a new terms URL,
    # and the old page may disappear, which makes the terms snapshot fail closed.
    "cat-hamburg-e-charging": (
        "https://suche.transparenz.hamburg.de/dataset/elektro-ladestandorte-hamburg40",
        "https://metaver.de/trefferanzeige?docuuid=07302A1A-3250-4F0F-9F6E-96C508288D03",
        "https://metaver.de/trefferanzeige?docuuid=19A339AE-FD6E-4551-9AD7-F9624C8A55FF",
    ),
    "cat-fintraffic-weather": (
        "https://www.digitraffic.fi/en/terms-of-service/",
        "https://www.digitraffic.fi/en/road-traffic/",
        "https://www.digitraffic.fi/en/support/instructions/",
        "https://tie.digitraffic.fi/swagger/",
    ),
}
