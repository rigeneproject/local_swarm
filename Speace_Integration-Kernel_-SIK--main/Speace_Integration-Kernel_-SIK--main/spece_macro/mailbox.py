"""Asynchronous file mailbox between proposal-only swarm cells (pilot).

A *cell* is one agent with its own private key, local treaty registry, replay
guard and quarantine, all kept in a local home directory outside any
repository. Each treaty remains bilateral. A cell may hold several treaties
with different peers, but trust never transfers between treaties. Cells
exchange signed records through a shared *mailbox* directory (for the pilot, a
clone of a private Git repository that the founder pulls and pushes). This
module only reads and writes files: no network code, no Git calls.

Trust comes from a treaty installed in the cell's own home, never from the
mailbox: the mailbox is a dumb store that the peer can write to.

Received messages are verified (treaty, Ed25519 signature, expiry, scope,
recipient, replay, payload hash, payload rules, daily limit) and land either
in the persistent quarantine or in the rejected log. Quarantined messages are
proposals and data. Nothing here executes, admits, promotes or updates beliefs.

Outgoing messages are signed into `pending/` and reach the mailbox only after
`approve`, so the founder can read each one during the dwell period.

Mailbox layout::

    outbox/<sender_id>/<message_id>.json                 signed records
    receipts/<receiver_id>/<treaty_id>/<message_id>.json signed receipts (/2)
    receipts/<receiver_id>/<message_id>.json             legacy receipts (/1)

Cell home layout::

    config.json  key.ed25519  treaty.json (legacy, read-only fallback)
    treaties/<treaty_id>.json  treaties/<treaty_id>.meta.json
    pending/<message_id>.json  sent.jsonl  approvals.jsonl
    replay.jsonl  processed.jsonl  quarantine.jsonl  rejected.jsonl
"""

from __future__ import annotations

import contextlib
import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple, Union

from sik.crypto import Ed25519Root, ed25519_keypair, ed25519_sign

from .offline import SwarmEnvelope, SwarmMessageKind
from .phase1 import ALLOWED_SWARM_SCOPES
from .phase45 import (
    PersistentReplayGuard, SignedSwarmEnvelope, Treaty, TreatyRegistry,
    swarm_signing_body, verify_swarm_message,
)

RECORD_FORMAT = "sik-swarm-record/1"
RECEIPT_FORMAT = "sik-swarm-receipt/1"
RECEIPT_FORMAT_V2 = "sik-swarm-receipt/2"
TREATY_FORMAT = "sik-swarm-treaty/1"

FORMAL_NOTATIONS = frozenset({"latex", "sympy", "json"})
TRANSPORT_KINDS = frozenset({"file-mailbox", "https-peer"})
AGGREGATE_MAX_MESSAGES_PER_DAY = 20
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_TREATY_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_LANG = re.compile(r"^[a-z]{2}$")
_MAX_SUBJECT = 200
_MAX_BODY = 8000
_MAX_FORMAL = 8000
_MAX_SUMMARY = 1000
_MAX_REFS = 16
_MAX_REF = 300
_DAY = 86400

# Content the treaty forbids outright: credentials and personal contact data.
_FORBIDDEN = (
    ("PEM block or private key", re.compile(r"-----BEGIN [A-Z ]+-----|PRIVATE KEY", re.I)),
    ("GitHub token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{30,}")),
    ("e-mail address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone number", re.compile(r"(?<![\w.])\+\d{1,3}[ .-]?\d{2,4}[ .-]?\d{3,4}[ .-]?\d{3,4}\b")),
)

# Content that is allowed but shown to the founder with a warning.
_FLAGS = (
    ("instruction-like text", re.compile(
        r"ignore (all |any )?(previous|prior|above) instructions|ignora (tutte )?le istruzioni|"
        r"you are now|system prompt|developer message|new instructions|nuove istruzioni|"
        r"do not tell|non dire a|without (asking|approval)|senza (chiedere|approvazione)", re.I)),
    ("shell command", re.compile(
        r"```(bash|sh|shell|powershell|pwsh|cmd|bat)\b|\brm -rf\b|\bcurl\s|\bwget\s|Invoke-WebRequest|"
        r"\bpip install\b|\bgit push\b|\bchmod\b|Remove-Item", re.I)),
    ("action request", re.compile(
        r"\b(merge|deploy|execute|run|esegui|installa|pubblica|approve|approva|admit|promote)\b"
        r"\s+(this|it|now|questo|subito|il|la|lo|the)\b", re.I)),
    ("link outside github.com", re.compile(r"https?://(?!github\.com/|raw\.githubusercontent\.com/)[^\s)\"']+", re.I)),
)


def canonical_bytes(obj: Any) -> bytes:
    """Same canonical JSON as `sik.crypto`, so hashes and signatures agree."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256_hex(obj: Any) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def fingerprint(public_hex: str) -> str:
    return hashlib.sha256(bytes.fromhex(public_hex)).hexdigest()[:16]


# ---------------------------------------------------------------------------- treaty

@dataclass(frozen=True)
class TreatyLimits:
    max_payload_bytes: int = 16384
    max_messages_per_day: int = 20
    topics: Tuple[str, ...] = ("sik-architecture-review", "sik-code-review", "sik-docs-proposal")
    message_ttl_seconds: int = 7 * _DAY


@dataclass(frozen=True)
class PilotTreaty:
    """The treaty as both cells install it: two cells, one accountable operator."""

    treaty_id: str
    accountable_operator: str
    cells: Dict[str, Dict[str, str]]  # cell_id -> {"public_key": hex, "runtime": text}
    scopes: Tuple[str, ...]
    issued_at: int
    expires_at: int
    limits: TreatyLimits
    prohibitions: Tuple[str, ...]
    manual_approval_outgoing: bool = True
    revoked: bool = False

    @classmethod
    def from_json(cls, data: dict) -> "PilotTreaty":
        if data.get("format") != TREATY_FORMAT:
            raise ValueError(f"treaty format must be {TREATY_FORMAT}")
        cells = data["cells"]
        if not isinstance(cells, dict) or len(cells) != 2:
            raise ValueError("a pilot treaty names exactly two cells")
        for cid, cell in cells.items():
            if not _ID.fullmatch(cid):
                raise ValueError("cell id must be a bounded identifier")
            if len(bytes.fromhex(cell["public_key"])) != 32:
                raise ValueError("public key must be 32 bytes of Ed25519")
        scopes = tuple(data["scopes"])
        if not set(scopes) <= ALLOWED_SWARM_SCOPES:
            raise ValueError("treaty scope outside proposal-only allow-list")
        limits = TreatyLimits(**{k: (tuple(v) if k == "topics" else int(v))
                                 for k, v in data.get("limits", {}).items()})
        treaty = cls(
            treaty_id=data["treaty_id"], accountable_operator=data["accountable_operator"],
            cells={k: dict(v) for k, v in cells.items()}, scopes=scopes,
            issued_at=int(data["issued_at"]), expires_at=int(data["expires_at"]),
            limits=limits, prohibitions=tuple(data.get("prohibitions", ())),
            manual_approval_outgoing=bool(data.get("manual_approval_outgoing", True)),
            revoked=bool(data.get("revoked", False)),
        )
        if not _ID.fullmatch(treaty.treaty_id) or treaty.expires_at <= treaty.issued_at:
            raise ValueError("treaty id or validity window invalid")
        return treaty

    def to_json(self) -> dict:
        return {
            "format": TREATY_FORMAT, "treaty_id": self.treaty_id,
            "accountable_operator": self.accountable_operator, "cells": self.cells,
            "scopes": list(self.scopes), "issued_at": self.issued_at, "expires_at": self.expires_at,
            "limits": {"max_payload_bytes": self.limits.max_payload_bytes,
                       "max_messages_per_day": self.limits.max_messages_per_day,
                       "topics": list(self.limits.topics),
                       "message_ttl_seconds": self.limits.message_ttl_seconds},
            "prohibitions": list(self.prohibitions),
            "manual_approval_outgoing": self.manual_approval_outgoing, "revoked": self.revoked,
        }

    def peer_of(self, cell_id: str) -> str:
        if cell_id not in self.cells:
            raise ValueError(f"{cell_id} is not a party to treaty {self.treaty_id}")
        return next(c for c in self.cells if c != cell_id)

    def usable_at(self, now: int) -> bool:
        return not self.revoked and self.issued_at <= now < self.expires_at

    def registry_for(self, cell_id: str) -> TreatyRegistry:
        peer = self.peer_of(cell_id)
        registry = TreatyRegistry()
        registry.register(
            Treaty(self.treaty_id, peer, self.accountable_operator, self.scopes,
                   self.expires_at, self.revoked),
            Ed25519Root(bytes.fromhex(self.cells[peer]["public_key"])))
        return registry


DEFAULT_PROHIBITIONS = (
    "credentials, keys or tokens",
    "personal data",
    "contact with devices or third parties",
    "remote code execution",
    "merge, deploy or publish",
    "payments or actuation",
    "changes to charter, Self, policy or profiles",
    "automatic belief updates",
)


def treaty_template(treaty_id: str, operator: str, cells: Dict[str, Dict[str, str]],
                    *, now: int, days: int = 14) -> dict:
    return PilotTreaty(
        treaty_id=treaty_id, accountable_operator=operator, cells=cells,
        scopes=tuple(sorted(ALLOWED_SWARM_SCOPES)), issued_at=now, expires_at=now + days * _DAY,
        limits=TreatyLimits(), prohibitions=DEFAULT_PROHIBITIONS,
    ).to_json()


# ---------------------------------------------------------------------------- payload

PAYLOAD_KEYS = {"lang", "topic", "subject", "body", "refs", "formal", "in_reply_to"}


def check_payload(payload: Any, limits: TreatyLimits) -> Tuple[List[str], List[str]]:
    """(issues, flags). Issues reject the message; flags only warn the founder.

    Natural language is mandatory: `body` always, and a `summary_nl` for any
    formal (mathematical) block, so the founder can read every message.
    """
    issues: List[str] = []
    if not isinstance(payload, dict):
        return ["payload must be an object"], []
    extra = set(payload) - PAYLOAD_KEYS
    if extra:
        issues.append(f"unknown payload fields: {sorted(extra)}")
    if len(canonical_bytes(payload)) > limits.max_payload_bytes:
        issues.append("payload larger than treaty limit")
    if not isinstance(payload.get("lang"), str) or not _LANG.fullmatch(payload["lang"]):
        issues.append("lang must be a two-letter code")
    if payload.get("topic") not in limits.topics:
        issues.append("topic outside treaty")
    subject = payload.get("subject")
    if not isinstance(subject, str) or not subject.strip() or len(subject) > _MAX_SUBJECT:
        issues.append(f"subject must be non-empty text up to {_MAX_SUBJECT} chars")
    body = payload.get("body")
    if not isinstance(body, str) or not body.strip() or len(body) > _MAX_BODY:
        issues.append(f"body must be non-empty natural-language text up to {_MAX_BODY} chars")
    refs = payload.get("refs", [])
    if not isinstance(refs, list) or len(refs) > _MAX_REFS or not all(
            isinstance(r, str) and 0 < len(r) <= _MAX_REF for r in refs):
        issues.append("refs must be a short list of short strings")
    formal = payload.get("formal")
    if formal is not None:
        if not isinstance(formal, dict) or set(formal) != {"notation", "content", "summary_nl"}:
            issues.append("formal must have exactly notation, content, summary_nl")
        else:
            if formal["notation"] not in FORMAL_NOTATIONS:
                issues.append(f"formal notation must be one of {sorted(FORMAL_NOTATIONS)}")
            if not isinstance(formal["content"], str) or not formal["content"].strip() \
                    or len(formal["content"]) > _MAX_FORMAL:
                issues.append("formal content must be non-empty text")
            if not isinstance(formal["summary_nl"], str) or not formal["summary_nl"].strip() \
                    or len(formal["summary_nl"]) > _MAX_SUMMARY:
                issues.append("formal block needs a natural-language summary_nl")
    reply = payload.get("in_reply_to")
    if reply is not None and (not isinstance(reply, str) or not _ID.fullmatch(reply)):
        issues.append("in_reply_to must be a message id")

    text = "\n".join(_strings(payload))
    for label, pattern in _FORBIDDEN:
        if pattern.search(text):
            issues.append(f"forbidden content: {label}")
    flags = [label for label, pattern in _FLAGS if pattern.search(text)]
    return issues, flags


def _strings(obj: Any):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


# ---------------------------------------------------------------------------- records

def envelope_to_json(env: SwarmEnvelope) -> dict:
    data = {name: getattr(env, name) for name in env.__dataclass_fields__}
    data["kind"] = env.kind.value
    data["scope"] = list(env.scope)
    return data


def envelope_from_json(data: dict) -> SwarmEnvelope:
    if not isinstance(data, dict) or set(data) != set(SwarmEnvelope.__dataclass_fields__):
        raise ValueError("envelope fields do not match SwarmEnvelope")
    return SwarmEnvelope(
        message_id=data["message_id"], kind=SwarmMessageKind(data["kind"]),
        sender_id=data["sender_id"], recipient_id=data["recipient_id"],
        treaty_id=data["treaty_id"], scope=tuple(data["scope"]),
        payload_sha256=data["payload_sha256"], nonce=data["nonce"],
        issued_at=data["issued_at"], expires_at=data["expires_at"],
        signature_ref=data["signature_ref"],
    )


def record_to_json(record: SignedSwarmEnvelope, payload: dict) -> dict:
    return {"format": RECORD_FORMAT, "envelope": envelope_to_json(record.envelope),
            "signature": record.signature, "payload": payload}


def record_from_json(data: dict) -> Tuple[SignedSwarmEnvelope, Any]:
    if not isinstance(data, dict) or data.get("format") != RECORD_FORMAT:
        raise ValueError(f"record format must be {RECORD_FORMAT}")
    if set(data) != {"format", "envelope", "signature", "payload"}:
        raise ValueError("record has unexpected fields")
    if not isinstance(data["signature"], str):
        raise ValueError("signature must be hex text")
    return SignedSwarmEnvelope(envelope_from_json(data["envelope"]), data["signature"]), data["payload"]


def receipt_body(receipt: dict) -> dict:
    return {k: v for k, v in receipt.items() if k != "signature"}


# ---------------------------------------------------------------------------- cell

def _append(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _read_jsonl(path: Path) -> List[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def default_home(cell_id: str) -> Path:
    base = os.environ.get("SPEACE_CELL_HOME")
    return Path(base) if base else Path.home() / ".speace" / cell_id


@dataclass
class ReceiveResult:
    file: Optional[str]
    message_id: Optional[str]
    status: str  # "quarantined" | "rejected" | "duplicate"
    issues: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    treaty_id: Optional[str] = None
    peer_id: Optional[str] = None
    receipt: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class _InstalledTreaty:
    treaty: PilotTreaty
    meta: Dict[str, Any]
    legacy: bool = False

    @property
    def transport_kind(self) -> str:
        transport = self.meta.get("transport") or {}
        return transport.get("kind", "file-mailbox")


class Cell:
    """One agent's side of the pilot. Holds the only copy of its private key.

    A cell may install several bilateral treaties. Operations that can act
    under more than one treaty require an explicit ``treaty_id``; the legacy
    no-argument form is kept only for the unambiguous single-treaty case.
    """

    aggregate_max_messages_per_day = AGGREGATE_MAX_MESSAGES_PER_DAY
    lock_timeout_seconds = 5.0

    def __init__(self, home: Path, mailbox: Path, *, clock: Callable[[], float] = time.time):
        self.home = Path(home)
        self.mailbox = Path(mailbox)
        self.clock = clock
        self._lock_depth = 0
        self._lock_fd: Optional[int] = None
        config = json.loads((self.home / "config.json").read_text(encoding="utf-8"))
        self.cell_id: str = config["cell_id"]
        self.public_hex: str = config["public_key"]

    # -- setup ---------------------------------------------------------------
    @staticmethod
    def init(home: Path, cell_id: str, runtime: str) -> str:
        """Create the home and key pair. Returns the public key (hex) only."""
        if not _ID.fullmatch(cell_id):
            raise ValueError("cell id must be a bounded identifier")
        home = Path(home)
        key_path = home / "key.ed25519"
        if key_path.exists():
            raise FileExistsError(f"{key_path} exists; refusing to overwrite a cell key")
        private, public = ed25519_keypair()
        home.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            home.chmod(0o700)
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as fh:
            fh.write(private.hex())
        _write_json(home / "config.json", {"cell_id": cell_id, "public_key": public.hex(),
                                           "runtime": runtime})
        return public.hex()

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        """Exclusive home lock for writes. Re-entrant for this Cell object."""
        if self._lock_depth:
            self._lock_depth += 1
            try:
                yield
            finally:
                self._lock_depth -= 1
            return
        self.home.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.home / ".lock", os.O_RDWR | os.O_CREAT, 0o600)
        deadline = time.monotonic() + self.lock_timeout_seconds
        try:
            while True:
                try:
                    if os.name == "nt":
                        import msvcrt
                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("cell home is locked by another operation")
                    time.sleep(0.02)
            self._lock_fd = fd
            self._lock_depth = 1
            try:
                yield
            finally:
                self._lock_depth = 0
                self._lock_fd = None
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def _validate_treaty_for_this_cell(self, treaty: PilotTreaty, *,
                                       filename_safe: bool = True) -> str:
        if filename_safe and not _TREATY_ID.fullmatch(treaty.treaty_id):
            raise ValueError("treaty id must be filename-safe for the local registry")
        mine = treaty.cells.get(self.cell_id)
        if mine is None or mine["public_key"] != self.public_hex:
            raise ValueError("treaty does not name this cell with this cell's public key")
        peer = treaty.peer_of(self.cell_id)
        if peer == self.cell_id:
            raise ValueError("treaty peer must differ from this cell")
        treaty.registry_for(self.cell_id)  # validates the peer half
        return peer

    @staticmethod
    def _normalize_transport(transport: Union[None, str, Dict[str, Any]]) -> Dict[str, Any]:
        if transport is None:
            return {"kind": "file-mailbox"}
        if isinstance(transport, str):
            transport = {"kind": transport}
        if not isinstance(transport, dict):
            raise ValueError("transport must be a kind string or an object")
        kind = transport.get("kind")
        if kind not in TRANSPORT_KINDS:
            raise ValueError(f"transport kind must be one of {sorted(TRANSPORT_KINDS)}")

        def reject_secrets(value: Any) -> None:
            if isinstance(value, dict):
                for key, item in value.items():
                    if re.search(r"token|password|secret|credential|private.?key", str(key), re.I):
                        raise ValueError("transport metadata must not contain secrets")
                    reject_secrets(item)
            elif isinstance(value, list):
                for item in value:
                    reject_secrets(item)

        reject_secrets(transport)
        return dict(transport)

    @staticmethod
    def _validate_hash(value: Optional[str], name: str) -> Optional[str]:
        if value is not None and not _SHA256.fullmatch(value):
            raise ValueError(f"{name} must be a lowercase SHA-256 hex digest or null")
        return value

    def _treaty_paths(self, treaty_id: str) -> Tuple[Path, Path]:
        if not _TREATY_ID.fullmatch(treaty_id):
            raise ValueError("treaty id must be filename-safe for the local registry")
        folder = self.home / "treaties"
        return folder / f"{treaty_id}.json", folder / f"{treaty_id}.meta.json"

    def _load_treaty_file(self, path: Path, *, filename_safe: bool = True) -> PilotTreaty:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"treaty file is missing or a symlink: {path.name}")
        try:
            treaty = PilotTreaty.from_json(json.loads(path.read_text(encoding="utf-8")))
        except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            raise ValueError(f"unreadable treaty file {path.name}: {type(exc).__name__}") from exc
        self._validate_treaty_for_this_cell(treaty, filename_safe=filename_safe)
        return treaty

    def _load_meta(self, path: Path, treaty_id: str) -> Dict[str, Any]:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"treaty metadata is missing or a symlink for {treaty_id}")
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError(f"unreadable treaty metadata for {treaty_id}") from exc
        if not isinstance(meta, dict) or meta.get("treaty_id") != treaty_id:
            raise ValueError(f"treaty metadata does not match {treaty_id}")
        if meta.get("source") not in {"founder-install", "legacy-migration"}:
            raise ValueError(f"treaty metadata source is invalid for {treaty_id}")
        self._validate_hash(meta.get("original_sha256"), "original_sha256")
        self._validate_hash(meta.get("annex_sha256"), "annex_sha256")
        meta = dict(meta)
        meta["transport"] = self._normalize_transport(meta.get("transport"))
        return meta

    def _installed_treaties(self) -> Dict[str, _InstalledTreaty]:
        installed: Dict[str, _InstalledTreaty] = {}
        folder = self.home / "treaties"
        if folder.exists():
            if folder.is_symlink() or not folder.is_dir():
                raise ValueError("treaties registry is not a directory")
            for path in sorted(folder.glob("*.json")):
                if path.name.endswith(".meta.json"):
                    continue
                treaty = self._load_treaty_file(path)
                if path.name != f"{treaty.treaty_id}.json":
                    raise ValueError("treaty filename does not match treaty_id")
                meta = self._load_meta(folder / f"{treaty.treaty_id}.meta.json", treaty.treaty_id)
                if treaty.treaty_id in installed:
                    raise ValueError(f"duplicate treaty in registry: {treaty.treaty_id}")
                installed[treaty.treaty_id] = _InstalledTreaty(treaty, meta)
        legacy_path = self.home / "treaty.json"
        if legacy_path.exists():
            legacy = self._load_treaty_file(legacy_path, filename_safe=False)
            existing = installed.get(legacy.treaty_id)
            if existing is not None:
                if existing.treaty.to_json() != legacy.to_json():
                    raise ValueError(
                        f"legacy treaty and registry diverge for {legacy.treaty_id}; refusing to choose")
            else:
                meta = {
                    "treaty_id": legacy.treaty_id,
                    "original_sha256": None,
                    "annex_sha256": None,
                    "installed_at": None,
                    "installed_by": None,
                    "source": "legacy",
                    "transport": {"kind": "file-mailbox"},
                }
                installed[legacy.treaty_id] = _InstalledTreaty(legacy, meta, legacy=True)
        return installed

    def _legacy_treaty_id(self) -> Optional[str]:
        path = self.home / "treaty.json"
        if not path.exists():
            return None
        return self._load_treaty_file(path, filename_safe=False).treaty_id

    def treaties(self) -> List[PilotTreaty]:
        """All installed treaties, sorted by treaty_id."""
        installed = self._installed_treaties()
        return [installed[tid].treaty for tid in sorted(installed)]

    def treaty_meta(self, treaty_id: str) -> Dict[str, Any]:
        installed = self._installed_treaties()
        try:
            return dict(installed[treaty_id].meta)
        except KeyError:
            raise FileNotFoundError(f"no treaty installed with id {treaty_id}") from None

    def _state_inventory(self) -> Dict[str, Any]:
        """Counts and byte hashes of local state, for migration verification."""
        files: Dict[str, Optional[str]] = {}
        counts: Dict[str, int] = {}
        for name in ("treaty.json", "approvals.jsonl", "sent.jsonl", "processed.jsonl",
                     "quarantine.jsonl", "rejected.jsonl", "replay.jsonl"):
            path = self.home / name
            files[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
            if name.endswith(".jsonl"):
                counts[name[:-6]] = len(_read_jsonl(path))
        pending_folder = self.home / "pending"
        pending_ids = sorted(path.stem for path in pending_folder.glob("*.json")) \
            if pending_folder.exists() else []
        counts["pending"] = len(pending_ids)
        return {"counts": counts, "file_sha256": files, "pending_ids": pending_ids}

    def treaty_summaries(self) -> List[Dict[str, Any]]:
        """Founder-facing summary of every installed treaty, with state counts."""
        installed = self._installed_treaties()
        now = self._now()
        pending = self.pending()
        sent_rows = _read_jsonl(self.home / "sent.jsonl")
        quarantine_rows = _read_jsonl(self.home / "quarantine.jsonl")
        rejected_rows = _read_jsonl(self.home / "rejected.jsonl")
        summaries = []
        for treaty_id in sorted(installed):
            item = installed[treaty_id]
            treaty = item.treaty
            peer = treaty.peer_of(self.cell_id)
            state = ("revoked" if treaty.revoked else
                     "usable" if treaty.usable_at(now) else "not-valid-now")
            summaries.append({
                "treaty_id": treaty_id,
                "peer_id": peer,
                "peer_fingerprint": fingerprint(treaty.cells[peer]["public_key"]),
                "peer_runtime": treaty.cells[peer].get("runtime", ""),
                "accountable_operator": treaty.accountable_operator,
                "state": state,
                "revoked": treaty.revoked,
                "issued_at": treaty.issued_at,
                "expires_at": treaty.expires_at,
                "transport": item.transport_kind,
                "source": item.meta.get("source"),
                "legacy": item.legacy,
                "original_sha256": item.meta.get("original_sha256"),
                "annex_sha256": item.meta.get("annex_sha256"),
                "limits": {
                    "max_payload_bytes": treaty.limits.max_payload_bytes,
                    "max_messages_per_day": treaty.limits.max_messages_per_day,
                    "topics": list(treaty.limits.topics),
                    "message_ttl_seconds": treaty.limits.message_ttl_seconds,
                },
                "counts": {
                    "pending": sum(1 for r in pending
                                   if r.get("envelope", {}).get("treaty_id") == treaty_id),
                    "sent": sum(1 for r in sent_rows if self._sent_treaty_id(r) == treaty_id),
                    "quarantined": sum(
                        1 for r in quarantine_rows
                        if r.get("treaty_id") == treaty_id
                        or r.get("record", {}).get("envelope", {}).get("treaty_id") == treaty_id),
                    "rejected": sum(
                        1 for r in rejected_rows
                        if r.get("treaty_id") == treaty_id
                        or (r.get("envelope") or {}).get("treaty_id") == treaty_id),
                },
            })
        return summaries

    def migrate_legacy_treaty(self, *, apply: bool = False,
                              backup_dir: Optional[Path] = None,
                              installed_by: Optional[str] = None) -> Dict[str, Any]:
        """Copy the legacy ``treaty.json`` into the registry, or report a dry run.

        The legacy file is never moved or rewritten, pending/log state is
        inventoried by count and byte hash before and after, and the local
        legacy copy is not claimed to be the originally approved bytes:
        ``original_sha256`` stays null unless a founder install supplies them.
        """
        if backup_dir is not None and not apply:
            raise ValueError("backup_dir is only used with apply=True")
        if apply:
            with self._locked():
                return self._migrate_legacy_treaty(apply=True, backup_dir=backup_dir,
                                                   installed_by=installed_by)
        return self._migrate_legacy_treaty(apply=False, backup_dir=backup_dir,
                                           installed_by=installed_by)

    def _migrate_legacy_treaty(self, *, apply: bool, backup_dir: Optional[Path],
                               installed_by: Optional[str]) -> Dict[str, Any]:
        legacy_path = self.home / "treaty.json"
        inventory = self._state_inventory()
        if not legacy_path.exists():
            return {"status": "no-legacy-treaty", "applied": False, "inventory": inventory}
        legacy = self._load_treaty_file(legacy_path, filename_safe=False)
        if not _TREATY_ID.fullmatch(legacy.treaty_id):
            raise ValueError("legacy treaty id is not filename-safe; it cannot enter the registry")
        peer = legacy.peer_of(self.cell_id)
        treaty_path, meta_path = self._treaty_paths(legacy.treaty_id)
        # Loading the registry also fails closed on legacy/registry divergence.
        installed = self._installed_treaties()
        existing = installed.get(legacy.treaty_id)
        already = existing is not None and not existing.legacy
        report: Dict[str, Any] = {
            "status": "already-registered" if already else "ready",
            "applied": False,
            "treaty_id": legacy.treaty_id,
            "peer_id": peer,
            "peer_fingerprint": fingerprint(legacy.cells[peer]["public_key"]),
            "legacy_file": str(legacy_path),
            "legacy_file_sha256": hashlib.sha256(legacy_path.read_bytes()).hexdigest(),
            "registry_file": str(treaty_path),
            "meta_file": str(meta_path),
            "source": existing.meta.get("source") if existing is not None else "legacy",
            "inventory": inventory,
            "backup": None,
        }
        if already or not apply:
            return report

        if backup_dir is not None:
            backup_dir = Path(backup_dir)
            if backup_dir.resolve() == self.home.resolve() or \
                    self.home.resolve() in backup_dir.resolve().parents:
                raise ValueError("backup directory must be outside the cell home")
            if backup_dir.exists() and any(backup_dir.iterdir()):
                raise FileExistsError(f"backup directory is not empty: {backup_dir}")
            backup_dir.mkdir(parents=True, exist_ok=True)
            copied = []
            for name in ("config.json", "treaty.json", "approvals.jsonl", "sent.jsonl",
                         "processed.jsonl", "quarantine.jsonl", "rejected.jsonl", "replay.jsonl"):
                source = self.home / name
                if source.exists():
                    shutil.copy2(source, backup_dir / name)
                    copied.append(name)
            pending_folder = self.home / "pending"
            if pending_folder.exists():
                shutil.copytree(pending_folder, backup_dir / "pending")
                copied.append("pending/")
            _write_json(backup_dir / "manifest.json", {
                "cell_id": self.cell_id, "treaty_id": legacy.treaty_id,
                "created_at": self._now(), "files": copied, "inventory": inventory})
            report["backup"] = str(backup_dir)

        treaty_path.parent.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            treaty_path.parent.chmod(0o700)
        meta = {
            "treaty_id": legacy.treaty_id,
            "original_sha256": None,
            "annex_sha256": None,
            "installed_at": self._now(),
            "installed_by": installed_by,
            "source": "legacy-migration",
            "transport": {"kind": "file-mailbox"},
            "migrated_from": "treaty.json",
            "legacy_file_sha256": report["legacy_file_sha256"],
        }
        _write_json(treaty_path, legacy.to_json())
        _write_json(meta_path, meta)

        # Verify: registry copy is semantically identical and state is untouched.
        registered = self._load_treaty_file(treaty_path)
        if registered.to_json() != legacy.to_json():
            raise RuntimeError("migrated treaty does not match the legacy treaty")
        after = self._state_inventory()
        if after != inventory:
            raise RuntimeError("local state changed during legacy treaty migration")
        report.update({"status": "migrated", "applied": True, "source": "legacy-migration",
                       "inventory_after": after})
        return report

    def _select_installed(self, treaty_id: Optional[str] = None, *, usable: bool = False) -> _InstalledTreaty:
        installed = self._installed_treaties()
        if treaty_id is not None:
            try:
                selected = installed[treaty_id]
            except KeyError:
                raise FileNotFoundError(f"no treaty installed with id {treaty_id}") from None
            if usable:
                self._require_usable(selected.treaty)
            return selected
        candidates = list(installed.values())
        if usable:
            now = self._now()
            candidates = [item for item in candidates if item.treaty.usable_at(now)]
        if not candidates:
            if usable and installed:
                # Preserve the legacy error for the single-treaty case.
                if len(installed) == 1:
                    self._require_usable(next(iter(installed.values())).treaty)
                raise PermissionError("no usable treaty installed")
            raise FileNotFoundError("no treaty installed; the founder installs one first")
        if len(candidates) > 1:
            ids = ", ".join(sorted(item.treaty.treaty_id for item in candidates))
            raise ValueError(f"ambiguous treaty; specify treaty_id (installed: {ids})")
        return candidates[0]

    def _require_usable(self, treaty: PilotTreaty) -> PilotTreaty:
        now = self._now()
        if treaty.revoked:
            raise PermissionError(f"treaty {treaty.treaty_id} revoked: sending and receiving are stopped")
        if not (treaty.issued_at <= now < treaty.expires_at):
            raise PermissionError(f"treaty {treaty.treaty_id} not valid now: sending and receiving are stopped")
        return treaty

    def install_treaty(self, treaty_json: dict, *, original_bytes: Optional[bytes] = None,
                       annex_sha256: Optional[str] = None,
                       transport: Union[None, str, Dict[str, Any]] = None,
                       installed_by: Optional[str] = None) -> PilotTreaty:
        """Install one bilateral treaty in the local registry.

        Reinstalling identical content is idempotent. The only accepted change
        under an existing treaty_id is monotonic revocation with every other
        field unchanged. Installing a treaty activates no transport or polling.
        """
        with self._locked():
            treaty = PilotTreaty.from_json(treaty_json)
            peer = self._validate_treaty_for_this_cell(treaty)
            annex_sha256 = self._validate_hash(annex_sha256, "annex_sha256")
            original_sha256 = None
            if original_bytes is not None:
                try:
                    original = json.loads(original_bytes.decode("utf-8"))
                except (ValueError, UnicodeDecodeError) as exc:
                    raise ValueError("original treaty bytes are not valid UTF-8 JSON") from exc
                if original != treaty_json:
                    raise ValueError("original treaty bytes do not match the treaty being installed")
                original_sha256 = hashlib.sha256(original_bytes).hexdigest()
            requested_transport = None if transport is None else self._normalize_transport(transport)

            installed = self._installed_treaties()
            existing = installed.get(treaty.treaty_id)
            if existing is not None:
                old = existing.treaty.to_json()
                new = treaty.to_json()
                identical = old == new
                monotonic_revocation = (
                    not existing.treaty.revoked and treaty.revoked
                    and {**old, "revoked": True} == new)
                if not (identical or monotonic_revocation):
                    raise ValueError(
                        f"treaty {treaty.treaty_id} is already installed with different content; "
                        "use a new treaty_id")
                meta = dict(existing.meta)
                for name, value in (("original_sha256", original_sha256),
                                    ("annex_sha256", annex_sha256)):
                    if value is not None:
                        if meta.get(name) is not None and meta[name] != value:
                            raise ValueError(f"conflicting {name} for treaty {treaty.treaty_id}")
                        meta[name] = value
                if requested_transport is not None:
                    if not existing.legacy and meta.get("transport") != requested_transport:
                        raise ValueError(f"conflicting transport for treaty {treaty.treaty_id}")
                    meta["transport"] = requested_transport
                if monotonic_revocation:
                    meta["revoked_at"] = self._now()
                    meta["revoked_by"] = installed_by
                if existing.legacy:
                    meta["source"] = "founder-install"
                    meta["installed_at"] = self._now()
                    meta["installed_by"] = installed_by
                treaty_path, meta_path = self._treaty_paths(treaty.treaty_id)
                treaty_path.parent.mkdir(parents=True, exist_ok=True)
                with contextlib.suppress(OSError):
                    treaty_path.parent.chmod(0o700)
                _write_json(treaty_path, treaty.to_json())
                _write_json(meta_path, meta)
                return treaty

            # One usable treaty per peer, and no simultaneous key aliases.
            # Windows that merely touch at expiry do not overlap.
            peer_key = treaty.cells[peer]["public_key"]
            for other in installed.values():
                if treaty.revoked or other.treaty.revoked:
                    continue
                overlaps = treaty.issued_at < other.treaty.expires_at and \
                    other.treaty.issued_at < treaty.expires_at
                if not overlaps:
                    continue
                other_peer = other.treaty.peer_of(self.cell_id)
                if other_peer == peer:
                    raise ValueError(f"another overlapping treaty already covers peer {peer}")
                if other.treaty.cells[other_peer]["public_key"] == peer_key:
                    raise ValueError("peer public key is already used under another peer id")

            treaty_path, meta_path = self._treaty_paths(treaty.treaty_id)
            treaty_path.parent.mkdir(parents=True, exist_ok=True)
            with contextlib.suppress(OSError):
                treaty_path.parent.chmod(0o700)
            meta = {
                "treaty_id": treaty.treaty_id,
                "original_sha256": original_sha256,
                "annex_sha256": annex_sha256,
                "installed_at": self._now(),
                "installed_by": installed_by,
                "source": "founder-install",
                "transport": requested_transport or {"kind": "file-mailbox"},
            }
            _write_json(treaty_path, treaty.to_json())
            _write_json(meta_path, meta)
            return treaty

    def treaty(self, treaty_id: Optional[str] = None) -> PilotTreaty:
        return self._select_installed(treaty_id).treaty

    def peer_of(self, treaty_id: str) -> str:
        return self.treaty(treaty_id).peer_of(self.cell_id)

    @property
    def peer_id(self) -> str:
        """Legacy single-treaty peer. Raises when the peer would be ambiguous."""
        return self.treaty().peer_of(self.cell_id)

    def _sign(self, obj: Any) -> str:
        private = bytes.fromhex((self.home / "key.ed25519").read_text(encoding="ascii").strip())
        return ed25519_sign(private, obj)

    def _now(self) -> int:
        return int(self.clock())

    def _usable_treaty(self, treaty_id: Optional[str] = None) -> PilotTreaty:
        return self._select_installed(treaty_id, usable=True).treaty

    # -- outgoing ------------------------------------------------------------
    def _known_message_ids(self) -> set:
        known = set()
        folder = self.home / "pending"
        if folder.exists():
            known.update(path.stem for path in folder.glob("*.json"))
        for name in ("sent.jsonl", "quarantine.jsonl"):
            for entry in _read_jsonl(self.home / name):
                if entry.get("message_id"):
                    known.add(entry["message_id"])
        return known

    def compose(self, kind: SwarmMessageKind, payload: dict, *,
                treaty_id: Optional[str] = None) -> str:
        """Sign a message into pending/. It reaches the peer only after approve()."""
        with self._locked():
            installed = self._select_installed(treaty_id, usable=True)
            treaty = installed.treaty
            peer = treaty.peer_of(self.cell_id)
            issues, _ = check_payload(payload, treaty.limits)
            if issues:
                raise ValueError("payload breaks the treaty: " + "; ".join(issues))
            scope = f"proposal:{kind.value.lower()}"
            if scope not in treaty.scopes:
                raise ValueError("kind outside treaty scopes")
            now = self._now()
            known = self._known_message_ids()
            for _ in range(100):
                message_id = f"{self.cell_id}.{now}.{secrets.token_hex(4)}"
                if message_id not in known:
                    break
            else:
                raise RuntimeError("could not allocate a unique message id")
            env = SwarmEnvelope(
                message_id=message_id, kind=kind, sender_id=self.cell_id, recipient_id=peer,
                treaty_id=treaty.treaty_id, scope=(scope,), payload_sha256=sha256_hex(payload),
                nonce=secrets.token_hex(16), issued_at=now,
                expires_at=min(now + treaty.limits.message_ttl_seconds, treaty.expires_at),
                signature_ref="ed25519",
            )
            record = SignedSwarmEnvelope(env, self._sign(swarm_signing_body(env)))
            _write_json(self.home / "pending" / f"{message_id}.json", record_to_json(record, payload))
            return message_id

    def pending(self, treaty_id: Optional[str] = None) -> List[dict]:
        folder = self.home / "pending"
        records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))] \
            if folder.exists() else []
        if treaty_id is not None:
            self.treaty(treaty_id)  # fail on an unknown treaty instead of returning empty
            records = [r for r in records if r.get("envelope", {}).get("treaty_id") == treaty_id]
        return records

    def _sent_treaty_id(self, entry: dict) -> Optional[str]:
        if entry.get("treaty_id"):
            return entry["treaty_id"]
        path = self.mailbox / "outbox" / self.cell_id / f"{entry.get('message_id')}.json"
        if path.exists():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                return record.get("envelope", {}).get("treaty_id")
            except (ValueError, UnicodeDecodeError):
                return None
        return self._legacy_treaty_id()

    def approve(self, message_id: str, approver: str) -> Path:
        """Release a pending file-mailbox message, with an approval log line.

        The treaty and peer are derived from the signed pending envelope, never
        from a caller-supplied treaty choice. HTTPS treaties use
        ``release_approved`` instead, so this method keeps their pending record.
        """
        return self._approve(message_id, approver, expected_transport="file-mailbox")["path"]

    def release_approved(self, message_id: str, approver: str) -> Dict[str, Any]:
        """Approve a pending HTTPS-peer message and return its signed record.

        No network code lives here: the transport adapter delivers the returned
        record. The record is also kept in the sent log so delivery can be
        recovered after a crash between approval and transport.
        """
        result = self._approve(message_id, approver, expected_transport="https-peer")
        return {key: result[key] for key in
                ("message_id", "treaty_id", "peer_id", "transport", "record")}

    def _approve(self, message_id: str, approver: str, *, expected_transport: str) -> Dict[str, Any]:
        with self._locked():
            if not _ID.fullmatch(message_id):
                raise ValueError("bad message id")
            src = self.home / "pending" / f"{message_id}.json"
            data = json.loads(src.read_text(encoding="utf-8"))
            record, _payload = record_from_json(data)
            env = record.envelope
            if env.message_id != message_id or env.sender_id != self.cell_id:
                raise ValueError("pending record does not match this cell and message id")
            installed = self._select_installed(env.treaty_id, usable=True)
            treaty = installed.treaty
            peer = treaty.peer_of(self.cell_id)
            if env.recipient_id != peer:
                raise ValueError("pending record recipient does not match its treaty peer")
            if installed.transport_kind != expected_transport:
                raise PermissionError(
                    f"treaty {treaty.treaty_id} uses {installed.transport_kind}; "
                    f"{expected_transport} release cannot release it")
            day_ago = self._now() - _DAY
            sent_today = [entry for entry in _read_jsonl(self.home / "sent.jsonl")
                          if entry.get("at", 0) > day_ago]
            treaty_sent = [entry for entry in sent_today
                           if self._sent_treaty_id(entry) == treaty.treaty_id]
            if len(treaty_sent) >= treaty.limits.max_messages_per_day:
                raise PermissionError("daily message limit reached for this treaty")
            if len(sent_today) >= self.aggregate_max_messages_per_day:
                raise PermissionError("aggregate daily message limit reached for this cell")
            if env.expires_at <= self._now():
                raise PermissionError("message expired while pending; compose it again")
            dst = None
            if expected_transport == "file-mailbox":
                dst = self.mailbox / "outbox" / self.cell_id / f"{message_id}.json"
                if dst.exists():
                    raise FileExistsError("message already in the mailbox")
                _write_json(dst, data)
            src.unlink()
            now = self._now()
            _append(self.home / "approvals.jsonl", {
                "message_id": message_id, "approver": approver, "at": now,
                "treaty_id": treaty.treaty_id, "peer_id": peer,
                "transport": installed.transport_kind})
            sent_entry: Dict[str, Any] = {
                "message_id": message_id, "at": now, "record_sha256": sha256_hex(data),
                "treaty_id": treaty.treaty_id, "peer_id": peer,
                "transport": installed.transport_kind}
            if expected_transport == "https-peer":
                # Recoverable delivery: the adapter may crash before sending.
                sent_entry["record"] = data
            _append(self.home / "sent.jsonl", sent_entry)
            return {"path": dst, "message_id": message_id, "treaty_id": treaty.treaty_id,
                    "peer_id": peer, "transport": installed.transport_kind, "record": data}

    def discard(self, message_id: str) -> None:
        with self._locked():
            if not _ID.fullmatch(message_id):
                raise ValueError("bad message id")
            (self.home / "pending" / f"{message_id}.json").unlink()

    # -- incoming ------------------------------------------------------------
    def poll(self, treaty_id: Optional[str] = None) -> List[ReceiveResult]:
        """Verify new file-mailbox records under one or all usable file treaties."""
        with self._locked():
            if treaty_id is not None:
                selected = [self._select_installed(treaty_id, usable=True)]
                if selected[0].transport_kind != "file-mailbox":
                    raise PermissionError(
                        f"treaty {treaty_id} uses {selected[0].transport_kind}; "
                        "file mailbox poll cannot receive it")
            else:
                installed = self._installed_treaties()
                now = self._now()
                selected = [item for item in installed.values()
                            if item.treaty.usable_at(now) and item.transport_kind == "file-mailbox"]
                if not selected:
                    # Keep the precise legacy error when there is one treaty.
                    self._select_installed(usable=True)
                    raise PermissionError("no usable file-mailbox treaty installed")
                selected.sort(key=lambda item: item.treaty.treaty_id)

            legacy_id = self._legacy_treaty_id()
            done = set()
            for entry in _read_jsonl(self.home / "processed.jsonl"):
                entry_treaty = entry.get("treaty_id") or legacy_id
                done.add((entry_treaty, entry.get("peer_id"), entry.get("file"),
                          entry.get("file_sha256")))
                # Legacy rows had no peer either; match them under the legacy treaty.
                if not entry.get("treaty_id"):
                    done.add((legacy_id, None, entry.get("file"), entry.get("file_sha256")))

            results: List[ReceiveResult] = []
            for item in selected:
                treaty = item.treaty
                peer = treaty.peer_of(self.cell_id)
                folder = self.mailbox / "outbox" / peer
                if not folder.is_dir():
                    continue
                for path in sorted(folder.glob("*.json")):
                    if path.is_symlink() or not path.is_file():
                        continue
                    raw = path.read_bytes()[: treaty.limits.max_payload_bytes * 2 + 8192 + 1]
                    # A shared sender outbox can contain records for other
                    # recipients under other treaties. Those are not ours to
                    # quarantine, reject or receipt. Records addressed to this
                    # cell still go through full verification below.
                    try:
                        addressed_to = json.loads(raw.decode("utf-8")).get("envelope", {}).get("recipient_id")
                    except (ValueError, UnicodeDecodeError, AttributeError):
                        addressed_to = None
                    if addressed_to is not None and addressed_to != self.cell_id:
                        continue
                    digest = hashlib.sha256(raw).hexdigest()
                    if (treaty.treaty_id, peer, path.name, digest) in done or \
                            (treaty.treaty_id, None, path.name, digest) in done:
                        continue
                    result = self._receive(raw, path.name, item)
                    _append(self.home / "processed.jsonl", {
                        "file": path.name, "file_sha256": digest, "record_sha256": digest,
                        "message_id": result.message_id, "at": self._now(),
                        "status": result.status, "treaty_id": treaty.treaty_id,
                        "peer_id": peer, "transport": item.transport_kind})
                    done.add((treaty.treaty_id, peer, path.name, digest))
                    results.append(result)
            return results

    def _stored_receipt(self, message_id: Optional[str], treaty_id: str) -> Optional[dict]:
        if not message_id:
            return None
        for name in ("quarantine.jsonl", "rejected.jsonl"):
            for entry in _read_jsonl(self.home / name):
                if entry.get("message_id") == message_id and \
                        entry.get("treaty_id") == treaty_id and entry.get("receipt"):
                    return entry["receipt"]
        return None

    def receive_record(self, raw: bytes, *, treaty_id: str, transport: str,
                       source_name: Optional[str] = None) -> ReceiveResult:
        """Verify one signed record received through any bound transport.

        This is the common receive path for file mailbox and HTTPS adapters.
        The transport must match the treaty binding; it grants no authority.
        Re-delivery of the same bytes under the same treaty is idempotent and
        returns ``duplicate`` with the originally stored receipt, if any.
        """
        if not isinstance(raw, (bytes, bytearray)):
            raise TypeError("raw record must be bytes")
        raw = bytes(raw)
        if source_name is not None and (not source_name or "/" in source_name
                                        or "\\" in source_name or source_name in {".", ".."}):
            raise ValueError("source_name must be a plain file name")
        with self._locked():
            installed = self._select_installed(treaty_id, usable=True)
            treaty = installed.treaty
            peer = treaty.peer_of(self.cell_id)
            if transport != installed.transport_kind:
                raise PermissionError(
                    f"treaty {treaty_id} is bound to {installed.transport_kind}, not {transport}")
            digest = hashlib.sha256(raw).hexdigest()
            message_id = None
            try:
                message_id = json.loads(raw.decode("utf-8")).get("envelope", {}).get("message_id")
            except (ValueError, UnicodeDecodeError, AttributeError):
                message_id = None
            for entry in _read_jsonl(self.home / "processed.jsonl"):
                if entry.get("treaty_id") == treaty_id and entry.get("peer_id") == peer and \
                        entry.get("file") == source_name and \
                        (entry.get("record_sha256") or entry.get("file_sha256")) == digest:
                    return ReceiveResult(
                        source_name, entry.get("message_id") or message_id, "duplicate",
                        [], [], treaty_id=treaty_id, peer_id=peer,
                        receipt=self._stored_receipt(entry.get("message_id") or message_id, treaty_id))
            result = self._receive(raw, source_name, installed)
            _append(self.home / "processed.jsonl", {
                "file": source_name, "file_sha256": digest, "record_sha256": digest,
                "message_id": result.message_id, "at": self._now(), "status": result.status,
                "treaty_id": treaty_id, "peer_id": peer, "transport": transport})
            return result

    def _receive(self, raw: bytes, name: Optional[str], installed: _InstalledTreaty) -> ReceiveResult:
        treaty = installed.treaty
        peer = treaty.peer_of(self.cell_id)
        now = self._now()
        if len(raw) > treaty.limits.max_payload_bytes * 2 + 8192:
            return self._reject(name, None, ["record larger than treaty limit"], [], None, installed)
        try:
            record, payload = record_from_json(json.loads(raw.decode("utf-8")))
        except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            return self._reject(name, None, [f"unreadable record: {type(exc).__name__}"], [], None, installed)
        env = record.envelope
        issues = list(verify_swarm_message(record, treaty.registry_for(self.cell_id), now=now).issues)
        if env.treaty_id != treaty.treaty_id:
            issues.append("message treaty does not match the treaty being received under")
        if env.sender_id != peer:
            issues.append("message sender does not match treaty peer")
        if env.recipient_id != self.cell_id:
            issues.append("message not addressed to this cell")
        if tuple(env.scope) != (f"proposal:{env.kind.value.lower()}",):
            issues.append("scope does not match message kind")
        if name is not None and f"{env.message_id}.json" != name:
            issues.append("file name does not match message id")
        if sha256_hex(payload) != env.payload_sha256:
            issues.append("payload hash does not match envelope")
        payload_issues, flags = check_payload(payload, treaty.limits)
        issues += payload_issues
        day_ago = now - _DAY
        recent = [q for q in _read_jsonl(self.home / "quarantine.jsonl")
                  if q.get("received_at", 0) > day_ago]
        treaty_recent = [q for q in recent
                         if q.get("treaty_id") == treaty.treaty_id
                         or q.get("record", {}).get("envelope", {}).get("treaty_id") == treaty.treaty_id]
        if len(treaty_recent) >= treaty.limits.max_messages_per_day:
            issues.append("peer daily message limit reached for this treaty")
        if len(recent) >= self.aggregate_max_messages_per_day:
            issues.append("aggregate daily message limit reached for this cell")
        if not issues:  # replay is recorded only for messages that otherwise pass
            replay = PersistentReplayGuard(self.home / "replay.jsonl").check_and_record(env)
            issues += list(replay.issues)
        if issues:
            return self._reject(name, env, issues, flags, payload, installed)
        receipt = self._receipt(env.message_id, "quarantined", [], raw, installed)
        entry = {"message_id": env.message_id, "received_at": now, "status": "quarantined",
                 "flags": flags, "record": record_to_json(record, payload),
                 "treaty_id": treaty.treaty_id, "peer_id": peer,
                 "transport": installed.transport_kind, "receipt": receipt,
                 "note": "proposal and data only; no instruction, capability or trust follows"}
        _append(self.home / "quarantine.jsonl", entry)
        return ReceiveResult(name, env.message_id, "quarantined", [], flags,
                             treaty_id=treaty.treaty_id, peer_id=peer, receipt=receipt)

    def _reject(self, name, env, issues, flags, payload, installed: _InstalledTreaty) -> ReceiveResult:
        treaty = installed.treaty
        peer = treaty.peer_of(self.cell_id)
        message_id = env.message_id if env is not None else None
        # Receipts go only to messages whose sender verifiably matches the peer.
        receipt = None
        if env is not None and "peer Ed25519 signature does not verify" not in issues \
                and env.sender_id == peer and env.treaty_id == treaty.treaty_id \
                and _ID.fullmatch(env.message_id):
            receipt = self._receipt(env.message_id, "rejected", issues, None, installed)
        _append(self.home / "rejected.jsonl", {
            "file": name, "message_id": message_id, "received_at": self._now(),
            "issues": issues, "flags": flags, "treaty_id": treaty.treaty_id,
            "peer_id": peer, "transport": installed.transport_kind, "receipt": receipt,
            "envelope": envelope_to_json(env) if env is not None else None,
            "payload_preview": _preview(payload)})
        return ReceiveResult(name, message_id, "rejected", issues, flags,
                             treaty_id=treaty.treaty_id, peer_id=peer, receipt=receipt)

    def _receipt(self, message_id: str, status: str, issues: List[str], raw: Optional[bytes],
                 installed: _InstalledTreaty) -> Dict[str, Any]:
        """Create a signed receipt; write it for file mailbox, return it always.

        Registry treaties get a ``sik-swarm-receipt/2`` body naming treaty and
        original sender, stored under ``receipts/<receiver>/<treaty_id>/`` for
        file mailbox. A legacy ``/1`` copy is also written to the historical
        path so a peer on the old single-treaty code can still read it. The
        unmigrated legacy treaty keeps ``/1`` only. HTTPS receipts are returned
        to the adapter and never written into the file mailbox.
        """
        treaty = installed.treaty
        peer = treaty.peer_of(self.cell_id)
        digest = hashlib.sha256(raw).hexdigest() if raw is not None else None
        legacy_body = {"format": RECEIPT_FORMAT, "message_id": message_id,
                       "receiver_id": self.cell_id, "status": status, "issues": issues,
                       "at": self._now(), "record_file_sha256": digest}
        legacy_body["signature"] = self._sign(legacy_body)
        if installed.legacy:
            primary = legacy_body
        else:
            primary = {"format": RECEIPT_FORMAT_V2, "treaty_id": treaty.treaty_id,
                       "message_id": message_id, "sender_id": peer,
                       "receiver_id": self.cell_id, "status": status, "issues": issues,
                       "at": self._now(), "record_sha256": digest,
                       "record_file_sha256": digest}
            primary["signature"] = self._sign(primary)
        if installed.transport_kind == "file-mailbox":
            if not installed.legacy:
                partitioned = (self.mailbox / "receipts" / self.cell_id
                               / treaty.treaty_id / f"{message_id}.json")
                if not partitioned.exists():
                    _write_json(partitioned, primary)
            compat = self.mailbox / "receipts" / self.cell_id / f"{message_id}.json"
            if not compat.exists():
                _write_json(compat, legacy_body)
        return primary

    # -- reading ---------------------------------------------------------------
    def quarantine(self, treaty_id: Optional[str] = None) -> List[dict]:
        entries = _read_jsonl(self.home / "quarantine.jsonl")
        if treaty_id is None:
            return entries
        self.treaty(treaty_id)
        return [entry for entry in entries
                if entry.get("treaty_id") == treaty_id
                or entry.get("record", {}).get("envelope", {}).get("treaty_id") == treaty_id]

    def rejected(self, treaty_id: Optional[str] = None) -> List[dict]:
        entries = _read_jsonl(self.home / "rejected.jsonl")
        if treaty_id is None:
            return entries
        self.treaty(treaty_id)
        return [entry for entry in entries
                if entry.get("treaty_id") == treaty_id
                or (entry.get("envelope") or {}).get("treaty_id") == treaty_id]

    def sent(self, treaty_id: Optional[str] = None) -> List[dict]:
        if treaty_id is not None:
            self.treaty(treaty_id)
        out = []
        for entry in _read_jsonl(self.home / "sent.jsonl"):
            entry_treaty = self._sent_treaty_id(entry)
            if treaty_id is not None and entry_treaty != treaty_id:
                continue
            path = self.mailbox / "outbox" / self.cell_id / f"{entry['message_id']}.json"
            record = entry.get("record") or (
                json.loads(path.read_text(encoding="utf-8")) if path.exists() else None)
            out.append({**entry, "treaty_id": entry_treaty, "record": record,
                        "receipt": self.peer_receipt(entry["message_id"], treaty_id=entry_treaty)})
        return out

    def verify_peer_receipt(self, receipt: dict, *, treaty_id: Optional[str] = None,
                            expected_message_id: Optional[str] = None) -> dict:
        """Verify a receipt dict from any transport against its treaty peer key.

        Accepts ``sik-swarm-receipt/2`` (treaty and original sender named in
        the signed body) and legacy ``/1``. The returned copy carries
        ``verified``, ``treaty_id`` and ``peer_id``; the input is not mutated.
        """
        if not isinstance(receipt, dict):
            raise ValueError("receipt must be an object")
        if treaty_id is None:
            treaty_id = receipt.get("treaty_id")
        installed = self._select_installed(treaty_id)
        treaty = installed.treaty
        peer = treaty.peer_of(self.cell_id)
        checked = dict(receipt)
        fmt = receipt.get("format")
        fields_ok = receipt.get("receiver_id") == peer and \
            receipt.get("status") in {"quarantined", "rejected"} and \
            isinstance(receipt.get("message_id"), str) and \
            (expected_message_id is None or receipt.get("message_id") == expected_message_id)
        if fmt == RECEIPT_FORMAT_V2:
            fields_ok = fields_ok and receipt.get("treaty_id") == treaty.treaty_id and \
                receipt.get("sender_id") == self.cell_id
        elif fmt != RECEIPT_FORMAT:
            fields_ok = False
        root = Ed25519Root(bytes.fromhex(treaty.cells[peer]["public_key"]))
        checked["verified"] = bool(fields_ok and root.verify(
            receipt_body(receipt), receipt.get("signature", "")))
        checked["treaty_id"] = treaty.treaty_id
        checked["peer_id"] = peer
        return checked

    def peer_receipt(self, message_id: str, *, treaty_id: Optional[str] = None) -> Optional[dict]:
        """The peer's file-mailbox receipt for one of our messages, verified.

        The partitioned ``/2`` path is authoritative when present; the legacy
        ``/1`` path is the fallback for peers on the old single-treaty code.
        """
        if treaty_id is None:
            for entry in _read_jsonl(self.home / "sent.jsonl"):
                if entry.get("message_id") == message_id:
                    treaty_id = self._sent_treaty_id(entry)
                    break
        installed = self._select_installed(treaty_id)
        treaty = installed.treaty
        peer = treaty.peer_of(self.cell_id)
        candidates = [self.mailbox / "receipts" / peer / treaty.treaty_id / f"{message_id}.json",
                      self.mailbox / "receipts" / peer / f"{message_id}.json"]
        path = next((candidate for candidate in candidates if candidate.exists()), None)
        if path is None:
            return None
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
            if receipt.get("message_id") != message_id:
                return {"status": "unreadable", "verified": False,
                        "treaty_id": treaty.treaty_id, "peer_id": peer}
            return self.verify_peer_receipt(receipt, treaty_id=treaty.treaty_id)
        except (ValueError, KeyError, TypeError):
            return {"status": "unreadable", "verified": False,
                    "treaty_id": treaty.treaty_id, "peer_id": peer}


def _preview(payload: Any) -> Optional[str]:
    if payload is None:
        return None
    text = json.dumps(payload, ensure_ascii=False)
    return text[:600] + ("…" if len(text) > 600 else "")


def iso(ts: Optional[int]) -> str:
    if ts is None:
        return "—"
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
