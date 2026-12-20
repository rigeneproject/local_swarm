"""Phase 2: epigenome restrictions and metabolic budgets as a kernel guard.

The guard can only refuse or count. It never mints capabilities, admits nodes,
changes trust, or widens a profile. A kernel without a guard behaves exactly
as before; a kernel with one fails closed when the signed manifest/epigenome
expires or a restriction/budget would be exceeded.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from sik.crypto import Ed25519Root

from .offline import ValidationResult
from .phase1 import (
    LoadedBindings, Revocations, SignedEpigenome, SignedGenomeManifest,
    verify_signed_epigenome, verify_signed_manifest,
)

READ_ACTIONS = frozenset({"read_sensor", "read_catalogue", "propose_to_cognition"})
WRITE_HINTS = ("write", "update", "actuate", "control", "command", "set_")


class EpigenomeGuard:
    def __init__(self, manifest: SignedGenomeManifest, epigenome: SignedEpigenome, *,
                 root: Ed25519Root, expected_key_id: str, bindings: LoadedBindings,
                 revocations: Revocations = Revocations()):
        self.manifest = manifest
        self.epigenome = epigenome
        self.root = root
        self.expected_key_id = expected_key_id
        self.bindings = bindings
        self.revocations = revocations
        self._counters: Dict[Tuple[int, str], int] = {}

    def verify(self, now: int) -> ValidationResult:
        a = verify_signed_manifest(
            self.manifest, root=self.root, expected_key_id=self.expected_key_id,
            bindings=self.bindings, now=now, revocations=self.revocations)
        b = verify_signed_epigenome(
            self.epigenome, self.manifest.manifest, root=self.root,
            expected_key_id=self.expected_key_id, now=now, revocations=self.revocations)
        issues = a.issues + b.issues
        return ValidationResult(ok=not issues, issues=issues, authorises_execution=False)

    @property
    def restrictions(self):
        return set(self.epigenome.epigenome.restrictions)

    def check_admit(self, now: int) -> Optional[str]:
        result = self.verify(now)
        return None if result.ok else "epigenome guard: " + "; ".join(result.issues)

    def check_authorize(self, action: str, resource: str, now: int) -> Optional[str]:
        reason = self.check_admit(now)
        if reason:
            return reason
        r = self.restrictions
        if "proposal_only" in r and action != "propose_to_cognition":
            return "epigenome proposal_only refuses non-proposal action"
        if "read_only" in r and (action not in READ_ACTIONS or any(h in action for h in WRITE_HINTS)):
            return "epigenome read_only refuses write/actuation action"
        if "catalogue_only" in r and not (
                resource.startswith("catalogue") or resource.startswith("cognition:")
                or resource == "perception_buffer"):
            return "epigenome catalogue_only refuses non-catalogue resource"
        if "no_direct_device_contact" in r and resource.startswith("device:"):
            return "epigenome refuses direct device contact"
        return self.consume("max_requests_per_day", 1, now)

    def check_ingest(self, payload: Any, now: int) -> Optional[str]:
        reason = self.check_admit(now)
        if reason:
            return reason
        if "no_personal_data" in self.restrictions and isinstance(payload, dict) \
                and payload.get("personal_data") is True:
            return "epigenome refuses personal-data payload"
        return self.consume("max_messages_per_day", 1, now)

    def check_proposal(self, proposal: Any, now: int) -> Optional[str]:
        reason = self.check_admit(now)
        if reason:
            return reason
        if "no_personal_data" in self.restrictions and isinstance(proposal, dict) \
                and proposal.get("personal_data") is True:
            return "epigenome refuses personal-data proposal"
        return self.consume("max_proposals_per_day", 1, now)

    def consume(self, budget: str, amount: int, now: int) -> Optional[str]:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
            return "budget amount must be a non-negative integer"
        limit = self.epigenome.epigenome.budgets.get(budget)
        if limit is None:
            return None
        day = now // 86400
        key = (day, budget)
        used = self._counters.get(key, 0)
        if used + amount > limit:
            return f"epigenome budget {budget} exceeded"
        self._counters[key] = used + amount
        return None

    def counters(self, now: int) -> Dict[str, int]:
        day = now // 86400
        return {name: used for (d, name), used in sorted(self._counters.items()) if d == day}
