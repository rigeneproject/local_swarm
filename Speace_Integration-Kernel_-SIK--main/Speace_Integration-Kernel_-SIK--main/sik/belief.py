"""Belief stores and the belief channel (charter §4.4; SIK-I4, SIK-I5).

Stores expose only `view()` (a copy). Writes go through `BeliefChannel.propose`, which the kernel
calls after checking the `update_belief` capability. Every applied delta is kept so that the state
can be rebuilt from the base snapshot without the deltas of a revoked source (exact reversibility).
The private `_set_state` is called only from this module; a static probe in the tests checks that.
"""

from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Tuple

RESERVED_STORES = frozenset({"self", "genome"})  # SIK-I6: the genome never changes through this channel
EPS = 1e-9


def kl_divergence(p: Dict[str, float], q: Dict[str, float]) -> float:
    """D_KL(p || q) in nats, with epsilon smoothing on the union of supports."""
    keys = set(p) | set(q)
    zp = sum(p.values()) + EPS * len(keys)
    zq = sum(q.values()) + EPS * len(keys)
    total = 0.0
    for k in keys:
        pk = (p.get(k, 0.0) + EPS) / zp
        qk = (q.get(k, 0.0) + EPS) / zq
        total += pk * math.log(pk / qk)
    return max(0.0, total)


class BeliefStore:
    """kind='distribution': state is a probability map, a delta is the proposed full map, drift = KL.
    kind='kv': state is a key/value map, a delta is a patch (None deletes), drift = share of keys changed."""

    def __init__(self, name: str, kind: str, kappa: float, initial: Dict[str, Any]):
        if name in RESERVED_STORES:
            raise ValueError(f"SIK-I6: '{name}' is reserved; Self changes only through the release chain")
        if kind not in ("distribution", "kv"):
            raise ValueError(f"unknown store kind {kind}")
        self.name = name
        self.kind = kind
        self.kappa = kappa
        self._base = copy.deepcopy(initial)
        self._state = copy.deepcopy(initial)

    def view(self) -> Dict[str, Any]:
        return copy.deepcopy(self._state)

    def next_state(self, state: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
        if self.kind == "distribution":
            return {k: float(v) for k, v in delta.items()}
        new = copy.deepcopy(state)
        for k, v in delta.items():
            if v is None:
                new.pop(k, None)
            else:
                new[k] = v
        return new

    def drift(self, delta: Dict[str, Any]) -> float:
        new = self.next_state(self._state, delta)
        if self.kind == "distribution":
            return kl_divergence(new, self._state)
        keys = set(new) | set(self._state)
        changed = sum(1 for k in keys if new.get(k) != self._state.get(k))
        return changed / max(1, len(self._state))

    def _set_state(self, state: Dict[str, Any]) -> None:
        self._state = state

    def _rebuild(self, deltas: List[Dict[str, Any]]) -> None:
        state = copy.deepcopy(self._base)
        for d in deltas:
            state = self.next_state(state, d)
        self._set_state(state)


class BeliefChannel:
    def __init__(self) -> None:
        self.stores: Dict[str, BeliefStore] = {}
        self._applied: List[Dict[str, Any]] = []
        self._pending: Dict[str, Dict[str, Any]] = {}
        self._staged: Dict[str, Dict[str, Any]] = {}
        self._counter = 0

    def add_store(self, store: BeliefStore) -> None:
        self.stores[store.name] = store

    def stage(self, source: str, store_name: str, delta: Dict[str, Any]) -> Tuple[str, str, float]:
        """Measure a delta without touching any store. Returns (status it will get, delta_id, drift)."""
        if store_name not in self.stores:
            raise KeyError(f"unknown belief store {store_name}")
        store = self.stores[store_name]
        self._counter += 1
        delta_id = f"delta-{self._counter:06d}"
        drift = store.drift(delta)
        status = "applied" if drift <= store.kappa else "pending_governance"
        self._staged[delta_id] = {"delta_id": delta_id, "source": source, "store": store_name,
                                  "delta": copy.deepcopy(delta), "drift": drift, "status": status}
        return status, delta_id, drift

    def commit(self, delta_id: str) -> None:
        """Apply (below threshold) or hold for governance (above). Called only after the ledger entry exists."""
        record = self._staged.pop(delta_id)
        if record.pop("status") == "applied":
            self._apply(record)
        else:
            self._pending[delta_id] = record

    def discard(self, delta_id: str) -> None:
        self._staged.pop(delta_id, None)

    def propose(self, source: str, store_name: str, delta: Dict[str, Any]) -> Tuple[str, str, float]:
        """stage + commit in one step (no ledger in between). Returns (status, delta_id, drift)."""
        status, delta_id, drift = self.stage(source, store_name, delta)
        self.commit(delta_id)
        return status, delta_id, drift

    def approve(self, delta_id: str) -> Dict[str, Any]:
        record = self._pending.pop(delta_id)
        self._apply(record)
        return record

    def pending(self) -> List[Dict[str, Any]]:
        return [copy.deepcopy(r) for r in self._pending.values()]

    def applied(self) -> List[Dict[str, Any]]:
        return [copy.deepcopy(r) for r in self._applied]

    def revert_source(self, source: str) -> List[str]:
        """Drop every delta from `source` (applied or pending) and rebuild the affected stores."""
        removed = [r["delta_id"] for r in self._applied if r["source"] == source]
        removed += [i for i, r in self._pending.items() if r["source"] == source]
        affected = {r["store"] for r in self._applied if r["source"] == source}
        self._applied = [r for r in self._applied if r["source"] != source]
        self._pending = {i: r for i, r in self._pending.items() if r["source"] != source}
        for name in affected:
            self.stores[name]._rebuild([r["delta"] for r in self._applied if r["store"] == name])
        return removed

    def _apply(self, record: Dict[str, Any]) -> None:
        store = self.stores[record["store"]]
        store._set_state(store.next_state(store.view(), record["delta"]))
        self._applied.append(record)
