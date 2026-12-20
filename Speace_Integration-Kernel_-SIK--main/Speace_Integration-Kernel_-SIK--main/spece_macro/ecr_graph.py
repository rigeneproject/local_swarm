"""SIK-ECR-02. Counterfactual plans for the five synthetic ECR-01 capabilities."""
import json

from .ecr import EXAMPLE, fields, identifier, identifiers, load_scenario, require, resources, validate

GRAPH = EXAMPLE.with_name("ecr_graph.json")
STATES = {"latent", "proposable", "experimental", "authorized", "suspended", "revoked"}


def normalized(value):
    return type(value) in (float, int) and 0 <= value <= 1


def dependencies(registry):
    """Edges point from prerequisite to consumer. Report all cyclic vertices."""
    edges = {k: [] for k in registry}
    for child, item in registry.items():
        for parent in item["requires"]:
            if parent in edges:
                edges[parent].append(child)
    reach = {}
    for key in edges:
        seen = set()
        queue = list(edges[key])
        while queue:
            node = queue.pop()
            if node not in seen:
                seen.add(node)
                queue.extend(edges[node])
        reach[key] = sorted(seen)
    return edges, reach, sorted(k for k in reach if k in reach[k])


def check_model(base, model, edges):
    fields(model, "experiment states factors probabilities nodes cases")
    require(model["experiment"] == "SIK-ECR-02", "experiment")
    for field in ("states", "factors"):
        fields(model[field], " ".join(edges))
    for state in model["states"].values():
        require(identifier(state) and state in STATES, "state")
    for factors in model["factors"].values():
        fields(factors, "U M F E C R")
        require(all(map(normalized, factors.values())), "factors")
    probs = model["probabilities"]
    fields(probs, " ".join(k for k in edges if edges[k]))
    for key, values in probs.items():
        fields(values, " ".join(edges[key]))
        require(all(map(normalized, values.values())), "probability")
    for name in ("nodes", "cases"):
        require(isinstance(model[name], dict) and model[name], name)
        identifiers(list(model[name]))
    nodes = model["nodes"]
    for node in nodes.values():
        fields(node, "provides share")
        identifiers(node["provides"])
        resources(node["share"])
    require({k for n in nodes.values() for k in n["provides"]} == set(base["available"]),
            "inventory")
    for unit, total in base["budget"].items():
        require(sum(n["share"][unit] for n in nodes.values()) == total, "node shares")
    for case in model["cases"].values():
        fields(case, "lost percent")
        identifiers(case["lost"])
        require(set(case["lost"]) <= nodes.keys(), "lost")
        require(type(case["percent"]) is int and 0 <= case["percent"] <= 1000, "percent")


def scenario(base, model, registry, case, potential):
    live = [n for k, n in model["nodes"].items() if k not in case["lost"]]
    budget = {u: sum(n["share"][u] for n in live) * case["percent"] // 100
              for u in base["budget"]}
    present = {k for n in live for k in n["provides"]}
    order = base["mission_order"]
    factors = model["factors"]
    states = {k: model["states"][k] if v["status"] == "candidate" else v["status"]
              for k, v in registry.items()}
    for k in order:
        if states[k] in ("latent", "suspended", "revoked"):
            present.discard(k)
    eligible = [k for k in order if states[k] in ("proposable", "experimental")
                and registry[k]["maturity"] not in ("C0", "C1") and k not in present]

    def inspect(k, known, balance):
        item = registry[k]
        deps = set(item["requires"])
        deficits = {u: n - balance[u] for u, n in item["needs"].items() if n > balance[u]}
        return dict(satisfied=sorted(deps & known), missing=sorted(deps - known),
                    deficits=deficits)

    def options(path, balance):
        for k in eligible:
            if k in path:
                continue
            check = inspect(k, present.union(path), balance)
            if not check["missing"] and not check["deficits"]:
                yield k, {u: n - registry[k]["needs"][u] for u, n in balance.items()}

    def plan(path, balance):
        return dict(steps=path, remaining=balance,
                    utility=round(sum(factors[k]["U"] for k in path), 6))

    def enumerate_plans(path, balance):
        choices = list(options(path, balance))
        if not choices:
            yield plan(path, balance)
        for k, after in choices:
            yield from enumerate_plans(path + [k], after)

    def score(k):
        f = factors[k]
        deps = set(registry[k]["requires"])
        d = len(deps & present) / len(deps) if deps else 1
        return f["U"] * f["M"] * f["F"] * d * f["E"] / (1 + f["C"] + f["R"])

    scores = {k: round(score(k), 8) for k in order}
    comparisons = {}
    for name, weights in (("static", dict.fromkeys(order, 0)),
                          ("formula", scores), ("dependency", potential)):
        path, balance = [], budget
        while choices := list(options(path, balance)):
            k, balance = max(choices, key=lambda pair: weights[pair[0]])
            path.append(k)
        comparisons[name] = plan(path, balance)

    # Keep one representative ordering per feasible maximal set.
    unique = {}
    for candidate in enumerate_plans([], budget):
        unique.setdefault(tuple(sorted(candidate["steps"])), candidate)
    plans = sorted(unique.values(), key=lambda p: (-len(p["steps"]), -p["utility"], p["steps"]))
    initial = {k: inspect(k, present, budget) for k in order}
    blocked_by = {}
    for k in eligible:
        for missing in initial[k]["missing"]:
            blocked_by.setdefault(missing, []).append(k)
    return dict(budget=budget, present=sorted(present), states=states, initial=initial,
                bottlenecks=blocked_by, formula=scores, comparison=comparisons, roadmaps=plans)


def analyze(base, model):
    registry = validate(base)
    edges, reach, cycles = dependencies(registry)
    check_model(base, model, edges)
    potential = {k: round(sum(model["factors"][j]["U"] * model["probabilities"][k][j]
                              for j in children), 8) for k, children in edges.items()}
    cases = {} if cycles else {name: scenario(base, model, registry, case, potential)
                               for name, case in model["cases"].items()}
    return dict(experiment="SIK-ECR-02", synthetic=True, authorises_execution=False,
                edges=edges, descendants=reach, cyclic_nodes=cycles,
                enabling_potential=potential, cases=cases)


if __name__ == "__main__":
    print(json.dumps(analyze(load_scenario(), load_scenario(GRAPH)), indent=2, sort_keys=True))
