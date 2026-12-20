"""SIK-ECR-03: offline single-partner counterfactuals, never operational grants."""
import json

from .ecr import EXAMPLE, fields, identifier, identifiers, load_scenario, require, resources, validate
from .ecr_graph import dependencies
from .fed_map import MAP, blockers, compare, day

MODEL = EXAMPLE.with_name("ecr_fed.json")
FLAGS = ("consent_local", "consent_peer", "gate_local", "gate_peer", "dwell_complete")


def check(data, registry, start):
    fields(data, "experiment synthetic local native goal treaty cases")
    require(data["experiment"] == "SIK-ECR-03" and data["synthetic"] is True, "experiment")
    identifiers(data["native"])
    require(set(data["native"]) <= registry.keys(), "native")
    require(identifier(data["local"]) and identifier(data["goal"]) and data["goal"] in registry, "goal")
    t = data["treaty"]
    names = "id local peer operator terms scope purpose"
    fields(t, names + " starts expires needs revoked " + " ".join(FLAGS))
    require(all(identifier(t[k]) for k in names.split()), "treaty identifiers")
    require(t["peer"] not in (data["local"], "internal") and t["scope"] in registry, "peer/scope")
    require(day(t["starts"]) < day(t["expires"]), "treaty dates")
    require(all(type(t[k]) is bool for k in (*FLAGS, "revoked")), "treaty flags")
    resources(t["needs"])
    require(isinstance(data["cases"], dict) and data["cases"], "cases")
    identifiers(list(data["cases"]))
    for case in data["cases"].values():
        fields(case, "event date cpu_seconds")
        require(day(case["date"]) >= start, "case date")
        require(case["event"] in ("normal", "absent", "deny", "loss", "revoke"), "event")
        require(type(case["cpu_seconds"]) is int and case["cpu_seconds"] >= 0, "cpu")


def treaty_blocks(t, data, record, case):
    at = day(case["date"])
    reasons = [k for k in FLAGS if not t[k]]
    if t["local"] != data["local"] or t["purpose"] != data["goal"]:
        reasons.append("wrong-context")
    if not record or (t["operator"], t["terms"]) != (record["operator"], record["terms"]):
        reasons.append("identity-or-terms")
    if not day(t["starts"]) <= at < day(t["expires"]):
        reasons.append("outside-treaty-window")
    if t["revoked"]:
        reasons.append("revoked")
    if case["event"] != "normal":
        reasons.append(case["event"])
    return reasons


def plan(goal, registry, available, native, budget, provider=None):
    """Postorder traversal counts shared dependencies once. No external delegation."""
    seen, missing, steps = set(), set(), []
    cost = dict.fromkeys(budget, 0)

    def visit(key):
        if key in seen:
            return
        seen.add(key)
        if key not in registry:
            if key not in available:
                missing.add(key)
            return
        item = registry[key]
        if item["status"] != "candidate":
            missing.add(key)
            return
        if key in native:
            return
        if item["maturity"] in ("C0", "C1"):
            missing.add(key)
            return
        for parent in item["requires"]:
            visit(parent)
        remote = provider and provider["scope"] == key
        needs = provider["needs"] if remote else item["needs"]
        for unit in cost:
            cost[unit] += needs[unit]
        steps.append([key, provider["peer"] if remote else "internal"])

    visit(goal)
    deficit = {u: n - budget[u] for u, n in cost.items() if n > budget[u]}
    return dict(steps=steps, cost=cost, missing=sorted(missing), deficit=deficit,
                feasible=not missing and not deficit)


def simulate(base, mapping, data):
    registry = validate(base)
    require(not dependencies(registry)[2], "cyclic dependencies")
    report = compare(mapping)
    check(data, registry, day(report["as_of"]))
    records = mapping["current"]["records"]
    native = set(data["native"]) | (set(base["available"]) & registry.keys())
    t = data["treaty"]
    cases = {}
    for name, case in data["cases"].items():
        budget = dict(base["budget"], cpu_seconds=case["cpu_seconds"])
        denied = treaty_blocks(t, data, records.get(t["peer"]), case)
        peer_record = records.get(t["peer"])
        if not peer_record or t["scope"] not in peer_record["offers"]:
            denied.append("offer-absent")
        offers = []
        provider = None
        for peer, record in records.items():
            for cap, offer in record["offers"].items():
                reasons = blockers(record, offer, day(case["date"]))
                if cap not in registry or registry[cap]["status"] != "candidate":
                    reasons.append("local-policy")
                elif registry[cap]["maturity"] in ("C0", "C1"):
                    reasons.append("research-only")
                match = (peer, cap) == (t["peer"], t["scope"])
                state = "external-observed" if reasons else "federable"
                if match and not reasons and not denied:
                    state, provider = "federated", t
                offers.append(dict(peer=peer, capability=cap, state=state, blockers=reasons))
        args = (data["goal"], registry, base["available"], native, budget)
        local = plan(*args)
        alternative = plan(*args, provider=provider) if provider else None
        if alternative and not any(src == t["peer"] for _, src in alternative["steps"]):
            alternative = None
        cases[name] = dict(budget=budget, offers=offers, treaty_blocks=denied,
                           local=local, cooperative=alternative,
                           partner_dependent=bool(alternative and alternative["feasible"]
                                                  and not local["feasible"]))
    internal = {k: "native" if k in native and v["status"] == "candidate" else "latent"
                for k, v in registry.items()}
    return dict(experiment="SIK-ECR-03", synthetic=True, contact_authorized=False,
                authorises_execution=False, internal=internal, goal=data["goal"], cases=cases)


if __name__ == "__main__":
    result = simulate(load_scenario(), load_scenario(MAP), load_scenario(MODEL))
    print(json.dumps(result, indent=2, sort_keys=True))
