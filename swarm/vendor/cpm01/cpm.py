"""CPM-01 v0.1. Local, offline advisory scheduler. Python 3.12."""
import json
import math
import sys
import time
from pathlib import Path


def number(x, low=0, high=1e12):
    if type(x) not in (int, float) or not low <= x <= high or not math.isfinite(x):
        raise ValueError(f"Invalid measurement: {x!r}")
    return x


def label(x):
    if not isinstance(x, str) or not x.strip():
        raise ValueError("Missing identifier")
    return x


def key(node, role):
    return json.dumps([label(node["id"]), label(node["model"]), label(role)])


def observation(stats, verified, joules=None):
    """Use one completed Ollama ChatStats instance per job."""
    if type(verified) is not bool:
        raise ValueError("Independent verdict required")
    return dict(seconds=number(stats.total_seconds, 1e-9),
                tokens=number(stats.eval_count), verified=verified,
                joules=None if joules is None else number(joules, 1e-9))


def learn(memory, node, role, event):
    """Update only with trusted local results. No peer import."""
    k = key(node, role)
    if type(event["verified"]) is not bool:
        raise ValueError("Boolean verdict required")
    seconds = number(event["seconds"], 1e-9)
    energy = event.get("joules")
    if energy is not None:
        number(energy, 1e-9)
    old = memory.get(k, {})
    row = dict(old)
    for field, value in (("quality", float(event["verified"])),
                         ("seconds", seconds), ("joules", energy)):
        if value is not None:
            row[field] = .75 * old[field] + .25 * value if field in old else value
    row["count"] = old.get("count", 0) + 1
    memory[k] = row


def propose(job, nodes, allowed, memory, now=None, mode="adaptive"):
    """allowed is a local set of (node, model, role). No implied grant."""
    if mode not in ("fixed", "load", "adaptive", "bounded"):
        raise ValueError("Unknown mode")
    now = time.time() if now is None else number(now)
    role = label(job["role"])
    need = number(job["extra_mib"])
    if type(job["private"]) is not bool:
        raise ValueError("Explicit data scope required")
    excluded, ranking = {}, []
    seen = set()
    for node in nodes:
        ident = label(node["id"])
        model = label(node["model"])
        if ident in seen:
            raise ValueError("Duplicate worker ID")
        seen.add(ident)
        reason = None
        if (ident, model, role) not in allowed or node.get("veto") is not False:
            reason = "policy"
        elif job["private"] and node.get("local") is not True:
            reason = "private"
        elif not 0 <= now - number(node["timestamp"]) <= 30:
            reason = "stale_or_future"
        elif number(node["free_mib"]) < need:
            reason = "memory"
        elif role not in node["profiles"]:
            reason = "role"
        if reason:
            excluded[ident] = reason
            continue
        prior = node["profiles"][role]
        hist = memory.get(key(node, role), {}) if mode in ("adaptive","bounded") else {}
        # Shrink early estimates toward the calibrated profile.
        weight = min(1, number(hist.get("count", 0)) / 5)
        def estimate(field, minimum, maximum=1e12):
            base = number(prior[field], minimum, maximum)
            recent = number(hist.get(field, base), minimum, maximum)
            return (1-weight)*base + weight*recent
        q = estimate("quality", 0, 1)
        seconds = estimate("seconds", 1e-9)
        joules = estimate("joules", 1e-9)
        wait = number(node["wait_s"])
        eta = wait + seconds
        if mode == "bounded" and eta > number(job["max_eta_s"], 1e-9):
            excluded[ident] = "eta"
            continue
        score = {"fixed": -len(ranking), "load": -eta,
                 "adaptive": q / (1 + eta/30 + joules/3000)}["adaptive" if mode == "bounded" else mode]
        ranking.append(dict(id=ident, model=model, score=score,
                            expected_s=eta, quality=q, estimated_j=joules))
    ranking.sort(key=lambda r: -r["score"])
    return dict(status="PROPOSAL" if ranking else "DEFER",
                candidate=ranking[0]["id"] if ranking else None,
                ranking=ranking, excluded=excluded, role=role, mode=mode)


def run(data, now=None):
    return propose(data["job"], data["nodes"], {tuple(a) for a in data["allowed"]},
                   data.get("memory", {}), now, data.get("mode", "adaptive"))


if __name__ == "__main__":
    demo = sys.argv[1:] == ["--demo"]
    if not demo and len(sys.argv) != 2:
        sys.exit("python cpm.py --demo | python cpm.py snapshot.json")
    path = Path(__file__).with_name("example.json") if demo else Path(sys.argv[1])
    print(json.dumps(run(json.loads(path.read_text(encoding="utf-8")),
                         1000 if demo else None), indent=2, allow_nan=False))
