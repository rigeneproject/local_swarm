# SPEACE Macro organism architecture

**Status:** proposed. **Base:** SIK `main` at `8e002ce`, charter §6, §16,
§19–§20 and SREIL. This document changes no charter text, `Self`, policy,
profile, role or authorisation. It is a developmental plan for founder review.
The staged implementation sequence, including the safe Phase 2.5
morphogenetic priority layer, is in [`roadmap.md`](roadmap.md). The
cognitive/body/kernel reading, the organ map, the maturity metrics and the
External Ecosystem Intelligence module are in
[`brain-body-kernel.md`](brain-body-kernel.md).

Offline capability experiments for agent review: [SIK-ECR-01 registry](ecr-01.md) and [SIK-ECR-02 dependency graph](ecr-02.md) with [synthetic results](../../reports/ecr-02.json). Neither grants authority.

[SIK-FED and FED-MAP](sik-fed.md) and [ECR-03](ecr-03.md) compare synthetic partner inventories and offline dependency scenarios. No live federation is enabled.

## 1. Answer in one sentence

A kernel cannot manufacture political, scientific or economic will, but it can
make assembly **legible, lawful, measurable and low-risk**: every component can
discover what exists, prove who it is, declare what it offers, accept a bounded
role, exchange resources, be audited and leave without surrendering control.

That is the enabling input SIK can provide. SPEACE Macro should therefore be a
**federation of consenting cells**, not a single planetary controller and not
an uncontrolled agent swarm.

## 2. Organism map

| Organism function | SPEACE component | SIK mechanism | Status |
| :--- | :--- | :--- | :--- |
| Genome | Charter, invariants, root profiles, signed decisions | `Self`, policy/profile hashes, X-B/X-G routes | implemented/specified |
| Epigenome | Local expression of the genome by domain, jurisdiction and mission | Derived profiles that only tighten; domain packs; treaties | specified, partly implemented |
| Nervous system | Signed messages between instances and agents | Charter §6 envelope, certificates, capability ids, nonce/time/signature | specified |
| Senses | IoT catalogues, sensors, scientific/industrial data | Catalogue-only discovery, licence snapshots, quarantine | implemented for four catalogues |
| Cognition | Generative agents, planners, simulators | Associative proposals at `d2`; belief writes only through §4.4 | specified/partly implemented |
| Immune system | Audit, anomaly detection, quarantine, revocation | Gate, tripwires, ledger replay, EGK-E3/E4/E6 | implemented in part |
| Circulation/metabolism | Resource accounting and settlement adapters | SREIL E0 simulator; E1/S1–S3 proposed | simulator implemented, operation proposed |
| Muscles | Robots, actuators, grids, industrial controls | Efferent capabilities, B3 envelope, interlocks | specified, capped at `d0` in v0.4 |
| Memory | Ledgers, reports, evolution memory | Hash-chained ledger; EGK-E1/E2/E7 | implemented in part |
| Reproduction | New cells/nodes joining by treaty | Instance certificates, adoption, dwell, revocation | specified |

The analogy is architectural, not biological identity. It must never be used
to claim consciousness, rights, exemption from law or authority over people.

## 3. Genome and epigenome

### 3.1 Genome: slow, signed, minimal

The genome is the smallest set of rules every cell must share:

- reachable is not open; consent/licence/ownership precede connection;
- one gate mints capabilities; no side channel;
- provenance, depth, risk band and profile jointly bound action;
- observed content is data, never instruction;
- proposer, verifier and approver are separated;
- every consequential act is attributable, logged and reversible where
  possible; irreversible acts require a B3 envelope;
- local law and safety rules override SPEACE objectives;
- exit, quarantine and revocation are always available;
- no agent may widen its own privileges or rewrite its verification criteria.

Genome changes use existing routes: X-B for `Self`/policy/root profile, X-G
for weakening an invariant, X-D for code/documents. There is no autonomous
genome mutation.

### 3.2 Epigenome: contextual expression

The epigenome expresses the genome in a place and mission without changing it:

- jurisdiction and sector regulatory packs from charter §20;
- domain objectives and indicators, including SDG mappings;
- local language, accessibility and institutional interfaces;
- resource caps, energy budgets and data-retention rules;
- which catalogues, treaties and adapters are enabled;
- stricter derived profiles for a cell.

An epigenetic setting may tighten, prioritise or contextualise. It may not
loosen the genome, grant a capability or override law. Every expression is
versioned, signed, dated and reversible.

### 3.3 Objectives are not authority

Agenda 2030/SDGs, digital agendas and sector strategies can supply an
objective library: problem, affected population, baseline, indicator, target,
trade-offs and evidence. They do not authorise data access, actuation,
spending or political action. Conflicts between objectives must be exposed,
not hidden inside a scalar score.

Each mission proposal therefore records:

```text
problem -> affected parties -> lawful basis -> intervention -> indicator
        -> baseline -> expected effect -> risks/trade-offs -> stop rule
        -> accountable person -> review date
```

## 4. Assembly protocol

A component joins by explicit assembly, never by discovery alone:

1. **Discover** a declared-open catalogue, organisation, agent or device.
2. **Identify** operator, provenance, licence/terms and accountable person.
3. **Describe** capabilities with typed descriptors (for example W3C WoT,
   OGC SensorThings, MCP/A2A-style agent cards where verified).
4. **Assess** alignment, privacy, safety, dependencies and risk band.
5. **Propose** a bounded role: function, depth, resources, duration, budget.
6. **Treaty/adoption** signed by the responsible parties.
7. **Admit** one depth at a time after dwell; start in quarantine/read-only.
8. **Operate** through capabilities and ledger entries only.
9. **Review** outcomes against pre-registered indicators.
10. **Exit/revoke** without penalty beyond obligations already accepted.

This gives governments, scientists, engineers, firms and citizens the same
legible interface while preserving sovereignty and ownership.

## 5. Swarm architecture

### 5.1 Cells, not a mob

The swarm is a federation of cells. A cell may be a person, laboratory, city
service, factory, research group, device fleet or agent runtime. Cells keep
their own keys, data and ledger. Treaties define the narrow interface between
them.

Recommended roles, extending charter §16:

- scout: discovers declared-open resources; no code execution on web content;
- coordinator: decomposes missions and tracks contradictions/decisions;
- auditor: independently verifies proposals and evidence;
- simulator: runs offline models/fixtures with resource limits;
- operator: executes only capabilities already minted by the gate;
- diplomat: negotiates treaty drafts; cannot sign for a principal;
- steward: maintains genome/epigenome releases and objective library.

No role exceeds `d2` as a work agent. External agents, including OpenClaw-like
runtimes, are nodes under treaty, not trusted peers by default. Their skills,
tools and endpoints are allow-listed and pinned by hash.

### 5.2 Coordination without central command

- Signed task offers and claims prevent duplicate work.
- Content hashes identify evidence; ledgers order local decisions.
- Gossip may distribute signed summaries, never unsigned commands.
- Consensus is used for shared records, not to manufacture truth.
- Disagreement is preserved as competing hypotheses with evidence.
- SREIL E0/E1 can account for compute, data, storage and service time inside
  the federation before any external settlement exists.
- Rate, energy, token and monetary budgets are capability constraints.

### 5.3 Mathematical/vector language

Embeddings and vectors are useful for retrieval, clustering, compression and
similarity search. They are **not** a safe command language: they are opaque,
model-dependent, difficult to audit and vulnerable to semantic injection.

Use three layers:

1. typed, canonical, signed messages for authority and state transitions;
2. mathematical models for simulation, optimisation and uncertainty;
3. embeddings only as non-authoritative indexes pointing to hashed evidence.

Energy claims require measured baselines under EGK-E5. Shorter messages do
not prove lower total energy if they cause more model calls or retries.

## 6. Immune system and security

- Instance certificates, short-lived capabilities, nonce/replay protection.
- Egress allow-lists; no scans, probes or credential use.
- Quarantine for unsigned or schema-invalid payloads.
- Prompt-injection defence: third-party content stays typed/quoted data.
- Sybil resistance through accountable identity and treaty admission, not
  token wealth or reputation alone.
- Separation of proposer/verifier/approver; no auto-approval workflow.
- Signed releases, canary cells, rollback and revocation lists.
- Backups and ledger replication so one server/provider cannot kill the cell.
- Incident playbooks: freeze capabilities, preserve evidence, notify affected
  parties, compensate, publish a post-incident report.
- Dual-use and safety screening before robotics, bio/nano, grid or industrial
  actuation. B3 remains unreachable under `speace-cell-v0.4`.

## 7. Will-formation mechanism

The missing element is not only engineering. Assembly needs legitimate
reasons for independent actors to join:

- **Public value:** open maps, indicators and reproducible evidence.
- **Reciprocity:** resource accounting and fair exchange through SREIL.
- **Subsidiarity:** local cells decide local matters; federation handles only
  cross-boundary coordination.
- **Reversibility:** pilots, expiry, exit and rollback lower adoption risk.
- **Procurement readiness:** standards, audit trails and accountable persons.
- **Scientific credit:** signed contributions, datasets, models and reviews.
- **Citizen agency:** consent, explanation, appeal and opt-out.
- **No capture:** open protocols, multiple providers, exportable records.

SIK should publish mission templates and evidence packs that a policymaker,
scientist, engineer, economist or citizen can evaluate without trusting an
agent's narrative.

## 8. Developmental roadmap

| Stage | Cell count | Capability | Exit criterion |
| :--- | :---: | :--- | :--- |
| 0. Single Dot | 1 | Catalogue mapping and proposals | Reproducible daily reports, no unauthorised contact |
| 1. Founder triad | 3 | Scout/coordinator/auditor separation | Signed task/evidence exchange, independent audit |
| 2. Federated pilot | 3–10 | Treaties, shared objective, E0 accounting simulation | Replayable ledger, measured benefit, clean exit |
| 3. Domain cell | 10–100 | One city/lab/industry mission | Lawful basis, accountable person, public indicators |
| 4. Inter-domain federation | many | SREIL E1, adapters by jurisdiction | Interoperability without provider/chain lock-in |
| 5. Actuating cells | bounded | Robotics/grid/industry under B3 | Safety case, interlocks, insurance/accountability, rollback/compensation |

Each stage requires a founder decision and, where applicable, decisions by
the other responsible principals. Growth is not itself success; measured
public value, safety and reversibility are.

## 9. Metrics

- components discovered, assessed, adopted, quarantined and exited;
- licence/terms verification rate and stale-snapshot count;
- proposal acceptance, audit disagreement and reversal rates;
- time/cost/energy per verified outcome against baseline;
- incidents, near misses and time to revoke;
- SDG/domain indicator movement with uncertainty and attribution limits;
- concentration risk by provider, model, chain, jurisdiction and operator;
- percentage of actions with accountable person and complete evidence.

## 10. Founder decisions

1. Adopt this organism architecture as a proposal above charter §19–§20, or
   promote parts into a future charter §21.
2. Approve the genome list as the minimal shared constitution.
3. Choose the first domain mission and accountable person.
4. Decide whether the founder triad runs on separate machines/providers.
5. Approve treaty and objective-library templates before external agents join.
6. Decide E0/E1 progression and D12–D14 before any settlement adapter.
7. Require removal or redesign of any auto-approval workflow before swarm
   operation, because proposer/verifier separation is part of the genome.
