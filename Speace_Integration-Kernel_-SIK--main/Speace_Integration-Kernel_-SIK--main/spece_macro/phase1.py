"""Phase 1: verifiable SPEACE Macro records.

This module verifies founder-signed genome manifests and epigenomes and loads
objectives from bounded JSON. Verification is fail-closed and still grants no
execution authority: a verified record only proves which signed configuration
a cell claims to run. Kernel admission and capabilities remain SIK's gate.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Mapping, Optional, Tuple

from sik.canonical import sha256_canonical
from sik.crypto import Ed25519Root, envelope
from sik.profile import KernelProfile
from sik.regulatory_register import REGISTER_VERSION
from sik.types import SelfRecord

from .offline import (
    Epigenome, GenomeManifest, Objective, ValidationResult,
    validate_epigenome, validate_genome_manifest, validate_objective,
)

MAX_RECORD_BYTES = 64 * 1024
BUDGET_CAPS = {
    "max_messages_per_day": 100,
    "max_proposals_per_day": 20,
    "max_requests_per_day": 100,
    "max_runtime_seconds_per_day": 3600,
}
ALLOWED_SWARM_SCOPES = frozenset({
    "proposal:announce", "proposal:request", "proposal:provide",
})


def _result(issues) -> ValidationResult:
    issues = tuple(issues)
    return ValidationResult(ok=not issues, issues=issues, authorises_execution=False)


@dataclass(frozen=True)
class SignedGenomeManifest:
    manifest: GenomeManifest
    key_id: str
    signature: str

    def signing_body(self) -> dict:
        body = asdict(self.manifest)
        body.pop("signature_ref")
        return envelope("spece_genome_manifest", self.manifest.root_profile,
                        self.manifest.manifest_id, {"key_id": self.key_id, "manifest": body})


@dataclass(frozen=True)
class SignedEpigenome:
    epigenome: Epigenome
    key_id: str
    signature: str

    def signing_body(self) -> dict:
        body = {f.name: getattr(self.epigenome, f.name) for f in fields(self.epigenome)}
        body["restrictions"] = list(body["restrictions"])
        body["budgets"] = dict(body["budgets"])
        body.pop("signature_ref")
        return envelope("spece_epigenome", self.epigenome.domain,
                        self.epigenome.epigenome_id, {"key_id": self.key_id, "epigenome": body})


@dataclass(frozen=True)
class LoadedBindings:
    charter_sha256: str
    self_sha256: str
    policy_sha256: str
    root_profile: str
    regulatory_register_version: str
    objective_library_version: str

    @classmethod
    def from_loaded(cls, *, charter_path: Path, self_record: SelfRecord,
                    profile: KernelProfile, objective_library_version: str) -> "LoadedBindings":
        return cls(
            charter_sha256=hashlib.sha256(Path(charter_path).read_bytes()).hexdigest(),
            self_sha256=sha256_canonical(self_record.canonical()),
            policy_sha256=profile.policy.policy_hash(),
            root_profile=profile.profile_id,
            regulatory_register_version=REGISTER_VERSION,
            objective_library_version=objective_library_version,
        )


@dataclass(frozen=True)
class Revocations:
    manifest_ids: Tuple[str, ...] = ()
    manifest_digests: Tuple[str, ...] = ()
    key_ids: Tuple[str, ...] = ()
    epigenome_ids: Tuple[str, ...] = ()


def verify_signed_manifest(record: SignedGenomeManifest, *, root: Ed25519Root,
                           expected_key_id: str, bindings: LoadedBindings,
                           now: int, revocations: Revocations = Revocations()) -> ValidationResult:
    issues = list(validate_genome_manifest(record.manifest, now=now).issues)
    m = record.manifest
    if not isinstance(root, Ed25519Root):
        issues.append("genome manifest requires an Ed25519 root")
    if record.key_id != expected_key_id or m.signer_id != expected_key_id:
        issues.append("manifest signer/key_id does not match expected founder key")
    if record.key_id in revocations.key_ids:
        issues.append("manifest signing key is revoked")
    if m.manifest_id in revocations.manifest_ids or m.digest() in revocations.manifest_digests:
        issues.append("genome manifest is revoked")
    expected = {
        "charter_sha256": bindings.charter_sha256,
        "self_sha256": bindings.self_sha256,
        "policy_sha256": bindings.policy_sha256,
        "root_profile": bindings.root_profile,
        "regulatory_register_version": bindings.regulatory_register_version,
        "objective_library_version": bindings.objective_library_version,
    }
    for name, value in expected.items():
        if getattr(m, name) != value:
            issues.append(f"manifest {name} does not match loaded binding")
    if isinstance(root, Ed25519Root) and not root.verify(record.signing_body(), record.signature):
        issues.append("manifest Ed25519 signature does not verify")
    return _result(issues)


def verify_signed_epigenome(record: SignedEpigenome, manifest: GenomeManifest, *,
                            root: Ed25519Root, expected_key_id: str, now: int,
                            revocations: Revocations = Revocations()) -> ValidationResult:
    issues = list(validate_epigenome(record.epigenome, manifest, now=now).issues)
    e = record.epigenome
    if not isinstance(root, Ed25519Root):
        issues.append("epigenome requires an Ed25519 root")
    if record.key_id != expected_key_id or e.approver_id != expected_key_id:
        issues.append("epigenome approver/key_id does not match expected founder key")
    if record.key_id in revocations.key_ids:
        issues.append("epigenome signing key is revoked")
    if e.epigenome_id in revocations.epigenome_ids:
        issues.append("epigenome is revoked")
    for name, value in e.budgets.items():
        cap = BUDGET_CAPS.get(name)
        if cap is None or not isinstance(value, int) or isinstance(value, bool) or value > cap:
            issues.append(f"budget {name} exceeds phase-1 cap")
    if isinstance(root, Ed25519Root) and not root.verify(record.signing_body(), record.signature):
        issues.append("epigenome Ed25519 signature does not verify")
    return _result(issues)


def _load_json(text: str) -> Mapping[str, Any]:
    if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_RECORD_BYTES:
        raise ValueError("record JSON exceeds size limit")
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("record JSON must be an object")
    return value


def _strict_dataclass(cls, value: Mapping[str, Any], *, tuple_fields=()):
    names = {f.name for f in fields(cls)}
    if set(value) != names:
        raise ValueError(f"{cls.__name__} fields must be exactly {sorted(names)}")
    data = dict(value)
    for name in tuple_fields:
        if not isinstance(data[name], list):
            raise ValueError(f"{name} must be a JSON array")
        data[name] = tuple(data[name])
    return cls(**data)


def load_signed_manifest_json(text: str) -> SignedGenomeManifest:
    d = _load_json(text)
    if set(d) != {"manifest", "key_id", "signature"} or not isinstance(d["manifest"], dict):
        raise ValueError("signed manifest JSON shape is invalid")
    return SignedGenomeManifest(_strict_dataclass(GenomeManifest, d["manifest"]),
                                d["key_id"], d["signature"])


def load_signed_epigenome_json(text: str) -> SignedEpigenome:
    d = _load_json(text)
    if set(d) != {"epigenome", "key_id", "signature"} or not isinstance(d["epigenome"], dict):
        raise ValueError("signed epigenome JSON shape is invalid")
    return SignedEpigenome(
        _strict_dataclass(Epigenome, d["epigenome"], tuple_fields=("restrictions",)),
        d["key_id"], d["signature"])


def load_objective_json(text: str) -> Objective:
    objective = _strict_dataclass(
        Objective, _load_json(text),
        tuple_fields=("affected_parties", "trade_offs", "evidence_refs"))
    result = validate_objective(objective)
    if not result.ok:
        raise ValueError("; ".join(result.issues))
    return objective
