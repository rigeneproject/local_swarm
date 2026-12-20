"""Signing helpers.

HMAC-SHA256 over canonical JSON for capabilities (the kernel both mints and checks them) and as
the zero-dependency root-key stand-in used by tests. For founder signatures, `Ed25519Root` below
is the asymmetric backend (optional dependency `cryptography`).
"""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any


def _canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sign(key: bytes, obj: Any) -> str:
    return hmac.new(key, _canonical_bytes(obj), hashlib.sha256).hexdigest()


def verify(key: bytes, obj: Any, signature: str) -> bool:
    return hmac.compare_digest(sign(key, obj), signature or "")


# ---------------------------------------------------------------------------- asymmetric root keys
# Optional Ed25519 backend (decision D8: `cryptography` allowed as an optional, vetted dependency).
# With an Ed25519 root, instances and peers hold only the public key: they can verify founder
# signatures (Self releases, governance approvals, adoptions) but cannot produce them, which a
# shared HMAC secret cannot guarantee. Capabilities stay HMAC: the kernel both mints and checks them.

try:  # pragma: no cover - availability depends on the environment
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    HAVE_ED25519 = True
except ImportError:  # pragma: no cover
    HAVE_ED25519 = False


class Ed25519Root:
    """Public half of an Ed25519 founder key, usable wherever the kernel takes `root_key`."""

    def __init__(self, public_key_bytes: bytes):
        if not HAVE_ED25519:
            raise RuntimeError("Ed25519 needs the optional dependency: pip install cryptography")
        self.public_bytes = bytes(public_key_bytes)
        self._pub = Ed25519PublicKey.from_public_bytes(self.public_bytes)

    def verify(self, obj: Any, signature: str) -> bool:
        try:
            self._pub.verify(bytes.fromhex(signature or ""), _canonical_bytes(obj))
            return True
        except (InvalidSignature, ValueError):
            return False


def ed25519_keypair() -> "tuple[bytes, bytes]":
    """(private_bytes, public_bytes). Keep the private half offline (decision D1)."""
    from cryptography.hazmat.primitives import serialization as s
    priv = Ed25519PrivateKey.generate()
    return (priv.private_bytes(s.Encoding.Raw, s.PrivateFormat.Raw, s.NoEncryption()),
            priv.public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw))


def ed25519_sign(private_key_bytes: bytes, obj: Any) -> str:
    return Ed25519PrivateKey.from_private_bytes(private_key_bytes).sign(_canonical_bytes(obj)).hex()


def verify_root(root: Any, obj: Any, signature: str) -> bool:
    """Founder-signature check for either root kind: Ed25519Root, or HMAC bytes (tests, v0.1)."""
    if isinstance(root, Ed25519Root):
        return root.verify(obj, signature)
    return verify(root, obj, signature)


# ---------------------------------------------------------------------------- signed envelopes
# Every founder signature except `Self` releases covers one envelope. Purpose and system id
# separate domains, so a signature for one action or one system is never valid for another.
# `ref` names the object and `body_sha256` pins its exact content (audit F3, F15).

def envelope(purpose: str, system_id: str, ref: str, body: Any) -> dict:
    return {
        "purpose": purpose,
        "system_id": system_id,
        "ref": ref,
        "body_sha256": hashlib.sha256(_canonical_bytes(body)).hexdigest(),
    }
