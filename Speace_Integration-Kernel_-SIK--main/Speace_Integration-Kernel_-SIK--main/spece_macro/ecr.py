"""SIK-ECR-01. Offline planning over synthetic data, with no kernel handle."""
import hashlib
import json
import re
from pathlib import Path

UNITS = {"cpu_seconds", "storage_mib", "cost_cents"}
CHECKS = {"messages": "replay", "memory": "append", "catalogue": "provenance",
          "twin": "accounting", "dispatch": "capacity"}
SYSTEMS = {"sensory", "nervous", "cognitive", "memory", "metabolic", "immune", "motor"}
STATES = {"candidate", "latent", "suspended", "revoked"}
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ecr.json"


def require(condition, field):
    if not condition:
        raise ValueError(f"Invalid ECR field: {field}")


def fields(obj, keys):
    require(isinstance(obj, dict) and obj.keys() == set(keys.split()), keys)


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,63}", value)


def identifiers(items):
    require(isinstance(items, list) and all(map(identifier, items))
            and len(items) == len(set(items)), "identifiers")


def resources(values):
    require(isinstance(values, dict) and values.keys() == UNITS and
            all(type(n) is int and n >= 0 for n in values.values()), "resources")


def validate(data):
    fields(data, "experiment roles budget available mission_order capabilities")
    require(data["experiment"] == "SIK-ECR-01", "experiment")
    fields(data["roles"], "proposer verifier human_reviewer")
    identifiers(list(data["roles"].values()))
    resources(data["budget"])
    identifiers(data["available"])
    identifiers(data["mission_order"])
    require(isinstance(data["capabilities"], list), "capabilities")
    registry = {}
    for item in data["capabilities"]:
        fields(item, "id system maturity status technologies requires needs check evidence")
        key = item["id"]
        require(identifier(key) and key in CHECKS and key not in registry, "id")
        require(item["check"] == CHECKS[key], "check")
        require(identifier(item["system"]) and item["system"] in SYSTEMS, "system")
        require(identifier(item["status"]) and item["status"] in STATES, "status")
        require(item["maturity"] in tuple(f"C{i}" for i in range(8)), "maturity")
        require(identifier(item["evidence"]), "evidence")
        identifiers(item["technologies"])
        identifiers(item["requires"])
        require(item["technologies"] and key not in item["requires"], "descriptor")
        resources(item["needs"])
        registry[key] = item
    require(set(data["mission_order"]) == registry.keys() == CHECKS.keys(), "mission_order")
    return registry


def simulate(data):
    registry = validate(data)
    remaining = data["budget"].copy()
    available = set(data["available"])
    # Suspension and revocation override even a stale inventory.
    available.difference_update(key for key, item in registry.items()
                                if item["status"] != "candidate")
    results = []
    for key in data["mission_order"]:
        item = registry[key]
        missing = sorted(set(item["requires"]) - available)
        deficits = {unit: n - remaining[unit] for unit, n in item["needs"].items()
                    if n > remaining[unit]}
        if item["status"] != "candidate":
            outcome = item["status"]
        elif key in available:
            outcome = "present"
        elif item["maturity"] in ("C0", "C1"):
            outcome = "research"
        elif missing or deficits:
            outcome = "blocked"
        else:
            outcome = "proposed"
            for unit, n in item["needs"].items():
                remaining[unit] -= n
        results.append(dict(id=key, outcome=outcome, missing=missing, deficits=deficits,
                            estimate=item["needs"].copy(), check=item["check"],
                            evidence=item["evidence"], maturity=item["maturity"]))
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return dict(experiment=data["experiment"], scenario_sha256=digest, synthetic=True,
                roles=data["roles"].copy(), results=results, remaining=remaining,
                verification="pending", human_review="pending", authorises_execution=False)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def load_scenario(path=EXAMPLE):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", default=EXAMPLE)
    try:
        print(json.dumps(simulate(load_scenario(parser.parse_args().scenario)), indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
