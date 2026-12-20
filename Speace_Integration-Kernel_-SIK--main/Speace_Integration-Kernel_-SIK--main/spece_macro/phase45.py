"""Phases 4 and 5: proposal-only swarm quarantine and controlled evolution.

Peer messages are verified, replay-checked and quarantined as proposals. They
never become commands, admissions, trust or capabilities. Evolution releases
record PR/audit/canary/baseline/rollback evidence and require a founder
signature; nothing updates automatically.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

from sik.crypto import Ed25519Root, envelope

from .offline import SwarmEnvelope, ValidationResult, validate_swarm_envelope
from .phase1 import ALLOWED_SWARM_SCOPES

SCOPE_TO_CAPABILITY = {scope: "propose_to_cognition" for scope in ALLOWED_SWARM_SCOPES}


def _result(issues) -> ValidationResult:
    issues = tuple(issues)
    return ValidationResult(ok=not issues, issues=issues, authorises_execution=False)


@dataclass(frozen=True)
class Treaty:
    treaty_id: str
    peer_id: str
    accountable_operator: str
    scopes: Tuple[str, ...]
    expires_at: int
    revoked: bool = False


@dataclass
class TreatyRegistry:
    treaties: Dict[str, Treaty] = field(default_factory=dict)
    peer_roots: Dict[str, Ed25519Root] = field(default_factory=dict)

    def register(self, treaty: Treaty, peer_root: Ed25519Root) -> None:
        if treaty.treaty_id in self.treaties:
            raise ValueError("treaty already registered")
        if not set(treaty.scopes) <= ALLOWED_SWARM_SCOPES:
            raise ValueError("treaty scope outside proposal-only allow-list")
        if not isinstance(peer_root, Ed25519Root):
            raise ValueError("peer root must be Ed25519")
        existing = self.peer_roots.get(treaty.peer_id)
        if existing is not None and existing.public_bytes != peer_root.public_bytes:
            raise ValueError("peer key already registered; rotation needs revocation first")
        self.treaties[treaty.treaty_id] = treaty
        self.peer_roots[treaty.peer_id] = peer_root


def swarm_signing_body(message: SwarmEnvelope) -> dict:
    body = {name: getattr(message, name) for name in message.__dataclass_fields__}
    body["kind"] = message.kind.value
    body["scope"] = list(message.scope)
    body.pop("signature_ref")
    return envelope("spece_swarm_proposal", message.recipient_id,
                    message.message_id, body)


@dataclass(frozen=True)
class SignedSwarmEnvelope:
    envelope: SwarmEnvelope
    signature: str


def verify_swarm_message(record: SignedSwarmEnvelope, registry: TreatyRegistry,
                         *, now: int) -> ValidationResult:
    message = record.envelope
    issues = list(validate_swarm_envelope(message, now=now).issues)
    treaty = registry.treaties.get(message.treaty_id)
    if treaty is None:
        issues.append("unknown treaty")
    else:
        if treaty.revoked:
            issues.append("treaty revoked")
        if treaty.peer_id != message.sender_id:
            issues.append("sender does not match treaty peer")
        if now >= treaty.expires_at:
            issues.append("treaty expired")
        if not set(message.scope) <= set(treaty.scopes):
            issues.append("message scope outside treaty")
    if not set(message.scope) <= ALLOWED_SWARM_SCOPES:
        issues.append("message scope outside proposal-only allow-list")
    root = registry.peer_roots.get(message.sender_id)
    if root is None:
        issues.append("unknown peer key")
    elif not root.verify(swarm_signing_body(message), record.signature):
        issues.append("peer Ed25519 signature does not verify")
    return _result(issues)


class PersistentReplayGuard:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._seen = set()
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._seen.add(tuple(json.loads(line)))

    def check_and_record(self, message: SwarmEnvelope) -> ValidationResult:
        key = (message.sender_id, message.message_id, message.nonce)
        nonce_key = (message.sender_id, "", message.nonce)
        if key in self._seen or nonce_key in self._seen:
            return _result(("replayed swarm envelope",))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(key) + "\n")
            fh.write(json.dumps(nonce_key) + "\n")
        self._seen.add(key); self._seen.add(nonce_key)
        return _result(())


@dataclass
class QuarantineInbox:
    replay_guard: PersistentReplayGuard
    messages: List[SignedSwarmEnvelope] = field(default_factory=list)

    def accept(self, record: SignedSwarmEnvelope, registry: TreatyRegistry,
               *, now: int) -> ValidationResult:
        result = verify_swarm_message(record, registry, now=now)
        if not result.ok:
            return result
        replay = self.replay_guard.check_and_record(record.envelope)
        if not replay.ok:
            return replay
        self.messages.append(record)
        return _result(())


@dataclass(frozen=True)
class EvolutionRelease:
    release_id: str
    previous_manifest_digest: str
    new_manifest_digest: str
    rollback_manifest_digest: str
    pull_request_ref: str
    auditor_id: str
    canary_profile: str
    baseline_ref: str
    founder_key_id: str
    signature: str = ""

    def signing_body(self) -> dict:
        body = {name: getattr(self, name) for name in self.__dataclass_fields__}
        body.pop("signature")
        return envelope("spece_evolution_release", self.canary_profile,
                        self.release_id, body)


def verify_evolution_release(release: EvolutionRelease, *, root: Ed25519Root,
                             expected_key_id: str) -> ValidationResult:
    issues = []
    for name in ("release_id", "pull_request_ref", "auditor_id", "canary_profile", "baseline_ref"):
        value = getattr(release, name)
        if not isinstance(value, str) or not value.strip() or len(value) > 256:
            issues.append(f"{name} is required")
    for name in ("previous_manifest_digest", "new_manifest_digest", "rollback_manifest_digest"):
        value = getattr(release, name)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            issues.append(f"{name} must be a SHA-256 digest")
    if release.new_manifest_digest == release.previous_manifest_digest:
        issues.append("new manifest must differ from previous manifest")
    if release.auditor_id == release.founder_key_id:
        issues.append("auditor must differ from founder")
    if release.rollback_manifest_digest != release.previous_manifest_digest:
        issues.append("rollback must name the previous manifest")
    if release.founder_key_id != expected_key_id:
        issues.append("founder key mismatch")
    if not isinstance(root, Ed25519Root):
        issues.append("evolution release requires an Ed25519 root")
    elif not root.verify(release.signing_body(), release.signature):
        issues.append("founder Ed25519 signature does not verify")
    return _result(issues)
