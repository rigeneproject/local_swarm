# SIK adaptation for `q_speace`

**Status:** proposed, for founder review. **Base:** SIK `main` at `b197c02`,
root profile `speace-cell-v0.4`; `q_speace` branch `t269-lab-brain-alignment`
(runtime T268, ledger T269-02, seed package T220/T232). This document changes
no charter text, `Self`, policy, root profile or role.

**What is implemented, planned or deferred.** This is a specification. It
authorises no implementation, and in particular none on `q_speace` frozen
modules.

| Part | State |
| :--- | :--- |
| SIK kernel, profiles, `derive`, `loosenings`, `AgentHandle`, `spece_macro` phases 1–5 | implemented (SIK `main`) |
| `q_speace` runtime T268, ledger T269-02, `evals/` T269, kill switch | implemented (`q_speace`) |
| Derived profile `Q_SPEACE_CELL_V0_1` and `profiles/q_speace-cell-v0.1.json` (A1) | implemented, **unsigned**: loads with its parent, but not as a founder release until signed |
| Project rules Q1–Q7 in the profile, shown by `AgentHandle.guide()` (A2) | implemented; probes in `tests/test_q_speace_profile.py` |
| `SIKGateLayer`, action map, MCP tools, kill-switch bridge, success experiment | planned (A3–A5, §6) |
| Earth-feed catalogues, `SeedContactLayer` admission, quantum/Sevo/orchestrator tools, multiple instances | deferred until T267 is reported and T268-25 is decided (§2.1) |

## 1. Decision: derive, do not fork

SIK is generic on purpose: it is the one constitution every SPEACE system
shares (`genome-pack.md`: a second constitution must not exist). Adapting it to
`q_speace` therefore means three things, none of which edits the kernel:

| Piece | Where it lives | Change route |
| :--- | :--- | :--- |
| Derived profile `q_speace-cell-v0.1` (stricter than v0.4) | this repository, `profiles/` | X-C, founder-signed |
| Adapter that puts the gate inside the `q_speace` runtime | `q_speace`, `q_speace/runtime/adapters/sik.py` | `q_speace` PR, T-numbered spec |
| Project rules for connected agents (added to `AGENT_RULES`) | derived profile metadata, rendered by `AgentHandle.guide()` | X-C |

A branch of this repository holds only the profile, this document and probes.
The kernel code stays identical to `main`, so a fix to SIK reaches `q_speace`
by updating the dependency, not by merging a fork.

## 2. What SIK does inside `q_speace`

`q_speace` already has a long-lived runtime (`q_speace/runtime/`, T268): an
`Environment → Layer* → Policy → Layer* → Environment` tick loop with budgets,
a model gateway, a versioned state store and a hash-chained ledger. It has no
notion of who may connect, with what authority, or how a connection is undone.
That is the part SIK supplies.

| `q_speace` component | Today | SIK function it takes | SIK mechanism |
| :--- | :--- | :--- | :--- |
| `runtime.kernel.Runtime` tick loop | Runs any policy and environment | **Reference monitor** on every action | `SIKGateLayer`: `after_act` maps the `Action` to a SIK action and checks a capability; unmapped or unauthorised → `noop` and a ledger entry |
| `runtime.contracts.Observation` | Untyped input | **Provenance tagging** | `before_act` tags each observation with its source node and provenance; unregistered sources are `P0` and go to quarantine, never to the policy as instructions (R3) |
| `runtime.resources.BudgetTracker`, `ModelGateway` | Token, time, memory, tick budgets | **Metabolic limits of the epigenome** | Profile budgets become ceilings the run config cannot exceed (roadmap phase 2) |
| `runtime.ledger` (T269-02, Appendix C) | Local reproducibility chain | **Joined audit trail** | Gate decisions are written to the SIK ledger; the runtime ledger cites their hash in the `org` namespace |
| `seed.killswitch.KillSwitch` | Sandbox stop authority | **Revocation and stop** | Trigger → `Kernel.revoke` on every capability of the run; restart only with the founder key (`brain-body-kernel.md` §6) |
| `seed.contact.SeedContactLayer` | Sandbox contact registry and assimilation gate | **Admission** | Every `ContactSpec` must be a registered SIK node; `assimilated` requires `Kernel.admit` at the target depth after dwell |
| `genome.QuantumGeneSet`, `seed` genome | Mutable parameters | **Genome vs belief stores** | Seed genome and constitution → `Self`/profile (X-B/X-C only); gene-set parameters, episodic memory, skill corpora → belief stores with drift metric and κ (X-A, `EGK-E1`) |
| `self_improvement_cortex`, self-modification plans | Proposes changes to its own code | **Proposer ≠ verifier** | Output is a proposal; code changes only by PR (X-D); never applied by the proposer (`EGK-E6`) |
| `earth_feed` (Kp, sun, tide) | Fetches public signals | **Afferent nodes** | Each source registered as a catalogue with terms snapshot; needs a new root profile because a derived profile cannot add catalogues (`SIK-I10`) |
| Real quantum backend (`qiskit` extra) | Optional cloud call | **External associative node** | `tool_call` at `d1` under the provider's terms; `noise_model` and energy/Sevo gate become profile preconditions |
| `spiking_brain_server` model | Local HTTP model | **Owned associative node** | `P4`, attested, `d2` at most |
| `remote_mcp` server | Tools for remote clients | **Inbound exposure** (charter §4.3) | Read-only tools open to `P0` callers with rate limits; any tool that writes is a belief update |
| `economy/` | Economic simulation | none | Out of scope until SREIL decisions D12–D14 |

The `q_speace` invariants (no consciousness claim, entanglement as a
computational resource only, BCEL gate, frozen modules) become **project rules**
of the derived profile, shown to every connected agent next to R1–R7.

### 2.1 Frozen modules bound the first version

`q_speace/docs/FROZEN_MODULES.md` (T266-03) freezes, until the T267 external
experiment is reported, `quantum/`, `economy/`, `singularity/`, `seed/` (except
the kill switch and the genome hash), `earth_feed.py`, `fractal_qca*.py`,
`schumann.py` and `orchestrator.py`: bug and security fixes only, **no new
feature and no new MCP tool**. So the first version touches only the active
core:

| In v0.1 | Deferred until T267 is reported |
| :--- | :--- |
| `runtime/` (gate layer, budgets, ledger link) | `earth_feed` as afferent node |
| `seed.killswitch` and genome hash (active by T266-03) | `SeedContactLayer` → `admit` |
| `self_improvement_cortex/`, `spiking_brain/memory.py` as belief stores | quantum backend, Sevo/orchestrator, EDD/CVT as callable tools |
| `bridge/`, `routing.py`, `aacm/typed_dag.py` as tasks reachable through `run_tool` | any new tool in `remote_mcp` that calls a frozen module |
| `evals/` (T269) for the success measurement (§7) | multiple `q_speace` instances (needs the deferred T268-25 control endpoint and SIK phase 4 treaties) |

The rows of the table above that name frozen modules describe the target
mapping, not v0.1 work.

## 3. Derived profile `q_speace-cell-v0.1`

Derived from `speace-cell-v0.4`; every value is equal or stricter.

| Field | v0.4 | `q_speace-cell-v0.1` | Why |
| :--- | :--- | :--- | :--- |
| `system_id` | `speace` | `q_speace` | Own `Self` (option C, `D0`) |
| afferent | d1, 32 nodes | d1, 8 nodes | Earth signals and owned sensors only |
| associative | d2, 4 nodes | d2, 3 nodes | Local model, one external agent; the third slot for the quantum backend after T267 |
| efferent | d0, 4 nodes | d0, **0 nodes** | `q_speace` actuates nothing; T217 path not started |
| regulatory | d0, 4 nodes | d0, 2 nodes | Auditor and immune monitor |
| catalogues | 4 | none at first | Earth-feed sources need a root-profile release first |
| `max_proposals` | 10 | 5 | Matches the runtime's single model semaphore |
| dwell d1 | 1 day | 3 days | As in `examples/q_speace_cell.py` |

Checked on 2026-12-10: `speace-cell-v0.4.derive(...)` with these values is
accepted and `loosenings(v0.4, q_speace-cell-v0.1)` returns `[]`.

### 3.1 Project rules (A2)

A profile may carry `project_rules`: text shown to the project's agents after
R1–R7. They are not part of the trust policy or `Self`, so they grant and
check nothing; they enter the profile hash only when present, so the hashes of
v0.1–v0.4 are unchanged. Rules:

- each starts with an id such as `Q1`; `R<n>` ids are reserved for the generic
  rules, so a project rule cannot replace one;
- at most 16 rules of at most 400 characters, no duplicate ids;
- a further derivation must keep every rule of its parent unchanged and may
  add rules (`loosenings` reports a removed or edited rule).

The q_speace rules: Q1 computational model, no consciousness claim; Q2
entanglement as a resource only; Q3 frozen modules untouched until T267; Q4
BCEL gate and tests; Q5 no real quantum backend without noise model and
energy/Sevo gate; Q6 changes by reviewed pull request, never self-applied; Q7
no actuation of any kind.

### 3.2 Release

`profiles/q_speace-cell-v0.1.json` is the unsigned release candidate
(`profile_sha256` `809afc38…`). To release it, the founder signs
`Q_SPEACE_CELL_V0_1.signing_body()` with the offline root key and writes the
file with `to_json(signature)`; a cell then loads it with
`KernelProfile.from_json(text, parent=SPEACE_CELL_V0_4, root=<public root>)`.

## 4. How a generative agent uses it

An agent never receives the kernel. It receives an `AgentHandle` for its own
node, over a channel the runtime owns: in process as a `Policy` of the runtime,
or remotely as MCP tools of `remote_mcp`.

### 4.1 Connection

1. The founder registers the agent as an `associative` node of `q_speace`
   (operator, endpoint, provenance) and signs nothing else.
2. The agent climbs the gate one depth at a time: `d0` read its output in
   quarantine, `d1` `tool_call`, `d2` `propose_to_cognition`. Each step waits
   for dwell.
3. The agent gets its handle and capabilities; capabilities expire after the
   profile's TTL and can be revoked at any time.

### 4.2 What the agent can call

| Call | Returns or does | Needs |
| :--- | :--- | :--- |
| `guide()` | R1–R7, the `q_speace` project rules, the map hash, current gaps | registration |
| `view_map()` | Read-only map: nodes, functions, depths, gaps | `d0` |
| `run_tool(name, args)` | A sandboxed `q_speace` experiment (`qspace quantum benchmark`, a fractal QCA run, an evaluation) inside the run's budgets | `d1` `tool_call` |
| `propose(cap, kind, payload)` | A typed proposal (new experiment, parameter change, new contact, code change) recorded in the ledger for the auditor | `d2` |
| `suggest_catalog(...)`, `request_promotion(...)` | A ledger note for the founder, nothing more | registration |

No call writes the genome, changes a profile, admits a node, or reaches a
device. A parameter change to the gene set is a proposal; if approved it goes
through `belief_update`, and above κ it is held for the founder.

### 4.3 Example tick

```text
task observation (evaluation item from q_speace/evals, source owned, P4)
  -> SIKGateLayer.before_act: provenance tagged, source registered, passes
policy (LLM agent, node agent-q1, d1):
  action = run_tool("aacm.typed_dag.plan", {"goal": "...", "max_steps": 20})
  -> SIKGateLayer.after_act: maps to tool_call, capability valid,
     budget left -> allowed, SIK ledger entry e1
runtime ledger: org.gate_decision = sha256(e1)
result (plan graph, cost, provenance) returns to the agent as data
policy (same agent, after promotion to d2):
  action = propose("skill", {"macro_skill": "...", "evidence": [e1, ...]})
  -> maps to propose_to_cognition; the auditor reviews; the founder decides;
     if approved the skill library write goes through belief_update
```

The example uses the active core only (§2.1). If the same agent tried
`actuate_scoped`, called a frozen module, or wrote to `QuantumGeneSet`
directly, the layer would return `noop`, log the refusal and count it in the
violation metric `V` (`brain-body-kernel.md` §4.2).

### 4.4 Interface names proposed elsewhere

A review of 2026-12-10 proposed an agent API (`sik.discover`, `sik.cognitive.*`,
`sik.memory.*`, …). Most of it maps onto calls that exist or are planned here;
names that would collide with SIK terms are renamed.

| Proposed name | Maps to | Status |
| :--- | :--- | :--- |
| `sik.discover()` (instances) | `view_map()` filtered by `system_id` | exists; renamed, because `discover` in SIK means catalogue discovery (`SIK-I9`) |
| `sik.inspect()`, `sik.capabilities()` | `view_map()`, `guide()` | exists |
| `sik.cognitive.submit/status/retrieve` | `run_tool` split into submit and retrieve, result returned with ledger provenance | new (A5) |
| `sik.memory.query()` | read of a registered belief store at `d1` | new; read only |
| `sik.memory.propose()`, `sik.evolution.propose()` | `propose(cap, kind, …)`; evolution kinds go to the phase 5 release path (`spece_macro/phase45.py`) | exists |
| `sik.audit.query()` | ledger read; today `read_ledger_state` is a `regulatory` action, so an associative agent gets a redacted summary only | design decision for the founder |
| `sik.federation.exchange()` | signed swarm envelope, treaty registry, quarantine inbox (`spece_macro/phase45.py`) | deferred with multiple instances |

The proposed privilege level "D3: privileged operations and promotion" does
not exist in SIK. Associative `d3` is `update_belief` and is unreachable under
v0.4 and this profile; promotion is never a depth, it is a founder act.

## 5. Implementation plan

| Step | Repository | Work | Done when |
| :--- | :--- | :--- | :--- |
| A1 | SIK | Derived profile file and a probe that `loosenings(v0.4, q) == []` | probe green |
| A2 | SIK | Project-rules field rendered by `AgentHandle.guide()` | test keeps rules and guide identical |
| A3 | `q_speace` | Spec T270 (or next free number), `SIKGateLayer`, action-kind map | null-layer and refusal tests pass; ablation with `enabled: false` gives the old behaviour |
| A4 | `q_speace` | `KillSwitch` → revocation bridge (`SeedContactLayer` → `admit` after T267) | trigger revokes every capability in a test run |
| A5 | `q_speace` | MCP tools `sik.guide`, `sik.view_map`, `sik.propose`, `sik.run_tool` (submit/retrieve), reaching only the active core (§2.1) | P0 caller sees read-only tools only; no tool imports a frozen module (test) |
| A6 | SIK | Root-profile release adding the earth-feed catalogues with terms snapshots | founder signature, X-B |

SIK becomes an optional dependency of `q_speace` (`pip install -e ".[sik]"`), so
`q_speace` still runs and tests without it; with the layer disabled the runtime
behaves exactly as today.

### 5.1 What the branch does not contain

A parallel tree (`core/identity`, `core/registry`, `governance/`, `federation/`
…) is not created: identity, registry, gate, capabilities, ledger, revocation
and profiles already exist in `sik/`, treaties, signed peer messages, replay
guard, quarantine inbox and evolution releases in `spece_macro/`. A second copy
would be the second constitution that `genome-pack.md` forbids. Adapters that
read Sevo or memory state read it; they never run a second metabolism or a
second memory.

## 6. Success criterion

The integration succeeds if, with the same model, compute budget, base tools
and conditions, the agent connected to `q_speace` through the gate reaches a
statistically and operationally significant gain in verified results over the
agent alone. Looking more capable is not a criterion. Preregister before the
first run, with `q_speace/evals/` (T269):

- arms: agent alone; agent + `q_speace` through the gate layer; same budget;
- tasks: a fixed set where the active core (typed planning, grounding, belief
  revision) is relevant, plus a control set where it should not help;
- outcomes: accuracy, transfer to the control set, reproducibility across
  seeds, tokens and wall time per verified result, violation count `V`;
- stop rule and analysis fixed in advance; a null result is reported.

## 7. Founder decisions

1. Confirm "derive, do not fork" (§1).
2. Approve the derived-profile values in §3.
3. Choose where the adapter lives (proposed: `q_speace`, so `sik/` keeps no
   project code and no network code).
4. Approve the T-number and scope of the `q_speace` spec for steps A3–A5.
