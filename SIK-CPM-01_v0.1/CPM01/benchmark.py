"""Paired synthetic replay. Profiles are assumptions, not hardware results."""
from pathlib import Path
import json
import random
from cpm import learn, propose


def replay(seed, mode):
    data = json.loads(Path(__file__).with_name("example.json").read_text())
    nodes = data["nodes"]
    allowed = {tuple(x) for x in data["allowed"]}
    rng = random.Random(seed)
    busy = [0., 0.]
    memory = {}
    pending = []
    ok = energy = 0
    latency = []
    for i in range(240):
        t = i*8
        # Both counterfactual outcomes drawn before any decision.
        outcomes = []
        for j, node in enumerate(nodes):
            node.update(timestamp=t, wait_s=max(0, busy[j]-t))
            duration = (8,13)[j]*rng.uniform(.8,1.2)
            if 80 <= i < 160 and j == 0:
                duration *= 2
            quality = (.86,.75)[j] if i < 120 else (.55,.90)[j]
            outcomes.append(dict(seconds=duration, verified=rng.random()<quality,
                                 joules=duration*(180,80)[j]))
        choice = propose(data["job"], nodes, allowed, memory, t, mode)["candidate"]
        if choice is None:
            raise RuntimeError("DEFER in replay, report separately")
        j = next(j for j,n in enumerate(nodes) if n["id"] == choice)
        event = outcomes[j]
        busy[j] = max(t,busy[j])+event["seconds"]
        latency.append(busy[j]-t)
        ok += event["verified"]
        energy += event["joules"]
        # Feedback must only become visible when the task has finished.
        pending.append((busy[j], j, event))
        for end, worker, result in sorted(pending, key=lambda p:p[0]):
            if end <= t+8:
                learn(memory, nodes[worker], "review", result)
        pending[:] = [p for p in pending if p[0] > t+8]
    return [ok, energy/3600000, ok*3600000/energy, sorted(latency)[227]]


if __name__ == "__main__":
    from statistics import mean
    print("mode,mean_verified_of_240,mean_kwh,mean_verified_per_kwh,mean_p95_seconds")
    for mode in ("fixed","load","adaptive","bounded"):
        runs = [replay(seed, mode) for seed in range(30)]
        print(mode, *(round(mean(col),4) for col in zip(*runs)), sep=",")
