"""Ecosystem map: a read-only, hashable view of what one SIK instance is connected to (charter §7, §14.1).

Design alias (non-normative, §11): *mappatura organismica IoT_speace*. The map is derived from
the registry and the `Self` body schema; it has no write path, so nothing can be added to the
system by editing the map. Discovery and connected agents read it to see where coverage is missing.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List

from .canonical import sha256_canonical

from .types import Function, NodeStatus

ACTIVE = (NodeStatus.QUARANTINE, NodeStatus.MEMBER)


def build_map(kernel) -> Dict[str, Any]:
    """Snapshot of nodes by function and depth, reach-through edges, coverage and gaps."""
    nodes = sorted(kernel.registry.nodes(), key=lambda n: n.node_id)
    schema = kernel.self_record.body_schema
    trust = {n.node_id: round(kernel.policy.trust(n), 6) for n in nodes}

    functions: Dict[str, Dict[str, Any]] = {}
    for f in Function:
        active = [n for n in nodes if n.claimed_function == f and n.status in ACTIVE]
        limits = schema.get(f.value, {"max_depth": -1, "max_nodes": 0})
        by_depth: Dict[str, List[str]] = {}
        for n in active:
            by_depth.setdefault(str(n.depth), []).append(n.node_id)
        functions[f.value] = {
            "max_depth": limits.get("max_depth", -1),
            "max_nodes": limits.get("max_nodes", 0),
            "active": len(active),
            "free_slots": max(0, limits.get("max_nodes", 0) - len(active)),
            "by_depth": by_depth,
        }

    covered = Counter(dc for n in nodes if n.status in ACTIVE for dc in n.data_classes)
    snapshot = {
        "system_id": kernel.self_record.system_id,
        "self_version": kernel.self_record.version,
        "policy_hash": kernel.policy.policy_hash(),
        "nodes": [
            {
                "node_id": n.node_id,
                "function": n.claimed_function.value,
                "provenance": n.provenance.name,
                "status": n.status.value,
                "depth": n.depth,
                "trust": trust[n.node_id],
                "via": n.via,
                "data_classes": list(n.data_classes),
                "personal_data": n.personal_data,
            }
            for n in nodes
        ],
        "edges": [{"from": n.via, "to": n.node_id, "kind": "reached_through"} for n in nodes if n.via],
        "functions": functions,
        "data_class_coverage": dict(sorted(covered.items())),
        "gaps": {
            "functions_without_members": sorted(f for f, v in functions.items()
                                                if v["max_depth"] >= 0 and v["active"] == 0),
            "functions_with_free_slots": sorted(f for f, v in functions.items() if v["free_slots"] > 0),
        },
    }
    snapshot["map_sha256"] = sha256_canonical(snapshot)
    return snapshot


def to_mermaid(snapshot: Dict[str, Any]) -> str:
    """Render the map as a Mermaid graph (one subgraph per function) for reports."""
    lines = ["graph LR", f'  SELF(["{snapshot["system_id"]} v{snapshot["self_version"]}"])']
    for f in Function:
        members = [n for n in snapshot["nodes"] if n["function"] == f.value]
        if not members:
            continue
        lines.append(f"  subgraph {f.value}")
        for n in members:
            label = f'{n["node_id"]}<br/>{n["provenance"]} d{n["depth"]} {n["status"]}'
            lines.append(f'    {_mid(n["node_id"])}["{label}"]')
        lines.append("  end")
    for n in snapshot["nodes"]:
        if n["status"] == NodeStatus.REVOKED.value:
            continue
        src = _mid(n["via"]) if n["via"] else "SELF"
        lines.append(f'  {src} --> {_mid(n["node_id"])}')
    return "\n".join(lines) + "\n"


def _mid(node_id: str) -> str:
    return "n_" + "".join(c if c.isalnum() else "_" for c in node_id)
