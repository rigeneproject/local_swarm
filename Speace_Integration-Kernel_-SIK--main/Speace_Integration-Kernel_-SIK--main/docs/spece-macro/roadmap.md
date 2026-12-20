# SPEACE Macro operational roadmap

**Status:** proposed implementation sequence. This document grants no authority
and changes no charter text, `Self`, policy, profile, role or capability.

The rule throughout is simple: descriptive parameters become operational only
when a signed, versioned record is checked by existing SIK mechanisms and any
effect passes the gate. Objectives, priorities, reputation and vectors never
mint capabilities.

## Phase 0 — Coherent base

- Merge validator hardening and bring the organism blueprint, genome pack,
  objective library, swarm protocol and safe assembly task onto `main`.
- Decide budget caps and the swarm-scope allow-list.
- Remove or redesign automatic PR approval before any operational swarm;
  proposer, verifier and approver remain separate.

Exit criterion: one reviewed architecture set with no competing constitution.

## Phase 1 — Verifiable identity

- Replace textual `signature_ref` values with Ed25519 signatures, key IDs and
  canonical signing bodies verified through `sik.crypto.Ed25519Root`.
- Add JSON loaders for genome manifests, epigenomes and objectives.
- Bind manifest hashes to the charter, `Self`, policy, root profile and
  regulatory register actually loaded.
- Record expiry and revocation; stale or mismatched records fail closed for
  new admissions and operational proposals.

Exit criterion: a cell can prove which signed genome it is running and reject
an expired, revoked or mismatched manifest.

## Phase 2 — Epigenome and metabolism in the kernel

- Carry restrictions and budgets in a derived profile, or in a new root
  profile if schema/policy changes require founder release.
- Extend loosening checks so an epigenome can only reduce catalogues, actions,
  proposals, runtime and resource use.
- Enforce restrictions and budgets in gate-adjacent paths such as
  `authorize`, proposal submission, ingest and discovery.
- Ledger metabolic use with units and uncertainty: compute, tokens, API
  calls, runtime and estimated energy. SREIL E0 accounting remains separate
  until route X-B and legal review.

Exit criterion: local expression is measurable and cannot widen the genome.

## Phase 2.5 — Morphogenetic priority engine

The morphogenetic layer generates auditable maps of needs, gaps and
opportunities. It is a proposal-ranking aid, not a controller.

Each priority record must state:

```text
domain, problem, affected parties, source and provenance, lawful basis,
baseline and unit, indicator, uncertainty, trade-offs, evidence,
accountable person, review date
```

Rules:

- no invented global-need or fitness score;
- impacts stay per dimension, with conflicts visible;
- ranking is allowed only inside a pre-approved mission and budget;
- output is a typed proposal or report, never a command, allocation, trust
  change or capability;
- collective memory entries keep provenance and version; belief writes still
  pass the belief channel and governance;
- reputation and anomaly evidence may inform audit, but learned reputation
  does not directly change thresholds, provenance floors or capabilities.

Exit criterion: priorities are reproducible from evidence and can be rejected
without affecting kernel authority.

## Phase 3 — Operational missions

- Require `IntegrationTask` and objective metadata for typed proposals.
- Run alignment assessment, independent audit and founder/responsible-principal
  approval before execution.
- Pre-register baseline, indicator, expected effect, risks, stop rule and
  review date; record outcome and null/negative results in the ledger.

Exit criterion: one bounded mission with measured benefit or a clean stop.

## Phase 4 — Proposal-only swarm

- Maintain treaty and peer-key registries; map every swarm scope to an
  existing SIK capability or refuse it.
- Verify signatures, expiry, revocation and persistent replay state.
- Keep transport outside `sik/`, with egress allow-lists and quarantine.
- Treat `ANNOUNCE`, `REQUEST` and `PROVIDE` as data/proposals. Peer admission
  still requires identity, accountable operator, treaty, gate, dwell and exit.

Exit criterion: three founder cells exchange signed proposals offline or over
a bounded transport with replay, quarantine and revocation probes green.

## Phase 5 — Controlled evolution

- New guidelines, objectives and genome changes arrive by PR, independent
  audit, canary cell, baseline evaluation, signed release and rollback.
- Recurrence across cells is evidence for review, not a swarm vote.
- No automatic update, self-mutation or guideline enactment.

Physical actuation, external payments/tokenised value and direct device
contact remain later B3 work requiring accountable persons, founder envelope,
safety/legal review and separate authorisation.
