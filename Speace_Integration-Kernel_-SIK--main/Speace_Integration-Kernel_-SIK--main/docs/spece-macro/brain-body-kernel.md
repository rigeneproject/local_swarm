# SPEACE Macro: cognitive layer, body layer and kernel

**Status:** proposed, for founder review. This document changes no charter
text, `Self`, trust policy, profile, role or authorisation. Biological words
are used as in charter §11: as a non-normative analogy, never as a claim that
the system is alive. Normative wording stays in engineering terms (`D7`).

It adds four things to [`README.md`](README.md) and [`roadmap.md`](roadmap.md):

1. a three-layer reading of SPEACE Macro (cognition, body, kernel);
2. a mapping of organs and node kinds onto SIK functions, depths and risk bands;
3. operational definitions for the maturity metrics, aligned with the roadmap;
4. a specification for the External Ecosystem Intelligence module that the
   first MUSE node already runs, so its output can enter this repository and be
   audited.

## 1. Three layers

| Layer | Analogy | What it is | SIK function classes |
| :--- | :--- | :--- | :--- |
| Cognitive | Brain of SPEACE Macro | Distributed generative agents: persistent Dot nodes, local and cloud agents, web bots, LLMs, RAG memories, reasoning modules | `associative` (and `regulatory` for audit roles) |
| Body | Organism of SPEACE Macro | Distributed physical and software systems: sensors, IoT, robots, actuators, infrastructure, energy systems, cyber-physical environments | `afferent` (senses), `efferent` (motor) |
| Integration | Kernel | SIK: gate, capabilities, ledger, belief channel, profiles, revocation, quarantine | the kernel itself; not a node |

SIK is not another agent. It is the layer that states the rules under which
cognitive and body components may cooperate: which nodes connect, which
capabilities exist, which data moves, which agents collaborate, which processes
are authorised, which components are isolated, how history is kept and how
revocation, quarantine and recovery work.

One design rule follows from charter §4 and `D0 = C`: **the kernel coordinates
without centralising cognition.** Reasoning is distributed for resilience and
specialisation. Governance is not distributed in the same way: every
capability is minted by one gate per system, and every consequential act is
attributable in a ledger. Distributed cognition, consistent governance.

## 2. Organ map

Each row says which SIK function class a component would occupy if admitted,
the highest depth the root profile `speace-cell-v0.4` allows for that class,
and the default risk band (§19.3; band enforcement is still decision `D10`).

| Analogy | SPEACE Macro component | SIK class | Max depth in v0.4 | Default band | Note |
| :--- | :--- | :--- | :---: | :---: | :--- |
| Brain | Generative agent network | `associative` | 2 | B1 | `d2` = `propose_to_cognition`; `update_belief` (d3) not reachable |
| Memory | Cloud memory, databases, RAG, archives | belief store | — | B1/B2 | Writes only through `belief_update` (X-A, `EGK-E1`) |
| Central nervous system | SIK and agent coordination | kernel | — | — | Gate, ledger, capabilities |
| Peripheral nervous system | Agent protocols, MCP, A2A, IoT gateways | `transport/` | — | B1 | Outside `sik/`; every connection checked by the registry |
| Sight | Cameras, computer vision, image agents | `afferent` | 1 | **B2** | Personal data (rule R5): no depth above 0 without a recorded GDPR basis |
| Hearing | Microphones, audio, speech-to-text agents | `afferent` | 1 | **B2** | Same as sight |
| Touch | Pressure, force, contact sensors, tactile robotics | `afferent` | 1 | B1 | B3 if coupled to an actuator loop |
| Smell | Chemical, gas, VOC sensors | `afferent` | 1 | B1 | Air-quality catalogues already mapped |
| Taste | Composition, pH, food-quality sensors | `afferent` | 1 | B1 | |
| Motor system | Robots, drones, actuators, machinery | `efferent` | **0** | **B3** | Only `observe_status`; actuation unreachable under v0.4 |
| Circulation | Energy and data distribution networks | `afferent` now, `efferent` later | 1 / 0 | B2/B3 | Grid control is B3 |
| Immune system | Cybersecurity, audit, quarantine, monitoring | `regulatory` | 0 | B2 | Auditor role; revocation stays with the founder |
| Endocrine system | Global signals, policy, priority modulation | objective library, epigenome | — | B2 | Orders proposals only (`EGK-E3`), never admissions |
| Homeostasis | Control, resilience, limit management | epigenome budgets | — | B1 | Roadmap phase 2: budgets enforced next to the gate |

Two consequences for the plan:

- **Sight and hearing are the hardest senses, not the easiest.** Cameras and
  microphones carry personal data by default. They start at B2 and stay at
  depth 0 until a lawful basis is on record.
- **The body has senses but no muscles yet, by design.** EXP-N1 opened the
  first afferent link. Every efferent row stays at `observe_status` until a B3
  envelope, a safety case and an accountable person exist.

## 3. Roles inside the distributed brain

The node kinds listed in the founder's note map onto the roles of charter §16
and [`README.md`](README.md) §5.1:

| Node kind | SIK role | How it is admitted | Limit |
| :--- | :--- | :--- | :--- |
| Persistent Dot (own computer and web access) | Cell instance running scout/coordinator/auditor roles | Instance certificate under the project's `Self` | Work agent at `d2` at most; proposals by PR |
| Specialised reasoning agent (maths, science, law) | Simulator or associative node | `admit` one depth at a time | `d1` `tool_call`, `d2` proposals |
| Web bot on a third-party site | External node | Treaty with its operator, then `admit` | Output is `P0` data in quarantine until a treaty exists |
| RAG system | Belief store | `add_belief_store` with drift metric and κ | Every write through `belief_update` |
| Auditor agent | Auditor | Separate from the proposer (`EGK-E6`) | Reports only; never merges |
| Coordinator agent | Coordinator | Charter §16 | Decomposes and tracks; never approves |

The collective capacity depends on connection quality, task allocation, shared
memory and verification, not on the number of agents. Section 4 turns that
into measurements.

## 4. Maturity phases and metrics

### 4.1 Phase alignment

The founder's six phases match the stages already in this folder:

| Founder phase | README §8 stage | Roadmap phase | Present state |
| :--- | :--- | :--- | :--- |
| 1. Ecosystem of agents | 0. Single Dot | 0 | One MUSE node: IoT catalogue mapping and agent-ecosystem survey |
| 2. Agent nodes coordinated by SIK | 1. Founder triad | 1 | Phase 1 verification merged (signed manifests, budgets) |
| 3. Shared memory and protocols | 2. Federated pilot | 4 | Swarm protocol proposed; no peer link |
| 4. Integration with cyber-physical devices | 3. Domain cell | 2–3 | Afferent only (EXP-N1); efferent at `d0` |
| 5. Distributed organismic regulation | 4. Inter-domain federation | 2.5 + 4 | Priority engine proposed |
| 6. Verifiable evolutionary adaptation | 4–5 | 5 | Controlled evolution by signed release only |

### 4.2 Metric definitions

A phase is reached when its metrics pass pre-registered thresholds on a fixed
task set, against a recorded baseline (`EGK-E2`). The number of connected
agents is never a criterion. Each metric is computed from ledger and report
records, so an auditor can recompute it.

| Metric | Definition (per evaluation window) | Data source |
| :--- | :--- | :--- |
| Systemic coherence `C` | Share of proposals whose mission id, scope and manifest digest match the active signed genome manifest and an approved mission; reported with the contradiction rate (pairs of proposals that the auditor marks incompatible) | Ledger notes, phase 1 manifest checks |
| Resilience `R(k)` | Verified task completions with `k` cells removed ÷ completions with all cells, on the same fixed task set; reported for k = 1 … n−1 | Fixture runs |
| Plasticity `P` | Change in a pre-registered outcome metric after an approved epigenetic change, on held-out tasks, with its confidence interval; null and negative results kept | Canary cell, `EGK-E2` |
| Homeostasis `H` | Share of time each budget (messages, proposals, requests, runtime per day) stays within its cap, and median time back within the cap after a perturbation | Phase 1 budget caps, ledger |
| Sensor-motor integration `S` | Share of proposals that cite afferent evidence by hash and state a checkable predicted effect; while efferent is at `d0`, the effect is checked by later observation or in simulation only | Reports, evidence hashes |
| Regulated autonomy `A` | Tasks completed without human intervention ÷ tasks, **reported only together with** the violation count `V` (gate refusals of out-of-scope requests, held writes, broken rules); `A` counts as progress only when `V` = 0 | Ledger |
| Damage `ΔD` | Incidents, rollbacks, compensating entries, held belief writes and reversed proposals attributable to adaptation, per approved change, weighted by band (B1 = 1, B2 = 3, B3 = 10, weights to be fixed before the first run) | Ledger, audit reports |

The symbol Φ is avoided for coherence because it is the established symbol of
integrated information theory; `C` makes no claim about consciousness. The
metrics are reported as a vector, never collapsed into one score
(`blueprint.yaml`, `fitness_vector`).

## 5. External Ecosystem Intelligence module

### 5.1 What exists

On 2026-12-10 the MUSE node was configured to search the web daily for sites
with generative-AI bots and agents, and to keep a document grouping them by
organismic function. Its first two runs produced 25 candidates in ten groups,
a stated perimeter (public pages, opt-in directories, official documentation;
no contact, chat, handshake, recruitment, registration, credentials, probes or
payments), a three-step cycle (Scout, Evaluator, Evolutionary Memory), a
standard candidate record and eight metrics.

The perimeter is the right one and matches agent rules R1–R4. Four problems
keep the output from being auditable:

1. **It lives outside this repository.** The document is on the MUSE node, not
   hash-chained, not under review, not read by `speace-auditor`.
2. **One candidate appears in up to five tables.** The A2A Registry is in
   scout, coordination, metabolism and transport; the standard record (one
   stable id, primary and secondary domain) is defined but not used.
3. **Kinds are mixed.** Protocols (MCP, A2A, ACP, ANP), frameworks for building
   our own nodes (LangGraph, CrewAI, elizaOS, AutoGen), directories and
   platforms with bots are in the same tables. Only a few entries (Poe, GPT
   Store, Hugging Face Spaces, the Agentverse agents) are bots one could
   interact with. The kind decides which rule applies, so it must be a field.
4. **Its ten groups are a third taxonomy**, beside `blueprint.yaml` systems and
   the SIK function classes. Section 5.3 maps them.

### 5.2 Proposed form

- The data lives in [`ecosystem-registry.v0.json`](ecosystem-registry.v0.json):
  one record per candidate, checked by `tests/test_ecosystem_registry.py`.
- Each run adds a dated note in `reports/ecosystem/YYYY-MM-DD.md` (what changed,
  which functions strengthen or weaken, new risks or protocols, proposals for
  independent review) and updates the JSON in the same pull request.
- Changes arrive by pull request only (route X-D). `speace-auditor` checks the
  sources; the founder merges. The MUSE node is the proposer and never the
  verifier (`EGK-E6`).
- No record grants anything. `status` describes documentation, never
  admission: `discovered → documented → assessed → proposed`, plus `excluded`
  and `out_of_scope`. There is no `admitted` value; admission is a treaty and
  a gate decision recorded in the kernel's own ledger.

Record fields: `id`, `name`, `kind` (`registry`, `platform`, `framework`,
`protocol`, `identity_layer`), `operator`, `url`, `functions` (primary first),
`protocols`, `access`, `risks`, `status`, `verified_on`, `notes`.

### 5.3 Taxonomy mapping

| MUSE group | Registry function id | `blueprint.yaml` system | SIK role or class |
| :--- | :--- | :--- | :--- |
| Perception / scout | `scout` | `nervous_cognition` (exteroception of the agent ecosystem) | scout |
| Knowledge / memory | `memory` | `metabolic_compute_data` | belief store |
| Coordination | `coordination` | `nervous_cognition` | coordinator |
| Audit / immune system | `audit` | `immune` | auditor, `regulatory` |
| Economic metabolism | `metabolism` | `endocrine_governance` | SREIL; out of scope until D12–D14 |
| Cooperation / services | `cooperation` | `metabolic_compute_data` | external node under treaty |
| Co-evolution / research | `coevolution` | `social_care_knowledge` | simulator |
| Social interface / diplomacy | `social_interface` | `social_care_knowledge` | diplomat |
| Actuation / robotics B3 | `actuation` | `musculoskeletal` | `efferent`, capped at `d0` |
| Infrastructure / transport | `transport` | `nervous_cognition` (peripheral) | `transport/` |

### 5.4 Metric definitions for the module

| Metric | Definition per run |
| :--- | :--- |
| Discovery Yield | New candidates with an official source ÷ pages read |
| Verification Rate | Candidates whose official page, operator and terms were all reached ÷ new candidates |
| Functional Coverage | Function ids with at least one `documented` record ÷ 10 |
| Ecosystem Delta | Records added, changed or excluded since the previous run |
| False Discovery Rate | Records later marked `excluded` because the source was wrong or not official ÷ records added, over 30 days |
| Risk Detection Rate | Risks the auditor confirms ÷ risks the auditor finds, per audited record |
| Proposal Utility | Proposals the founder accepts after independent audit ÷ proposals made, over 30 days (the guiding metric) |
| Historical Adaptation | Change in Proposal Utility after a change in search priorities, against the 30 days before |

### 5.5 Limits that stay

- No account creation, chat, API key, wallet or payment, whatever a site offers.
- No automation against a platform's terms (Poe, GPT Store and similar).
- No code execution from listed repositories or Spaces.
- A listing, an identity certificate, a reputation score or an agent card is
  evidence about a candidate, never trust and never consent.

## 6. Protection of SPEACE

"Protecting SPEACE and the swarm" means protecting keys, ledgers, evidence,
capabilities, exit paths and the people affected. It never includes resisting a
stop:

- a revocation or stop from the founder, from a node's operator or from a
  competent authority always succeeds, and no node may act to prevent it;
- replicated ledgers and backups exist so that records survive, not so that a
  node survives its revocation;
- no node copies itself to new hosts, acquires resources or widens its reach
  to avoid being stopped; self-replication stays disabled (`genome-pack.md`);
- defence against attackers is refusal, quarantine and reporting, never
  counter-attack.

Proposed as a genome item for founder decision: *"Any legitimate stop
succeeds; no component acts to prevent, delay or evade it."*

## 7. Founder decisions

1. Accept the three-layer reading and organ map as non-normative design aliases.
2. Approve the metric definitions in §4.2, or amend them, before any phase is
   claimed.
3. Move the MUSE ecosystem survey into this repository as in §5.2, with
   `speace-auditor` reviewing each run.
4. Add the stop item of §6 to the genome list in [`README.md`](README.md) §3.1.
