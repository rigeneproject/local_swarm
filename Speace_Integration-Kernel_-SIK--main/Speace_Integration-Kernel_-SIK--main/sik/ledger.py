"""Append-only hash-chained record of every kernel decision (SIK-I7, extends K7/K14)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .canonical import sha256_canonical

GENESIS = "0" * 64


class Ledger:
    """Only the kernel appends. Optional file mirror in JSON Lines for replication by git (D1)."""

    def __init__(self, path: Optional[Path] = None):
        self._entries: List[Dict[str, Any]] = []
        self._path = Path(path) if path else None
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, kind: str, payload: Dict[str, Any], now: int, policy_hash: str) -> Dict[str, Any]:
        entry = {
            "seq": len(self._entries),
            "ts": now,
            "prev_hash": self._entries[-1]["entry_hash"] if self._entries else GENESIS,
            "kind": kind,
            "policy_hash": policy_hash,
            # Own copy: a caller that later mutates its dict must not rewrite history (charter §18).
            "payload": copy.deepcopy(payload),
        }
        entry["entry_hash"] = sha256_canonical(entry)
        # Durable copy first: an entry exists in memory only if it reached the mirror (fail-closed, SIK-I7).
        if self._path:
            with open(self._path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
                f.flush()
        self._entries.append(entry)
        return entry

    def entries(self, kind: Optional[str] = None) -> List[Dict[str, Any]]:
        return [copy.deepcopy(e) for e in self._entries if kind is None or e["kind"] == kind]

    def verify_chain(self) -> bool:
        prev = GENESIS
        for i, e in enumerate(self._entries):
            body = {k: v for k, v in e.items() if k != "entry_hash"}
            if e["seq"] != i or e["prev_hash"] != prev or sha256_canonical(body) != e["entry_hash"]:
                return False
            prev = e["entry_hash"]
        return True

    def __len__(self) -> int:
        return len(self._entries)
