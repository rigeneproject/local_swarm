"""Node registry: the ecosystem map (charter §7) and the legitimacy check of SIK-I0."""

from __future__ import annotations

from typing import Dict, List

from .types import Node, NodeStatus, Provenance


class RegistryError(ValueError):
    """Raised when a node or endpoint fails the legitimacy rule (SIK-I0)."""


class NodeRegistry:
    def __init__(self) -> None:
        self._nodes: Dict[str, Node] = {}

    def validate(self, node: Node) -> None:
        if node.provenance == Provenance.X:
            raise RegistryError(f"SIK-I0: node {node.node_id} is reachable without authorisation; never admitted")
        if node.provenance == Provenance.P1:
            ref = node.licence_ref or {}
            if not ref.get("url") or not ref.get("snapshot_sha256"):
                raise RegistryError(f"SIK-I0: declared-open node {node.node_id} needs licence_ref.url and snapshot_sha256")
        if node.provenance == Provenance.P0:
            parent = self._nodes.get(node.via or "")
            if parent is None or parent.provenance < Provenance.P1 or parent.status == NodeStatus.REVOKED:
                raise RegistryError(f"SIK-I0: anonymous node {node.node_id} must be reached via a registered P1+ node")
        if node.node_id in self._nodes:
            raise RegistryError(f"node {node.node_id} already registered")

    def add(self, node: Node) -> None:
        self.validate(node)
        self._nodes[node.node_id] = node

    def get(self, node_id: str) -> Node:
        if node_id not in self._nodes:
            raise RegistryError(f"unknown node {node_id}")
        return self._nodes[node_id]

    def check_endpoint(self, endpoint: str) -> Node:
        """Every transport must call this before contacting an address: only registered, non-revoked endpoints."""
        for n in self._nodes.values():
            if n.endpoint == endpoint and n.status != NodeStatus.REVOKED:
                return n
        raise RegistryError(f"SIK-I0: endpoint {endpoint} is not a registered legitimate node")

    def check_url(self, url: str) -> Node:
        """Like `check_endpoint`, for HTTP paths under a registered base endpoint (catalogue APIs).

        The URL must equal a registered endpoint or extend it at a path or query boundary, so
        `https://api.example/boxes/1` passes for base `https://api.example` but
        `https://api.example.evil.net/` does not.
        """
        for n in self._nodes.values():
            base = n.endpoint.rstrip("/")
            if n.status == NodeStatus.REVOKED:
                continue
            if url == n.endpoint or url == base or (url.startswith(base) and url[len(base)] in "/?"):
                return n
        raise RegistryError(f"SIK-I0: url {url} is not under a registered legitimate endpoint")

    def nodes(self) -> List[Node]:
        return list(self._nodes.values())

    def children_of(self, node_id: str) -> List[Node]:
        return [n for n in self._nodes.values() if n.via == node_id]
