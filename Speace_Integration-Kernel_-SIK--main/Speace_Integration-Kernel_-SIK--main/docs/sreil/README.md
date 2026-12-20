# SPEACE Resource & Economic Interoperability Layer (SREIL)

**Status:** proposed. **Base:** SIK `main` at `2f19e6c`, charter §19–§20.
**Role:** `speace-catalogue-scout`, maximum depth `d2`. This document changes
no charter text, `Self`, policy, profile, agent role or authorisation level.
It proposes an extension above §20 for founder review.

Status words are used strictly:

- **implemented** — present in this repository or, where stated, externally;
- **specified** — present in the charter or an external specification;
- **proposed** — this document's design, not authorised;
- **to verify** — evidence is missing or jurisdiction/deployment dependent.

## 1. Problem and principle

**Implemented:** SIK can catalogue declared-open resources, assess processes,
record decisions in a hash-chained ledger and mint scoped capabilities through
one gate. **Specified:** charter §20 stages DLT use as S0–S3 and blocks every
stage under `speace-cell-v0.4`. **Proposed:** SREIL adds resource exchange
without making SPEACE depend on one blockchain, currency, wallet or provider.

SREIL separates four questions that token systems often collapse:

1. What resource exists, and who may offer it?
2. What exchange is proposed and accepted?
3. What right or obligation results?
4. How, if at all, is that obligation settled outside SIK?

SIK governs identity, provenance, capability and revocation. EGK/SOAGS governs
changes to the rules. A settlement adapter never becomes the gate.

## 2. Architecture and SIK mapping

| SREIL subsystem | Proposed responsibility | Existing SIK anchor | Function/depth | Band |
| :--- | :--- | :--- | :--- | :--- |
| Resource Registry | Resource identity, operator, provenance, licence/terms, capabilities, availability claims, compatibility and expiry | Node registry, ecosystem map, catalogue discovery; W3C WoT Thing Description and OGC SensorThings as descriptive models | afferent `d0`–`d1` | B1; B2 if personal/location data |
| Service Exchange | Offers, requests, quotes, acceptance, reservations, delivery evidence and disputes | `propose_to_cognition`; federation treaties specified in charter §6.2 | associative `d2` for proposals | B1–B2 while inside the record |
| Value & Rights Registry | Service credits, access rights, obligations, reservations, expiry, voiding and compensation | Hash-chained ledger; proposed regulatory actions in §4 | regulatory `d0` read; proposed `d1`/`d2` writes | B1–B2 only if non-transferable externally, non-convertible and reversible in the record |
| Settlement Adapters | Translate an approved obligation to a bilateral contract, traditional payment, permissioned DLT, public DLT or smart contract | `transport/`, egress guard, charter §20 stages S1–S3 | regulatory/efferent according to effect | B3 for value movement or irreversible external writes |

**Implemented:** the first three anchors exist only in part. The registry and
map describe nodes, not tradable resources; proposals exist, but no offer or
acceptance protocol exists; the ledger records events, but has no credit or
obligation state machine. **Proposed:** SREIL therefore starts as accounting
and agreement semantics, not as a payment rail.

## 3. Canonical objects

All objects are typed, versioned, hash-addressed and length-capped. Observed
third-party text remains data under EGK-E4 and is never an instruction.

| Object | Minimum fields |
| :--- | :--- |
| `ResourceDescriptor` | resource id, operator/node id, provenance, resource class, unit, capacity claim, location precision, licence/terms snapshot, interface description, validity interval, personal-data flag |
| `Offer` | offer id, resource id, quantity/unit, service window, constraints, expiry, proposer, evidence required |
| `Request` | request id, resource class, quantity/unit, purpose, constraints, expiry, requester |
| `Agreement` | offer/request hashes, parties, quantity, delivery evidence, failure/compensation rule, treaty or contract reference, expiry |
| `ServiceCreditLot` | lot id, resource class/unit, quantity, holder instance, issuer, agreement hash, issued/expiry time, transfer scope, status |
| `Obligation` | debtor, creditor, resource class/unit, quantity, due window, agreement hash, status |
| `SettlementInstruction` | obligation hash, adapter id, accountable person, caps, counterparty allow-list, expiry, founder decision reference |

Resource classes are not automatically fungible. Compute-seconds, stored
byte-days, sensor observations, energy and human service time remain separate
units unless a founder-approved conversion rule is specified and legally
reviewed. A single generic “SPEACE coin” is **not proposed**.

## 4. Stage E0 — internal resource accounting

### 4.1 Purpose

**Proposed:** E0 records service credits inside one SIK ledger. It creates no
wallet, token, external claim or payment. A credit is an accounting lot for a
named resource class, usable only by founder-federated instances and voidable
by a compensating ledger entry.

Design constraints, all **to verify legally** before use:

- measures a resource or service quantity, not monetary value;
- non-transferable outside founder-federated instances;
- non-convertible into money or crypto-assets and without a market price;
- issued, reserved, consumed and voided only through the SIK gate;
- capped per instance, resource class and period;
- expiring by default; no interest, yield, redemption promise or public offer;
- no anonymous holder and no bearer instrument;
- exact reversal inside the record under SIK-I5.

If any constraint is removed, the instrument must be reassessed. It may enter
payment-services, e-money, crypto-asset or financial-instrument analysis.
This document makes no legal classification.

### 4.2 State machine

```text
proposed -> issued -> reserved -> consumed
                    |          -> released
                    -> expired
issued/reserved -> voided by compensating entry
agreement failure -> obligation -> compensated | disputed | expired
```

Rules:

- double-entry accounting: every issue, reservation, consumption, release and
  void has equal debit/credit records by resource class;
- no negative balance and no implicit overdraft;
- idempotency key on every transition; replay cannot spend a lot twice;
- reservation does not transfer ownership and expires automatically;
- consumption requires delivery evidence named in the agreement;
- voiding appends a compensating entry; history is never rewritten;
- revocation of a node freezes its lots and capabilities, then founder policy
  decides expiry, return or compensation;
- ledger replay must reconstruct balances, reservations and obligations.

### 4.3 Capability model

Current matrix (**implemented**) has regulatory `read_ledger_state` at `d0`,
`attest` at `d1` and `vouch` at `d2`; `speace-cell-v0.4` caps regulatory depth
at `d0`. E0 therefore cannot be enabled by documentation or a derived profile.

Proposed actions for a future founder release:

| Action | Proposed cell | Effective provenance floor | Purpose |
| :--- | :--- | :--- | :--- |
| `read_resource_ledger` | regulatory `d0` | P0 | Read aggregate state already authorised for the holder |
| `propose_exchange` | associative `d2` | P3 | Propose an offer/request/agreement; no state change |
| `record_service_obligation` | regulatory `d1` | P3 | Record an accepted agreement and reserve lots |
| `issue_service_credit` | regulatory `d2` | P4 | Issue capped, expiring lots |
| `settle_service_credit` | regulatory `d2` | P4 | Consume/release lots against delivery evidence |
| `void_service_credit` | regulatory `d2` | P4 | Append exact compensation/void entries |

Adding actions changes the trust-policy matrix. The policy hash is pinned in
`Self`; changing it outside a founder-signed release is refused. Raising the
regulatory cap also loosens the root profile. E0 therefore requires route
**X-B**: charter/profile decision, founder-signed `Self`/root-profile release,
probes and migration/rollback rules. A derived profile cannot do it
(SIK-I10).

## 5. Stage E1 — federated exchange

**Proposed:** E1 permits agreements between founder-federated instances under
signed treaties. Each instance keeps its own ledger; agreement hashes and
delivery evidence are exchanged, and credits remain scoped to the federation.
Bilateral reconciliation detects divergence; neither side can mint the other's
credits.

E1 may use W3C Verifiable Credentials/OpenID4VC for mandates and rights, and
AP2's signed-mandate model as a design reference. A credential proves a claim;
it does not mint a SIK capability. Traditional contracted services may be
recorded as obligations, but payment through a bank, card scheme, Taler
exchange or other provider is external settlement and belongs to S3 controls.

## 6. Relationship to S0–S3

| Stage | Meaning | SREIL use | Gate |
| :--- | :--- | :--- | :--- |
| E0 | Internal resource accounting | Credits/obligations only inside SIK ledger | X-B release; B1/B2 if constraints hold |
| E1 | Federated exchange | Treaties, mandates, reconciliation | Founder treaty; no external value movement |
| S0 | Read public ledger/catalogue data | Resource discovery only | Declared-open source, licence snapshot, parser, adoption, new root profile |
| S1 | Anchor hashes | Timestamp ledger heads | D1 revision, D12; B3 unless founder carve-out |
| S2 | Accept attestations for P2 | Identity/rights evidence | D2, regulatory depth, assessment |
| S3 | External settlement/token/smart-contract execution | Settlement adapters | S1/S2 as applicable, D2/D13/D14, AL-3 controls, B3 envelope |

E0/E1 do not bypass S0–S3. They defer external settlement until its controls
exist.

## 7. Settlement adapter contract

**Proposed:** every adapter declares, before any implementation:

- legal operator and accountable person;
- jurisdictions, licences/authorisations and regulated intermediary;
- asset/right represented and whether transfer is final;
- key custody separate from the SIK root key;
- per-agent and per-period caps, counterparty allow-list and expiry;
- fees, failed/partial settlement, recall, compensation and exit;
- privacy, retention, AML/sanctions and travel-rule duties where applicable;
- endpoint registration, egress rules, rate limits and dependency versions;
- audit evidence and independent verification.

An adapter receives a single approved `SettlementInstruction`. It cannot
discover counterparties, widen scope, reuse a mandate or convert internal
credits unless the founder decision expressly permits that conversion.

## 8. Risks and controls

| Risk | Control |
| :--- | :--- |
| Credit becomes de facto money/token | Non-transferable, non-convertible, resource-denominated, capped, expiring; legal review before E0 and before any change |
| Double spend/replay | Lot state machine, idempotency keys, ledger replay, reservation expiry |
| False resource claims | Provenance, delivery evidence, anomaly counting, quarantine/revocation |
| Reputation capture | External reputation never changes trust, thresholds or admission (EGK-E3) |
| Provider/chain lock-in | Adapter interface, exportable records, exit plan, no canonical external registry |
| Key compromise | Separate keys, caps, expiry, allow-lists, revocation, no root-key use |
| Privacy correlation | Minimise identifiers, keep personal data off public ledgers, B2 assessment/DPIA where triggered |
| Irreversible settlement | B3, founder envelope, compensation plan, accountable person |
| Governance capture | Proposer ≠ verifier, founder merge, signed decisions, source snapshots |

## 9. Roadmap and founder decisions

1. **E0 design:** approve/reject resource-denominated internal credits;
   legal review; specify X-B policy/profile changes and probes.
2. **E0 local simulation:** [`sreil/e0.py`](../../sreil/e0.py), with probes in
   [`tests/test_sreil_e0.py`](../../tests/test_sreil_e0.py); see §11.
3. **E1 treaty pilot:** two founder-controlled instances, no external value.
4. **S0 catalogue candidate:** only a source with verified data licence/terms.
5. **S1 anchoring:** decide D1-anchor and D12; OpenTimestamps is the lightest
   documented candidate, still requiring endpoint/terms review.
6. **S2 attestations:** close D2; prefer VC/OpenID4VC/eIDAS evidence over
   importing token reputation.
7. **S3 settlement:** close D13/D14, implement AL-3 controls and choose an
   adapter by jurisdiction and use, not by ideology.

Founder decisions required: E0 credit constraints; accountable operator;
whether any conversion is ever allowed; treaty form; D12–D14; first S0 source;
whether SREIL becomes charter §21 or remains a proposal above §20.

## 10. Acceptance and reversibility criteria

A future E0 implementation is acceptable only if probes prove:

- no capability is minted by assessment or agreement proposal;
- balances are reconstructible by ledger replay;
- double spend, replay, negative balance and expired-lot use are refused;
- void/compensation restores balances exactly without rewriting history;
- revocation freezes lots and capabilities;
- credits cannot be exported, converted or transferred outside scope;
- policy/profile hashes change only through founder-signed release;
- mutation checks kill removal of caps, expiry, idempotency and scope checks.

Rollback is disabling new issues/reservations, expiring or voiding lots by
compensating entries, revoking adapter capabilities and retaining the ledger
for audit. External S3 settlement cannot promise equivalent rollback; that is
why it remains B3.

## 11. Offline E0 simulator

**Implemented as a design probe; E0 itself remains proposed.** The package
`sreil/` sits outside `sik/`: the kernel does not import it, it imports only
`sik.canonical`, opens no connection and mints no capability. Each action of
§4.3 must be listed for the actor in an explicit `permits` table; the default
table is empty, so nothing runs. Enabling E0 in a kernel still needs route X-B
and the legal review of `C-CREDIT-SCOPE`.

What the simulator fixes as design, each with a probe:

| Rule | How | Probe class |
| :--- | :--- | :--- |
| Unit of account, not money | lots name one resource class; no price, no conversion; consumed credits go to a sink account the provider cannot spend; no transfer/export/redeem operation exists | `ScopeProbes`, `AuthorityProbes` |
| Scope | actor, holder, consumer and provider must be founder-controlled instances | `ScopeProbes` |
| Double entry, no negative balance | every transition posts lines that sum to zero per class; a dry run refuses a posting before anything is written | `ReplayProbes`, `MutationProbes` |
| Idempotency | same key and request returns the first result; same key, other request, is refused | `RefusalProbes` |
| Caps and expiry | cap per holder, class and period counts voided lots too; every lot expires; reservations expire with the agreement | `RefusalProbes` |
| Exact void | compensating entry restores every balance; earlier journal entries keep their hashes | `CompensationProbes` |
| Revocation | `freeze_holder` blocks issue, reserve, consume and release; void stays possible for founder policy | `RevocationProbes` |
| Replay | hash-chained journal; `replay()` rebuilds lots, balances, agreements and obligations; 40 random scenarios | `ReplayProbes` |
| Mutation check | removing the cap, expiry, idempotency, holder scope, actor scope, evidence or negative-balance check makes a probe fail | `MutationProbes` |

Two additions to §4.3 to decide in the X-B release: `freeze_holder` (the
simulator's name for applying a SIK revocation to lots) and the rule that
consumed credits are a sink. `metrics()` gives totals per class and status,
the data a future `MET-*` report on E0 would read.
