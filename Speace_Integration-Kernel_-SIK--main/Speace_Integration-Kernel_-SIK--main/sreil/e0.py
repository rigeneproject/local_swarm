"""Offline simulator of SREIL stage E0: internal resource accounting (docs/sreil/README.md §4, §10).

Status: **proposed**. This module is a design probe, not an authorisation. It runs offline, holds
no SIK capability, imports nothing from the gate, and is imported by nothing in `sik/`. Turning E0
on in a kernel needs route X-B: new regulatory actions in the trust-policy matrix, a higher
regulatory cap, a founder-signed `Self` / root-profile release, and the legal review of
`C-CREDIT-SCOPE` (charter §20). Until then this code only shows that the design holds.

Design choices that keep a credit a unit of account, not money (each one has a probe):

- **Resource-denominated.** A lot names one resource class and unit (compute-seconds, byte-days,
  …). Classes never convert into each other; there is no price and no exchange rate.
- **No circulation.** A credit is issued to one holder and is either consumed against delivery
  evidence, released, expired or voided. A consumed credit lands in the provider's *consumed*
  account, which is a sink: the provider cannot spend it. There is no transfer, no export and no
  conversion operation at all.
- **Scope.** Holders, issuers and providers must be founder-controlled instances (`scope`). A
  third party is refused (SREIL review note on E1).
- **Capped, expiring, voidable.** Issuance is capped per holder, class and period; every lot
  expires; void appends a compensating entry that restores every balance exactly.
- **Double entry.** Every transition posts debits and credits that sum to zero per class.
  Only the issuance account of an issuer may go negative (outstanding credits).
- **Idempotent.** Each transition carries a key. The same key with the same request returns the
  first result and changes nothing; the same key with another request is refused.
- **Fail-closed authority.** Each action must be permitted for the actor by an explicit
  `permits` table (the proposed actions of SREIL §4.3). The default table is empty: nothing runs.
- **Replayable.** The journal is append-only and hash-chained; replay rebuilds lots, balances,
  reservations and obligations, and `check_invariants` cross-checks balances against lots.
"""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, FrozenSet, Iterable, List, Mapping, Optional, Tuple

from sik.canonical import sha256_canonical

GENESIS = "0" * 64

# Proposed actions of SREIL §4.3 that this simulator needs. In a kernel each would be a capability
# minted by the gate; here each is an entry of the explicit `permits` table.
ACTIONS: Tuple[str, ...] = (
    "issue_service_credit",       # regulatory d2, P4
    "record_service_obligation",  # regulatory d1, P3 (reserve a lot against an agreement)
    "settle_service_credit",      # regulatory d2, P4 (consume or release)
    "void_service_credit",        # regulatory d2, P4
    "freeze_holder",              # follows a SIK revocation
)


class E0Error(ValueError):
    """A refused transition. Nothing was written."""


@dataclass(frozen=True)
class ResourceClass:
    class_id: str
    unit: str


@dataclass
class ServiceCreditLot:
    lot_id: str
    class_id: str
    quantity: int
    issuer: str
    holder: str
    issued_at: int
    expires: int
    status: str = "issued"          # issued | reserved | consumed | expired | voided
    agreement_id: Optional[str] = None
    reserved_until: Optional[int] = None


@dataclass(frozen=True)
class Agreement:
    """An accepted exchange between two in-scope instances (SREIL §3)."""

    agreement_id: str
    consumer: str
    provider: str
    class_id: str
    quantity: int
    evidence_sha256: str            # the delivery record consumption must present
    expires: int


@dataclass
class Obligation:
    obligation_id: str
    agreement_id: str
    debtor: str
    creditor: str
    class_id: str
    quantity: int
    status: str = "open"            # open | compensated | disputed | expired


LIVE = ("issued", "reserved")
SINK_PREFIXES = ("consumed:", "expired", "voided")


def _empty_state() -> Dict[str, Any]:
    return {"lots": {}, "balances": {}, "obligations": {}, "agreements": {}, "frozen": [], "idempotency": {}}


class E0Simulator:
    """One ledger, offline. Every public method that changes state is one journal entry."""

    def __init__(self, classes: Iterable[ResourceClass], scope: Iterable[str], *,
                 permits: Optional[Mapping[str, Iterable[str]]] = None,
                 cap_per_period: int = 1_000, period: int = 30 * 86_400, max_ttl: int = 90 * 86_400):
        self.classes: Dict[str, ResourceClass] = {c.class_id: c for c in classes}
        self.scope: FrozenSet[str] = frozenset(scope)
        self.permits: Dict[str, FrozenSet[str]] = {a: frozenset(v) for a, v in (permits or {}).items()}
        unknown = set(self.permits) - set(ACTIONS)
        if unknown:
            raise E0Error(f"unknown actions in permits: {sorted(unknown)}")
        if cap_per_period <= 0 or period <= 0 or max_ttl <= 0:
            raise E0Error("caps, period and ttl must be positive")
        self.cap_per_period, self.period, self.max_ttl = cap_per_period, period, max_ttl
        self.journal: List[Dict[str, Any]] = []
        self.state: Dict[str, Any] = _empty_state()

    # ------------------------------------------------------------------ read side
    def config(self) -> Dict[str, Any]:
        return {"classes": {k: asdict(v) for k, v in sorted(self.classes.items())}, "scope": sorted(self.scope),
                "cap_per_period": self.cap_per_period, "period": self.period, "max_ttl": self.max_ttl}

    def lot(self, lot_id: str) -> ServiceCreditLot:
        return ServiceCreditLot(**self.state["lots"][lot_id])

    def balance(self, account: str, class_id: str) -> int:
        return self.state["balances"].get(account, {}).get(class_id, 0)

    def balances(self) -> Dict[str, Dict[str, int]]:
        return copy.deepcopy(self.state["balances"])

    def metrics(self) -> Dict[str, Dict[str, int]]:
        """Totals per class and status: evidence that credits stay non-financial (SOAGS MET-*)."""
        out: Dict[str, Dict[str, int]] = {}
        for lot in self.state["lots"].values():
            row = out.setdefault(lot["class_id"], {})
            row[lot["status"]] = row.get(lot["status"], 0) + lot["quantity"]
            row["issued_total"] = row.get("issued_total", 0) + lot["quantity"]
        return out

    # ------------------------------------------------------------------ transitions
    def issue(self, actor: str, lot_id: str, class_id: str, quantity: int, holder: str, *,
              ttl: int, idem: str, now: int) -> Dict[str, Any]:
        request = {"lot_id": lot_id, "class_id": class_id, "quantity": quantity, "holder": holder, "ttl": ttl}
        return self._run("issue", "issue_service_credit", actor, idem, request, now, self._issue)

    def reserve(self, actor: str, lot_id: str, agreement: Agreement, *, idem: str, now: int) -> Dict[str, Any]:
        request = {"lot_id": lot_id, "agreement": asdict(agreement)}
        return self._run("reserve", "record_service_obligation", actor, idem, request, now, self._reserve)

    def consume(self, actor: str, lot_id: str, evidence_sha256: str, *, idem: str, now: int) -> Dict[str, Any]:
        request = {"lot_id": lot_id, "evidence_sha256": evidence_sha256}
        return self._run("consume", "settle_service_credit", actor, idem, request, now, self._consume)

    def release(self, actor: str, lot_id: str, *, idem: str, now: int) -> Dict[str, Any]:
        return self._run("release", "settle_service_credit", actor, idem, {"lot_id": lot_id}, now, self._release)

    def void(self, actor: str, lot_id: str, reason: str, *, idem: str, now: int) -> Dict[str, Any]:
        request = {"lot_id": lot_id, "reason": reason}
        return self._run("void", "void_service_credit", actor, idem, request, now, self._void)

    def record_failure(self, actor: str, agreement_id: str, obligation_id: str, *, idem: str,
                       now: int) -> Dict[str, Any]:
        request = {"agreement_id": agreement_id, "obligation_id": obligation_id}
        return self._run("failure", "record_service_obligation", actor, idem, request, now, self._failure)

    def close_obligation(self, actor: str, obligation_id: str, outcome: str, *, idem: str,
                         now: int) -> Dict[str, Any]:
        request = {"obligation_id": obligation_id, "outcome": outcome}
        return self._run("close_obligation", "settle_service_credit", actor, idem, request, now, self._close)

    def freeze(self, actor: str, holder: str, *, idem: str, now: int) -> Dict[str, Any]:
        return self._run("freeze", "freeze_holder", actor, idem, {"holder": holder}, now, self._freeze)

    def expire_due(self, actor: str, *, idem: str, now: int) -> Dict[str, Any]:
        """Expire lots past their expiry and release reservations past their window."""
        return self._run("expire", "settle_service_credit", actor, idem, {}, now, self._expire)

    # ------------------------------------------------------------------ engine
    def _run(self, kind: str, action: str, actor: str, idem: str, request: Dict[str, Any], now: int,
             plan) -> Dict[str, Any]:
        if not idem:
            raise E0Error("idempotency key required")
        body_hash = sha256_canonical({"kind": kind, "actor": actor, "request": request})
        seen = self.state["idempotency"].get(idem)
        if seen is not None:
            if seen["body_sha256"] != body_hash:
                raise E0Error(f"idempotency key {idem!r} reused for a different request")
            return copy.deepcopy(seen["result"])
        if actor not in self.permits.get(action, frozenset()):
            raise E0Error(f"{actor!r} holds no permit for {action}")
        if actor not in self.scope:
            raise E0Error(f"{actor!r} is not a founder-controlled instance in scope")
        changes = plan(actor, request, now)        # validates; raises E0Error before any write
        event = {"kind": kind, "actor": actor, "idem": idem, "body_sha256": body_hash, "ts": now, **changes}
        _check_postings(event["postings"])
        _apply(copy.deepcopy(self.state), event)   # dry run: a refused posting writes nothing
        self._commit(event)
        return copy.deepcopy(self.state["idempotency"][idem]["result"])

    def _commit(self, event: Dict[str, Any]) -> None:
        entry = {"seq": len(self.journal), "prev_hash": self.journal[-1]["entry_hash"] if self.journal else GENESIS,
                 "event": copy.deepcopy(event)}
        entry["entry_hash"] = sha256_canonical(entry)
        self.journal.append(entry)       # record, then apply (SIK-I7 order)
        _apply(self.state, entry["event"])

    # ------------------------------------------------------------------ validation and planning
    def _live_lot(self, lot_id: str, *statuses: str) -> Dict[str, Any]:
        lot = self.state["lots"].get(lot_id)
        if lot is None:
            raise E0Error(f"unknown lot {lot_id!r}")
        if lot["status"] not in statuses:
            raise E0Error(f"lot {lot_id!r} is {lot['status']}, not {'/'.join(statuses)}")
        return lot

    def _not_frozen(self, *instances: str) -> None:
        for i in instances:
            if i in self.state["frozen"]:
                raise E0Error(f"{i!r} is frozen after revocation")

    def _issue(self, actor, r, now):
        if r["class_id"] not in self.classes:
            raise E0Error(f"unknown resource class {r['class_id']!r}")
        if not isinstance(r["quantity"], int) or isinstance(r["quantity"], bool) or r["quantity"] <= 0:
            raise E0Error("quantity must be a positive integer")
        if r["holder"] not in self.scope:
            raise E0Error(f"holder {r['holder']!r} is outside the founder-controlled scope")
        if r["lot_id"] in self.state["lots"]:
            raise E0Error(f"lot {r['lot_id']!r} exists")
        if not 0 < r["ttl"] <= self.max_ttl:
            raise E0Error(f"ttl must be in (0, {self.max_ttl}]")
        self._not_frozen(r["holder"])
        window = [l for l in self.state["lots"].values()
                  if l["holder"] == r["holder"] and l["class_id"] == r["class_id"] and l["issued_at"] > now - self.period]
        # Voided and expired lots still count: a cap cannot be refilled by voiding.
        if sum(l["quantity"] for l in window) + r["quantity"] > self.cap_per_period:
            raise E0Error(f"cap of {self.cap_per_period} {r['class_id']} per period exceeded for {r['holder']!r}")
        lot = asdict(ServiceCreditLot(r["lot_id"], r["class_id"], r["quantity"], actor, r["holder"], now, now + r["ttl"]))
        return {"lots": {lot["lot_id"]: lot},
                "postings": [(f"issuance:{actor}", r["class_id"], -r["quantity"]),
                             (f"available:{r['holder']}", r["class_id"], r["quantity"])],
                "result": {"lot_id": lot["lot_id"], "status": "issued"}}

    def _reserve(self, actor, r, now):
        a = Agreement(**r["agreement"])
        lot = self._live_lot(r["lot_id"], "issued")
        if lot["expires"] <= now:
            raise E0Error("lot expired")
        if a.consumer != lot["holder"]:
            raise E0Error("agreement consumer is not the lot holder")
        if a.provider not in self.scope or a.consumer not in self.scope:
            raise E0Error("agreement party outside the founder-controlled scope")
        if a.provider == a.consumer:
            raise E0Error("provider and consumer must differ")
        if a.class_id != lot["class_id"]:
            raise E0Error("resource classes never convert into each other")
        if a.quantity != lot["quantity"]:
            raise E0Error("a reservation covers one whole lot")
        if not a.evidence_sha256 or a.expires <= now:
            raise E0Error("agreement needs delivery evidence and a future expiry")
        known = self.state["agreements"].get(a.agreement_id)
        if known is not None and known != asdict(a):
            raise E0Error("agreement id reused with other terms")
        self._not_frozen(a.consumer, a.provider)
        until = min(a.expires, lot["expires"])
        new = dict(lot, status="reserved", agreement_id=a.agreement_id, reserved_until=until)
        return {"lots": {lot["lot_id"]: new}, "agreements": {a.agreement_id: asdict(a)},
                "postings": [(f"available:{lot['holder']}", lot["class_id"], -lot["quantity"]),
                             (f"reserved:{lot['holder']}", lot["class_id"], lot["quantity"])],
                "result": {"lot_id": lot["lot_id"], "status": "reserved", "until": until}}

    def _consume(self, actor, r, now):
        lot = self._live_lot(r["lot_id"], "reserved")
        a = self.state["agreements"][lot["agreement_id"]]
        if now >= lot["reserved_until"]:
            raise E0Error("reservation window closed")
        if r["evidence_sha256"] != a["evidence_sha256"]:
            raise E0Error("delivery evidence does not match the agreement")
        self._not_frozen(a["consumer"], a["provider"])
        new = dict(lot, status="consumed")
        return {"lots": {lot["lot_id"]: new},
                "postings": [(f"reserved:{lot['holder']}", lot["class_id"], -lot["quantity"]),
                             (f"consumed:{a['provider']}", lot["class_id"], lot["quantity"])],
                "result": {"lot_id": lot["lot_id"], "status": "consumed"}}

    def _release(self, actor, r, now):
        lot = self._live_lot(r["lot_id"], "reserved")
        self._not_frozen(lot["holder"])
        return self._release_changes(lot, "released")

    @staticmethod
    def _release_changes(lot, label):
        new = dict(lot, status="issued", agreement_id=None, reserved_until=None)
        return {"lots": {lot["lot_id"]: new},
                "postings": [(f"reserved:{lot['holder']}", lot["class_id"], -lot["quantity"]),
                             (f"available:{lot['holder']}", lot["class_id"], lot["quantity"])],
                "result": {"lot_id": lot["lot_id"], "status": label}}

    def _void(self, actor, r, now):
        if not r["reason"]:
            raise E0Error("void needs a reason")
        lot = self._live_lot(r["lot_id"], *LIVE)
        source = "available" if lot["status"] == "issued" else "reserved"
        new = dict(lot, status="voided")
        # Compensating entry: the exact inverse of the issue (and of the reservation, if any).
        return {"lots": {lot["lot_id"]: new},
                "postings": [(f"{source}:{lot['holder']}", lot["class_id"], -lot["quantity"]),
                             (f"issuance:{lot['issuer']}", lot["class_id"], lot["quantity"])],
                "result": {"lot_id": lot["lot_id"], "status": "voided"}}

    def _failure(self, actor, r, now):
        a = self.state["agreements"].get(r["agreement_id"])
        if a is None:
            raise E0Error("unknown agreement")
        if r["obligation_id"] in self.state["obligations"]:
            raise E0Error("obligation exists")
        lots = [l for l in self.state["lots"].values()
                if l["agreement_id"] == r["agreement_id"] and l["status"] == "reserved"]
        changes: Dict[str, Any] = {"lots": {}, "postings": []}
        for lot in lots:           # the reservation is released; the provider owes delivery
            c = self._release_changes(lot, "released")
            changes["lots"].update(c["lots"])
            changes["postings"] += c["postings"]
        ob = asdict(Obligation(r["obligation_id"], a["agreement_id"], a["provider"], a["consumer"],
                               a["class_id"], a["quantity"]))
        changes["obligations"] = {ob["obligation_id"]: ob}
        changes["result"] = {"obligation_id": ob["obligation_id"], "status": "open", "released": sorted(l["lot_id"] for l in lots)}
        return changes

    def _close(self, actor, r, now):
        ob = self.state["obligations"].get(r["obligation_id"])
        if ob is None or ob["status"] != "open":
            raise E0Error("no open obligation with that id")
        if r["outcome"] not in ("compensated", "disputed", "expired"):
            raise E0Error("outcome must be compensated, disputed or expired")
        # Obligations are records, not credits: closing one moves no balance.
        return {"obligations": {ob["obligation_id"]: dict(ob, status=r["outcome"])}, "postings": [],
                "result": {"obligation_id": ob["obligation_id"], "status": r["outcome"]}}

    def _freeze(self, actor, r, now):
        if r["holder"] in self.state["frozen"]:
            raise E0Error("already frozen")
        return {"frozen": [r["holder"]], "postings": [], "result": {"frozen": r["holder"]}}

    def _expire(self, actor, r, now):
        changes: Dict[str, Any] = {"lots": {}, "postings": []}
        expired, released = [], []
        for lot in sorted(self.state["lots"].values(), key=lambda l: l["lot_id"]):
            if lot["status"] == "reserved" and (now >= lot["reserved_until"] or now >= lot["expires"]):
                c = self._release_changes(lot, "released")
                changes["postings"] += c["postings"]
                lot = c["lots"][lot["lot_id"]]
                changes["lots"][lot["lot_id"]] = lot
                released.append(lot["lot_id"])
            if lot["status"] == "issued" and now >= lot["expires"]:
                changes["lots"][lot["lot_id"]] = dict(lot, status="expired")
                changes["postings"] += [(f"available:{lot['holder']}", lot["class_id"], -lot["quantity"]),
                                        ("expired", lot["class_id"], lot["quantity"])]
                expired.append(lot["lot_id"])
        changes["result"] = {"expired": expired, "released": released}
        return changes

    # ------------------------------------------------------------------ audit
    def verify_chain(self) -> bool:
        prev = GENESIS
        for i, e in enumerate(self.journal):
            body = {k: v for k, v in e.items() if k != "entry_hash"}
            if e["seq"] != i or e["prev_hash"] != prev or sha256_canonical(body) != e["entry_hash"]:
                return False
            prev = e["entry_hash"]
        return True

    def check_invariants(self) -> List[str]:
        """Balances recomputed from lots must equal the posted balances. Empty list means sound."""
        problems: List[str] = []
        expect: Dict[str, Dict[str, int]] = {}

        def add(acc, cls, q):
            expect.setdefault(acc, {})
            expect[acc][cls] = expect[acc].get(cls, 0) + q

        for lot in self.state["lots"].values():
            q, c = lot["quantity"], lot["class_id"]
            if lot["status"] != "voided":
                add(f"issuance:{lot['issuer']}", c, -q)
            if lot["status"] == "issued":
                add(f"available:{lot['holder']}", c, q)
            elif lot["status"] == "reserved":
                add(f"reserved:{lot['holder']}", c, q)
            elif lot["status"] == "consumed":
                add(f"consumed:{self.state['agreements'][lot['agreement_id']]['provider']}", c, q)
            elif lot["status"] == "expired":
                add("expired", c, q)
        live = {a: {c: v for c, v in row.items() if v} for a, row in self.state["balances"].items()}
        live = {a: row for a, row in live.items() if row}
        expect = {a: {c: v for c, v in row.items() if v} for a, row in expect.items()}
        expect = {a: row for a, row in expect.items() if row}
        if live != expect:
            problems.append("posted balances differ from balances recomputed from lots")
        for acc, row in self.state["balances"].items():
            for c, v in row.items():
                if v < 0 and not acc.startswith("issuance:"):
                    problems.append(f"negative balance {acc} {c} {v}")
        totals: Dict[str, int] = {}
        for row in self.state["balances"].values():
            for c, v in row.items():
                totals[c] = totals.get(c, 0) + v
        problems += [f"class {c} does not sum to zero" for c, v in totals.items() if v]
        return problems


def _check_postings(postings: List[Tuple[str, str, int]]) -> None:
    totals: Dict[str, int] = {}
    for _, c, q in postings:
        totals[c] = totals.get(c, 0) + q
    if any(totals.values()):
        raise E0Error("unbalanced postings")


def _apply(state: Dict[str, Any], event: Dict[str, Any]) -> None:
    for acc, c, q in event.get("postings", []):
        row = state["balances"].setdefault(acc, {})
        row[c] = row.get(c, 0) + q
        if row[c] < 0 and not acc.startswith("issuance:"):
            raise E0Error(f"posting would make {acc} negative")
    for lot_id, lot in event.get("lots", {}).items():
        state["lots"][lot_id] = copy.deepcopy(lot)
    for k, v in event.get("agreements", {}).items():
        state["agreements"][k] = copy.deepcopy(v)
    for k, v in event.get("obligations", {}).items():
        state["obligations"][k] = copy.deepcopy(v)
    for h in event.get("frozen", []):
        state["frozen"].append(h)
    state["idempotency"][event["idem"]] = {"body_sha256": event["body_sha256"], "result": event["result"]}


def replay(journal: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Rebuild the full state from the journal alone."""
    state = _empty_state()
    prev = GENESIS
    for i, e in enumerate(journal):
        body = {k: v for k, v in e.items() if k != "entry_hash"}
        if e["seq"] != i or e["prev_hash"] != prev or sha256_canonical(body) != e["entry_hash"]:
            raise E0Error(f"journal broken at entry {i}")
        _apply(state, e["event"])
        prev = e["entry_hash"]
    return state
