"""SIK-FED-MAP: compare complete synthetic inventories, with no transport."""
from datetime import date
import json

from .ecr import EXAMPLE, fields, identifier, identifiers, load_scenario, require

MAP = EXAMPLE.with_name("fed_map.json")
KINDS = ("single-agent", "framework", "platform", "swarm", "cognitive-system",
         "laboratory", "federation", "hybrid", "agent-economy")
CONTROLS = "signed proposal-only quarantine exit local-gate audit"
ARCH = "agents memory scheduler tools runtime protocols objectives governance"


def day(value):
    require(isinstance(value, str) and len(value) == 10, "date")
    parsed = date.fromisoformat(value)
    require(parsed.isoformat() == value, "ISO date")
    return parsed


def validate_system(record, observed):
    fields(record, "operator jurisdiction kind source architecture controls terms risks status offers")
    for key in ("operator", "jurisdiction", "terms"):
        require(identifier(record[key]), key)
    require(record["kind"] in KINDS, "kind")
    require(record["status"] in ("discovered", "documented", "assessed", "proposed",
                                 "excluded", "quarantine"), "status")
    source = record["source"]
    fields(source, "type ref")
    require(source["type"] in ("official", "opt-in") and identifier(source["ref"]), "source")
    fields(record["architecture"], ARCH)
    require(all(map(identifier, record["architecture"].values())), "architecture")
    fields(record["controls"], CONTROLS)
    require(all(v in ("yes", "no", "unknown") for v in record["controls"].values()), "controls")
    identifiers(record["risks"])
    offers = record["offers"]
    require(isinstance(offers, dict), "offers")
    identifiers(list(offers))
    for offer in offers.values():
        fields(offer, "level evidence reviewed_on reviewers expires")
        require(offer["level"] in ("E0", "E1", "E2", "E3", "E4"), "level")
        require(identifier(offer["evidence"]), "evidence")
        reviewed = day(offer["reviewed_on"])
        require(reviewed <= observed and reviewed < day(offer["expires"]), "evidence dates")
        reviewers = offer["reviewers"]
        identifiers(reviewers)
        require(not {record["operator"], "unknown"}.intersection(reviewers), "reviewer")
        require(len(reviewers) >= {"E3": 1, "E4": 2}.get(offer["level"], 0), "reviewers")


def blockers(record, offer, at):
    reasons = []
    if record["kind"] not in ("swarm", "laboratory", "cognitive-system", "federation", "hybrid"):
        reasons.append("not-composite")
    if record["status"] not in ("assessed", "proposed"):
        reasons.append("status")
    for key in ("operator", "jurisdiction", "terms"):
        if record[key] == "unknown":
            reasons.append(key)
    if record["risks"]:
        reasons.append("open-risks")
    reasons.extend(sorted(k for k, v in record["controls"].items() if v != "yes"))
    if offer["level"] not in ("E3", "E4"):
        reasons.append("unverified")
    if at >= day(offer["expires"]):
        reasons.append("stale")
    return reasons


def inventory(records, at):
    require(isinstance(records, dict), "records")
    identifiers(list(records))
    result = {}
    for key, record in records.items():
        validate_system(record, at)
        result[key] = {cap: blockers(record, offer, at) for cap, offer in record["offers"].items()}
    return result


def compare(data):
    fields(data, "experiment synthetic previous current")
    require(data["synthetic"] is True and data["experiment"] == "SIK-FED-MAP", "synthetic")
    old, new = data["previous"], data["current"]
    for snapshot in (old, new):
        fields(snapshot, "date records")
    before, after = day(old["date"]), day(new["date"])
    require(before < after, "chronology")
    a, b = old["records"], new["records"]
    prior, current = inventory(a, before), inventory(b, after)
    changes = {}
    for key in sorted(a.keys() | b.keys()):
        if key not in a:
            changes[key] = ["added"]
        elif key not in b:
            changes[key] = ["no-longer-observed"]
        else:
            changed = sorted(k for k in a[key] if a[key][k] != b[key][k])
            if prior[key] != current[key]:
                changed.append("eligibility")
            if changed:
                changes[key] = changed
    return dict(experiment="SIK-FED-MAP", synthetic=True, as_of=new["date"],
                changes=changes, blockers=current, contact_authorized=False,
                authorises_execution=False)


if __name__ == "__main__":
    print(json.dumps(compare(load_scenario(MAP)), indent=2, sort_keys=True))
