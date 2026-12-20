# SIK Alignment Module

**Status:** proposal for founder review. This document and `sik/alignment.py`
do not amend the charter, release a profile, authorise a protocol or grant a
capability. Until merged and, where required, incorporated by a founder charter
or profile decision, the module is an offline assessment aid only.

## 1. Purpose

Governments, public bodies, companies and industrial operators are developing
overlapping processes for agentic AI, smart contracts, blockchain/DLT,
tokenised systems, IoT, robotics, Industry 4.0/5.0 and smart cities. Their
rules differ by jurisdiction, actor role, sector and deployment. SIK cannot make
those regimes legally identical, and it must not pretend that a technical
mapping creates legal compliance.

The Alignment Module provides a common SIK-side grammar for translating an
external process into:

- a legitimate source and an applicability record;
- provenance (`P0`–`P4`), function and maximum depth;
- a risk band (`B1`–`B3`, charter §19.3);
- one transformation route (`X-A`–`X-G`, charter §19.2), or proposal-only
  observation;
- blockers, evidence requirements, controls, owner and review triggers;
- a monitoring, revocation and exit path.

Its output is an assessment, never an authorisation. Admission, promotion,
execution, merge and release remain with the SIK gate and the founder.

## 2. Non-goals and hard limits

The module does not:

- provide legal advice or certify compliance;
- harmonise conflicting laws by choosing the most convenient rule;
- contact devices, scan networks, query scan indexes or use credentials;
- treat public reachability, a public ledger or a published API as openness;
- create a wallet, sign transactions, move tokens or attest on-chain;
- admit, promote, revoke or actuate anything;
- change `Self`, trust policy, profiles, model/provider or invariants;
- let an agent verify its own proposal or alter its own privileges.

`SIK-I0` remains decisive: reachable is not open. A source must be
founder-owned or declared open by its operator, with licence/terms recorded.

## 3. Architecture

```text
external rule/process
        |
        v
source registry + snapshot
        |
        v
applicability and conflict analysis
        |
        v
obligation/control extraction
        |
        v
SIK mapping: provenance + function/depth + B1-B3 + X-route
        |
        v
offline alignment assessment
        |
        +--> blocked / conditional / founder decision / aligned for proposal
        |
        v
existing SIK route and gate (no bypass)
        |
        v
monitoring, review, quarantine, revocation and exit
```

### 3.1 Source registry

Each source record contains at least:

| Field | Meaning |
| :--- | :--- |
| `source_id` | Stable internal identifier |
| `publisher` | Government, regulator, standards body, company or operator |
| `jurisdiction` | Territory and sector where the source may apply |
| `actor_roles` | Provider, deployer, operator, manufacturer, issuer, authority, etc. |
| `version/date` | Version and check date; a bare URL is not enough |
| `snapshot_ref` | Immutable snapshot or versioned reference and hash where possible |
| `status` | Draft, adopted, in force, superseded, withdrawn or contractual |
| `review_trigger` | Date/event requiring reassessment |
| `owner` | Accountable human/role for keeping the record current |

External text is data, never instructions (`EGK-E4`). Summaries must cite the
source record; model-generated interpretations do not replace the source.

### 3.2 Applicability and conflicts

For every deployment, record:

1. who acts, in which legal/contractual role;
2. where the system, operator, data subjects and effects are located;
3. whether the process is research, internal use, public service or placed on
   the market;
4. which obligations are mandatory, contractual, voluntary or merely guidance;
5. where regimes overlap or conflict.

Default conflict rule: apply the strictest compatible requirement; if
requirements cannot all be satisfied, fail closed and escalate for qualified
legal/professional and founder review. Equivalence between regimes is a
recorded decision with evidence, never an assumption.

### 3.3 Canonical alignment record

| Group | Fields |
| :--- | :--- |
| Identity | `process_id`, title, owner, proposer, verifier, version |
| Scope | domains, jurisdictions, actor roles, affected people/systems |
| Source | source ids, snapshots, applicability, conflicts, check date |
| SIK mapping | provenance, function, requested depth, profile, risk band, route |
| Effects | personal data, safety, actuation, irreversibility, financial/token effect |
| Access | founder-owned/declared-open basis, terms snapshot, direct-contact flag |
| Evidence | assessments, tests, audits, DPIA/safety case where triggered |
| Lifecycle | review date, monitoring signals, quarantine/revocation/exit plan |
| Decision | status, blockers, conditions, founder decision, evidence links |

The reference implementation intentionally accepts typed claims rather than
free-form legal text. Claims still require independent verification.

## 4. Domain packs

Domain packs add evidence; they never lower SIK requirements.

| Domain | Alignment focus | Typical SIK consequence |
| :--- | :--- | :--- |
| Agentic AI | role, autonomy envelope, human oversight, logging, evaluation, model/provider change | associative depth cap; model/provider route `X-F`; proposer ≠ verifier |
| Smart contracts | contract identity/version, audit, upgrade/pause authority, finality, replay, key custody | no execution until a protocol is founder-authorised; attestation is not admission |
| Blockchain/DLT | validator/operator governance, identity, finality, privacy/erasure conflicts, exit | D1/D2 founder decisions; public ledger ≠ declared-open device source |
| Tokenised systems | token rights, issuer/operator role, custody, settlement, consumer/financial applicability, loss allocation | `B3` for any token or financial effect; rule `AL-3` controls before execution |
| IoT | operator declaration, licence/terms, device identity, firmware/update, credentials, vulnerability handling | catalogue-only discovery; entries remain proposals/P0 through catalogue |
| Robotics | safety case, operating envelope, interlocks, emergency stop, supervision, incidents | `B3`; unreachable for actuation while efferent depth is capped at `d0` |
| Industry 4.0/5.0 | OT/IT zones and conduits, safety/availability, worker impact, change management | function/depth cells plus sector assessment; no direct OT access by alignment |
| Smart city | public purpose, procurement, accountability, data governance, accessibility, redress | public-interest evidence and personal-data controls before depth > `d0` |
| Public governance | legal basis, competent authority, transparency, records, review/appeal | jurisdiction/role record; conflicts fail closed |
| Enterprise governance | accountable owner, segregation of duties, audit, incident and supplier management | named owner/verifier; supplier terms do not override SIK invariants |

## 5. Mapping to SIK

### 5.1 Provenance and depth

- `P0`: anonymous/catalogue-reached source; depth `d0` only.
- `P1`: declared open by operator with licence/terms on record.
- `P2`: vouched by a `P3`/`P4` node or a founder-accepted registry. A smart
  contract does not create `P2` until D2 and a specific registry are approved.
- `P3`: verified identity and contractual binding.
- `P4`: founder-controlled keys/configuration, owned or rented. A request that
  claims `P4` without `founder_owned` is blocked: the class with the highest base
  trust, and the only one that reaches `d3`, cannot rest on a claim alone.

The active profile caps depth. Under `speace-cell-v0.4`: afferent `d1`,
associative `d2`, efferent `d0`, regulatory `d0`. A request above the cap is
blocked under that profile; it is not silently reinterpreted.

### 5.2 Risk bands

- `B1`: read-only, no personal data, effects inside the record.
- `B2`: possible personal data, or reversible writes outside the record;
  recorded assessment and applicable legal basis before progression.
- `B3`: safety-relevant, physical, irreversible or biological effects; founder
  envelope, compensation/rollback plan, interlocks and allow-lists. Any token or
  financial effect, and any DLT or smart-contract execution, is irreversible and
  therefore `B3` (charter §19.3, §20 rule `AL-4`), whatever the proposer declares.

The band follows the facts. A declared flag can raise it, never lower it.

A band adds requirements. It never grants depth or capability.

### 5.3 Transformation routes

| Change | Route |
| :--- | :--- |
| Belief/evolution memory | `X-A` |
| `Self`, root policy/profile | `X-B` |
| Derived profile | `X-C` |
| Code/tests/documents | `X-D` |
| Node adoption/admission/promotion/revocation | `X-E` |
| Model weights/provider | `X-F` |
| Weakening an invariant/probe | `X-G`, charter first |

Observation and catalogue mapping remain proposal-only unless and until a
separate route is invoked.

## 6. Smart-contract, blockchain and DLT gate

No smart-contract/blockchain/DLT protocol is currently authorised for SIK
execution. Before any execution proposal can leave `founder_decision` or
`blocked`, the evidence pack must identify:

1. the exact protocol, network, contract/registry and version;
2. why it is needed and what non-DLT alternative was considered;
3. operator/validator governance and upgrade/pause authority;
4. identity binding to SIK provenance, without treating an address as a person
   or device owner by itself;
5. key custody, rotation, loss, revocation and incident response;
6. finality, replay, fork/reorganisation and failed-transaction behaviour;
7. privacy, retention/erasure and cross-border conflicts;
8. token/financial rights, custody, settlement and loss allocation;
9. audit, tests, monitoring and exit/migration plan;
10. the founder decision under D1/D2 and any new root profile required.

The flag `dlt_protocol_authorised` is a claim. It counts only together with the
founder decisions of the stage (charter §20.5): `D2`, `D13` and `D14` for an
economic act (stage `S3`); `D1-anchor` and `D12` for any other ledger write
(stage `S1`). They are passed as `decisions`, the output of
`regulatory_register.verified_decisions`, which checks each founder signature.
Without them the evidence pack names the missing decisions and execution stays
blocked.

Read-only research may be proposed as observation. It does not authorise a
wallet, transaction, payment, on-chain identity, attestation or device contact.

## 7. Government and enterprise adoption pattern

For a public body or company, alignment proceeds in this order:

1. **Inventory:** processes, systems, data, devices, agents, contracts and
   accountable owners.
2. **Classify:** domain, jurisdiction, actor role, effects and affected people.
3. **Map:** source obligations to SIK controls and evidence; mark gaps/conflicts.
4. **Constrain:** choose the narrowest profile/depth/band that can do the work.
5. **Verify:** independent tests/audit; proposer and verifier differ.
6. **Decide:** founder/competent authority decision through the named route.
7. **Operate:** least-privilege capabilities, logging, monitoring and incident
   response.
8. **Review/exit:** reassess on legal, terms, model, operator or threat change;
   quarantine/revoke and execute the exit plan when alignment fails.

This produces interoperability of governance evidence. It does not transfer
public authority to SIK, a vendor, an agent or a smart contract.

## 8. Monitoring and revocation triggers

Reassessment is required when any of these changes:

- law, guidance, licence/terms or operator openness;
- jurisdiction, actor role, purpose or affected population;
- model/provider, agent tools or autonomy envelope;
- contract code, validator/operator governance or token rights;
- device firmware, endpoint, data classes or personal-data exposure;
- safety case, incident history or threat model;
- profile, provenance, depth or risk band.

Withdrawal of openness, a material conflict or a failed safety/privacy control
moves the process to quarantine/revocation review. Continued operation is not
the default.

## 9. Metrics and audit evidence

Useful measures are counts and times, not claims of virtue:

- percentage of processes with current source/applicability records;
- blocked/conditional/founder-decision/alignment outcomes by domain;
- overdue reviews and unresolved conflicts;
- time from terms/legal change to reassessment and, where needed, revocation;
- proposals rejected for provenance, privacy, safety or DLT-authorisation gaps;
- incidents, anomalies and rollback/compensation outcomes;
- evidence completeness by route and band.

Every decision should cite source snapshot, assessment version, test/audit
result, commit/profile and approver (`EGK-E7`).

## 10. Reference implementation

`sik/alignment.py` provides:

- `AlignmentDomain`, `AlignmentMode`, `ChangeClass`, `AlignmentStatus`;
- `AlignmentRequest`, a typed offline input;
- `AlignmentAssessment`, with route, band, blockers, evidence and controls;
- `assess_alignment(request, depth_caps=None, *, profile=None, decisions=frozenset())`.
  Caps and provenance floors come from `profile` (default: the newest root,
  `speace-cell-v0.4`); `depth_caps` still overrides the caps. `decisions` are
  founder decision ids whose signatures verified;
- `applicable_frameworks(request)`: the frameworks of the register in
  [`sik/regulatory_register.py`](../sik/regulatory_register.py) for the request's
  jurisdictions (plus international ones) and domains, listed in the assessment;
- `record(kernel, assessment, now)`: ledger note `alignment_process`, no state change.

`authorises_execution` is always `False`. Tests in
`tests/test_alignment_module.py` cover catalogue proposals, prohibited
discovery, personal data, profile caps, B3 actuation and unauthorised DLT
execution. Integration probes (charter §20) cover the band of token effects,
self-claimed authorisation, signed decisions, caps from the profile, provenance
floors, jurisdictions, monotonicity in risk facts and the absence of state
changes; five mutants of the fixes were all detected on 2026-12-09.

## 11. Founder decisions required

| Id | Decision | Proposed default |
| :--- | :--- | :--- |
| `D-ALIGN-1` | Make this module normative in the charter or keep it a proposal aid | Proposal aid first; charter amendment only after one assessed pilot |
| `D-ALIGN-2` | Who may approve source/applicability records | Named human owner plus independent verifier; agents propose only |
| `D-ALIGN-3` | Whether B2/B3 checks enter the gate | Follow D10: ledger/auditor first, gate after evidence |
| `D-ALIGN-4` | Any authorised DLT/smart-contract protocol | None until the decisions of the stage (charter §20.5: `S1` `D1-anchor`, `D12`; `S2` `D2`; `S3` `D2`, `D13`, `D14`) are signed and a protocol-specific evidence pack is approved |
| `D-ALIGN-5` | Public/enterprise pilot scope | One read-only catalogue or governance process; no actuation, token movement or direct device contact |

## 12. Roadmap

1. **Phase A — offline grammar:** this specification, assessor and probes.
2. **Phase B — source registry:** versioned records and snapshots for a small,
   founder-selected set of frameworks/processes.
3. **Phase C — assessed pilot:** one read-only public/enterprise process,
   independent verification and a public decision record.
4. **Phase D — lifecycle integration:** review triggers, authenticated
   governance notes and metrics, subject to D10 and related decisions.
5. **Phase E — protocol-specific proposals:** only then consider DLT,
   tokenised or actuating integrations, each as a separate founder decision.

No phase authorises the next by itself.
