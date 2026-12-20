# SIK adaptation for `symbolic_math_lab`: symbolic research service

**Status:** proposed, for founder review. **Base:** SIK `main` at `2f80921`,
root profile `speace-cell-v0.4`. This document changes no charter text,
`Self`, policy, root profile or role, and authorises no run or implementation.

| Part | State |
| :--- | :--- |
| Phases 0–D symbolic/evolutionary search, preregistrations, Python verification | implemented in `symbolic_math_lab` |
| Phase E recursive self-improvement | proposed there |
| Phases F/G multi-agent architecture | planned there |
| SIK kernel, profiles, project rules, `AgentHandle` | implemented in SIK `main` |
| Derived profile `symbolic-math-cell-v0.1` with S-rules | planned, founder-signed |
| Operation catalogue entries | planned, reusing lab-brain L1 |

## 1. Decision: derive, do not fork

As for `q_speace` and `genAI_lab_brain`: a derived profile stricter than the
root, project rules for connected agents, and typed operations behind the
gate. The kernel code is not edited for this substrate.

## 2. Tools versus guarantees

Tools an agent may call on its own data: formula search with declared
primitives, cost-vector evaluation, duplicate checks, preregistration draft
hashing. Guarantees no agent controls: frozen preregistered protocols and
hashes, held-out test problems, equal-cost baselines, promotion gates for
strategy changes. Agents propose studies and take part as seats; they do not
activate guarantees.

## 3. Tiers

| Tier | Depth | Operations |
| :--- | :--- | :--- |
| Read | `d0` | Reports, roadmap, phase results and limits |
| Tools | `d1` | Search/evaluation on supplied problems within budget |
| Propose | `d2` | Preregistration drafts, strategy candidates, study proposals |
| Never | — | Editing frozen files/protocols, reading held-out problems, self-promotion of strategies, record writes, admission |

## 4. Limits carried over

Results are in-domain, noise-free and grammar-bound unless a preregistered
study says otherwise; no general mathematical discovery, AGI or ASI claim.
Phase F/G multi-agent work enters only as proposal-only benchmark with
baseline, uncertainty and vector metrics, never a global fitness or trust
score.

## 5. Contributions to the generic kernel

Sections 1–4 adapt SIK to `symbolic_math_lab`. This section records practices
the laboratory has tested on itself (at `34d911b`) that SIK can adopt in
general, and the catalogue entry for its search engine.

### 5.1 Second implementation of critical code (S1)

The laboratory rewrote its engine in Python from the specification and
compared every outcome: 1440/1440 identical in phase C, 540/540 in phase D,
and one duplicate-detection defect that a single implementation did not show.

SIK needs the same where trust depends on identical bytes: canonical hashes,
signing bodies, ledger replay. The first verifiers outside Python will likely
be JavaScript (Lab Studio, its Dots, browser pages), and a naive check does not
agree with SIK today (checked 2026-12-10):

| Case | Python (`sik`) | `JSON.stringify` (Node) |
| :--- | :--- | :--- |
| `1e-05` | `1e-05` | `0.00001` |
| `NaN` | `NaN` (accepted; not valid JSON) | `null` |
| Keys with characters above U+FFFF | sorted by code point | sorted by UTF-16 code unit |
| Separators | `sik/canonical.py` `", "`/`": "`; `sik/crypto.py` signing `","`/`":"` | both forms must be reproduced |

Proposal: conformance vectors (`tests/vectors/canonical.json`) with expected
bytes and SHA-256 for both forms; a Python probe; a reference JavaScript check
kept outside `sik/` that must pass the same vectors; and a founder decision to
refuse `NaN` and infinities at hashing time. No released record contains them
(text search of `profiles/`, `reports/` and the registry), so no existing hash
would change. `b_speace` already refuses them by invariant (see
[`b_speace.md`](b_speace.md) §5, B5).

### 5.2 Evidence tags (S2)

| Tag | Meaning | Supports |
| :--- | :--- | :--- |
| `RUN` | Executed; code and outputs in the repository | The stated numbers, under the stated settings |
| `PREREG` | Executed under a protocol frozen and hashed before the run | The preregistered conclusions, within scope |
| `XIMPL` | Reproduced by a second implementation | Independence from one code base |
| `SPEC` | Specified and unit-tested, not run as an experiment | Nothing about performance |
| `DEV` | Run on a development set used to choose parameters | Engineering decisions only |
| `LIT` | Published literature | Reasons for a design choice |
| `PLAN` | Proposal | Nothing until run with predictions written first |

Use them beside "implemented / planned / deferred" in adaptation and
`spece-macro` state tables, as an `evidence` field in ecosystem-registry
records (the MUSE survey is `RUN` for "page exists", never for "agent is
reliable"), and in work-agent reports.

### 5.3 Requirements for evolution releases (S3)

`EvolutionRelease` (`spece_macro/phase45.py`) already binds a release to a pull
request, an auditor, a canary profile, a baseline and a rollback manifest.
Phase E and phase C results add:

1. **Fixed layer**: the proposer cannot modify verifier, task generator,
   protocol, budget or promotion rule (phase E level Ψ; `EGK-E6` applied to the
   evaluation apparatus).
2. **Fresh evaluation set**: promotion is decided on tasks never used before;
   an invariant check is necessary but is not evidence of improvement.
3. **Shifted-distribution test**: in phase C the evolved strategy won in
   distribution (41.4 against 32 of 60) and lost under shift (35.0 against
   37). A gain shown only in distribution is not enough for a root release.
4. **Cost and break-even**: phase C learning cost about 140 million formulas
   per run, repaid after about 5,700 problems. A release states its adaptation
   cost and break-even, with uncertainty.

`baseline_ref` would point to a record with the fresh-set result, the shifted
result with a cost-matched random control, and the break-even estimate.

### 5.4 Catalogue entry `math.symbolic_search` (S4)

The Tools tier of §3, as an entry of the operation catalogue of
[`genai_lab_brain.md`](genai_lab_brain.md) §4:

```text
operation_id      math.symbolic_search
system_id         genai_lab_brain (hosted; engine from symbolic_math_lab)
maps_to           associative:1 tool_call
band              B1
reads             agent payload only (data points, primitive set, budget)
writes            none
budget_unit       formulas evaluated
preconditions     declared budget within the profile cap
evidence          B: RUN; C: PREREG, XIMPL
limits            as §4; advantage of evolved costs lost under shift
```

A Python engine exists: the independent phase C re-implementation
`fase_c_esml/verifica_python/esml_check.py`. Uses: hypothesis generation in
discovery cycles, checking an agent's formula against data, compact typed
payloads. Phase D event-driven activation stays a candidate (`DEV`) until its
preregistered run.

| Step | Work | Done when |
| :--- | :--- | :--- |
| S1 | Vectors, Python probe, non-finite decision, reference JavaScript check outside `sik/` | both implementations pass every vector |
| S2 | Tags in state tables, registry `evidence` field, report template | registry test requires a known tag |
| S3 | Release requirements | auditor checklist or `EvolutionRelease` probe |
| S4 | Catalogue entry once L1 exists | refused without budget; limits returned with results |

## 6. Founder decisions

1. Accept tools/guarantees split and tiers.
2. Approve derived profile scope and S-rules.
3. Decide first joint study, if any, through the lab-brain gateway.
4. Adopt the evidence tags (S2).
5. Refuse `NaN` and infinities in canonical hashing (S1).
6. Make S3 code (fields and probes) or auditor practice.
7. Host `math.symbolic_search` in `genAI_lab_brain` (S4).
