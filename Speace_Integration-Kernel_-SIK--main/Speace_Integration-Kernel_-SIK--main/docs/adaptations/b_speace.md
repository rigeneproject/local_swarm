# SIK adaptation for `b_speace`: the biological substrate

**Status:** proposed, for founder review. **Base:** SIK `main` at `2f80921`,
root profile `speace-cell-v0.4`. This document changes no charter text,
`Self`, policy, root profile or role, and authorises no run, contact or
implementation.

| Part | State |
| :--- | :--- |
| Bio-electric simulation, organoid/MEA protocols, safety envelope, BCEL, P–Q–B benchmarks | implemented in `b_speace` |
| SIK kernel, profiles, project rules, `AgentHandle` | implemented in SIK `main` |
| Derived profile `b-speace-cell-v0.1` with B-rules | planned, founder-signed |
| Gate adapter in `b_speace` runtime | planned, in that repository |
| Any wetware contact | deferred; conditions in §4 |

## 1. Decision: derive, do not fork

As for `q_speace`: SIK stays the one shared constitution. Adaptation means a
derived profile stricter than the root, project rules shown to connected
agents, and an adapter that puts the SIK gate inside the `b_speace` runtime.
The kernel code is not edited for this substrate.

Hybridisation classical/quantum/biological is not a fusion of runtimes. It is
exchange of proposals, provenance-tagged observations and verifiable results
through the gate, each substrate behind its own derived profile.

## 2. What SIK supplies

| `b_speace` component | SIK function |
| :--- | :--- |
| `bioelectric/` simulators and codecs | Tool operations on the agent's own data, within budget |
| `organoid/` MEA interfaces and safety envelope | Never tier by default; see §4 |
| `interop/` q_speace ports | Proposal-only exchange; no direct substrate coupling |
| `bcel/` functional/accidental gate | Project rules: functional rules kept, metaphor never authority |
| `benchmarks/` P–Q–B | Offline comparison with baseline and uncertainty, vector metrics |
| `continuity/` transfer lab | Proposal and audit evidence only; no identity transfer claim |

## 3. Tiers

| Tier | Depth | Operations |
| :--- | :--- | :--- |
| Read | `d0` | Reports, BCEL catalogue, benchmark summaries |
| Tools | `d1` | Bio-electric simulation and codecs on supplied data |
| Propose | `d2` | Study, benchmark or adapter proposals for founder review |
| Never | — | Wetware/MEA contact, stimulation, viability-affecting control, hidden data, record writes, admission or actuation |

## 4. Conditions before any wetware contact

Cumulative, none waivable by an agent:

1. founder decision naming the accountable person and the exact system;
2. verified licence/terms and ethics/legal assessment recorded;
3. fail-closed safety envelope enforced outside agent control;
4. derived profile with efferent 0 until a root release says otherwise;
5. gate as reference monitor, kill switch bound to capability revocation;
6. provenance, quarantine and joined ledger for every observation.

Simulation stays distinct from a living system; no consciousness or sentience
claim is made or implied.

## 5. Contributions to the generic kernel: the substrate dimension

Sections 1–4 adapt SIK to `b_speace`. This section records what `b_speace`
(at `154bf68`) offers SIK in general, for every future mix of classical,
quantum and biological components. Evidence tags as in
[`symbolic_math_lab.md`](symbolic_math_lab.md) §5.2.

Today a node is described by function, depth, provenance and (planned) risk
band; nothing says on what substrate it runs. Proposal: a node attribute
`substrate` with values `P` (classical), `Q` (quantum), `B` (biological or
biomolecular). Like risk bands, a substrate **only adds requirements** and
never grants an action. An undeclared substrate counts as `P` for data and is
refused for any efferent use outside `P`.

| Id | Contribution | Source in `b_speace` | Evidence | In SIK |
| :--- | :--- | :--- | :--- | :--- |
| B1 | Calibration-anchored provenance | T006 P–Q–B telemetry gate; T003 reference assays | `SPEC` | Uncalibrated `Q`/`B` observations stay in quarantine |
| B2 | Typed safety envelopes | `organoid.WetwareSafetyEnvelope` | `SPEC`; simulated adapter only | Envelope record for every efferent node |
| B3 | Shared BCEL catalogue | `bcel/catalog.py` (20 entries) | `SPEC` | One catalogue for SIK, `q_speace`, `b_speace`; makes `D7` checkable |
| B4 | Non-compensable floors | T006 three-pillar vector, risk-transfer check | `DEV` (4 calibration, 8 held-out scenarios, same author) | Decision form for mission proposals, form only |
| B5 | Schema digests, non-finite refusal | T007 conformance manifests; AGENTS.md §2 | `SPEC` | Supports S1 in `symbolic_math_lab.md` |

**B1 — calibration-anchored provenance.** The T006 gate accepts a quantum
estimate only with `Sevo ≥ 1.5` and uncertainty `≤ 0.35`, otherwise it falls
back to a classical computation or blocks; it accepts a biosensor reading only
within 0.15 of an analytical reference (LC-MS, ICP-MS). Generalised: an
observation from a `Q` or `B` node enters as `P0` in quarantine until a
calibration record exists (reference, agreement statistic, validity window,
accountable person). The provenance a node may reach is capped by its
calibration, not by who operates it: an owned biosensor without a valid
calibration stays in quarantine. An expired calibration narrows: new readings
return to quarantine. Thresholds are declared per node at admission; the
`b_speace` values are examples.

**B2 — typed safety envelopes.** `WetwareSafetyEnvelope` bounds voltage,
current, charge density, pulse duration, frequency, temperature, pH and
viability, requires biphasic pulses and refuses anything outside or non-finite
with a typed error. It is the concrete form of the band-`B3` requirement
"hardware interlocks and actuator allow-lists" (charter §19.3). Proposal: an
envelope record bound to every efferent node (parameters with units and
bounds, command shape, interlock kind, owner, safety case, expiry, founder
signature), with a `B` variant adding ethics approval and, for human-derived
material, donor consent; `Q` and `P` variants carry device and actuator limits.
It is condition 3 of §4 written as a record. With efferent at `d0` it
authorises nothing today.

**B3 — one BCEL catalogue.** SIK keeps biological words out of normative text
by a naming rule (`D7`) and an analogy glossary (§11). `b_speace` and
`q_speace` classify each concept as functional (a testable rule) or accidental
(a metaphor removed in silicon), with a test. One shared catalogue, with an
owner and a testing repository per entry, would turn the SIK glossary into a
view of it and let a probe check every design-alias term.

**B4 — non-compensable floors.** T006 requires, per pillar, every axis above a
floor, the pillar mean above a floor and no axis dropping by more than a
maximum sacrifice; a gain on one axis cannot buy a loss on another, and moving
risk to another crisis domain is refused. It is the operational form of
`blueprint.yaml` "fitness is a vector, not a scalar", usable by the alignment
assessor with floors set per mission and per affected party. Only the form is
proposed; T006 numbers are `DEV`.

**B5 — schema digests and non-finite refusal** match the hash-bound manifests
of `spece_macro/phase1.py` and decision S1 in
[`symbolic_math_lab.md`](symbolic_math_lab.md); with it SIK, `q_speace` and
`b_speace` treat `NaN` and infinities the same way.

Not proposed: the voluntary habitat protocol (T006 C8; deciding where people
live is not a kernel function), and the continuity lab beyond its
distributed-systems primitives (§2 already limits it to evidence).

| Step | Work | Done when |
| :--- | :--- | :--- |
| B1 | `substrate` node attribute (default `P`); calibration records; quarantine of uncalibrated `Q`/`B` observations | probe: owned `B` node without calibration stays in quarantine; expired calibration narrows |
| B2 | Envelope record schema and loader; efferent admission refused without a signed envelope | probe: non-finite or out-of-range parameter refuses |
| B3 | Shared catalogue location and format; glossary as a view; term probe | every design-alias term has an entry |
| B4 | Floors as an optional decision form in the alignment assessor | no scalar total reported |

## 6. Founder decisions

1. Accept tiers and never-list.
2. Approve derived profile scope and B-rules.
3. Decide whether P–Q–B benchmarks run offline as first joint study.
4. Add the `substrate` attribute, and whether it enters `Self` or stays a node
   attribute.
5. Approve calibration-anchored provenance for `Q` and `B` nodes (B1) and the
   envelope record (B2).
6. Decide where the shared BCEL catalogue lives (proposal: SIK, as the common
   layer).
7. Adopt non-compensable floors as the assessor's decision form, form only.
