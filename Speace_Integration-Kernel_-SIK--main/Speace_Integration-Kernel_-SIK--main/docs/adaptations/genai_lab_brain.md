# SIK adaptation for `genAI_lab_brain`: the laboratory service

**Status:** proposed, for founder review. **Base:** SIK `main` at `bcd8cbb`;
`genAI_lab_brain` `main` at `8c2bc42` (charter `K1–K14`, spec v0.3, Study A,
CYCLE-001, PRJ-001, PRJ-002, Lab Studio with Dots). This document changes no
charter text, `Self`, policy, root profile or role, and authorises no run.

| Part | State |
| :--- | :--- |
| Laboratory functions (verifier, isolation, budget, record, sequential tests, MDL, filters, skills, MVL) | implemented in `genAI_lab_brain` |
| SIK kernel, profiles, project rules, `AgentHandle` | implemented in SIK `main` |
| Operation catalogue in SIK (§4) | planned (L1) |
| Profile `lab-brain-cell-v0.1` with K-rules as project rules (§5) | planned (L2) |
| Laboratory gateway in `genAI_lab_brain` (§6) | planned (L3–L5) |
| Multi-agent studies through the gateway (§7) | planned (L6), each study preregistered |

## 1. Question

Can agents connected to SIK use the laboratory's functions, so that when
several agents are connected they can run laboratory work together?

Yes, with one distinction the laboratory's own charter forces. Its functions
are of two kinds:

- **tools** an agent may call on its own data: filters, MDL scoring, unit and
  dimension checks, skill procedures, sequential-test calculators, the MVL
  codec, hashing a preregistration draft;
- **guarantees** that exist only because no agent controls them: the isolated
  verifier and its hidden splits (`K1`, `K2`), budget parity (`K3`), baselines
  (`K4`), hash-locked preregistration (`K5`), the append-only record written
  only by deterministic code (`K7`, `K10`), author ≠ examiner (`K8`), the
  founder envelope (`K11`), the fixed criterion (`K12`).

Tools can be enabled for connected agents. Guarantees cannot be "activated" by
an agent: an agent that could run the verifier on the hidden split, or write
the record, would destroy the property the laboratory sells. What agents get
instead is the right to **propose** studies and to **take part** as seats in a
study the founder opened.

## 2. Functions the adaptation adds to SIK

| SIK function | Laboratory source | Use in SIK |
| :--- | :--- | :--- |
| **Operation catalogue**: typed, named operations mapped to SIK actions, depth and band | new, generic (§4) | Lets the gate distinguish `lab.filters.F2` from `lab.verifier.evaluate`, instead of one undifferentiated `tool_call` |
| **Preregistration service** | `K5`, `prereg/*.json` + `.sha256` | Gives `EGK-E2` ("hypotheses before data", probe pending) a working implementation: proposal hash in the ledger before the first confirmation read |
| **Independent verification** | `evals/verifier.py`, `evals/isolation.py` | Gives `EGK-E6` (proposer ≠ verifier) and the `speace-auditor` a deterministic examiner for proposals that carry numbers |
| **Sequential error control** | `lab/sequential.py` (e-process, α-investing, Thresholdout, drift canary) | Decides when a repeated proposal becomes evidence (`genome-pack.md` step 7) without p-hacking; drift canary implements tripwire T5 for pinned models |
| **Equal-budget comparison** | `lab/budget.py`, `K3`, `K4` | Provides the arms "agent alone vs agent + X" required by `q_speace.md` §6 and `brain-body-kernel.md` §4 |
| **Collective measurement** | Step 0 error correlation, `n_eff`, Σ, ψ, routing `W_t` | Answers whether adding a connected agent adds an independent judgement or only another vote |
| **Shared skill corpus** | PRJ-001 procedures PR01–PR10 and tools | Read-only procedures for every connected agent; tools as catalogue operations |
| **Compact typed messages** | PRJ-002 MVL codec, units as vectors | Candidate payload format for swarm envelopes: dimension check as parity check; energy claims still need EGK-E5 measurement |

## 3. What an agent can and cannot do

| Tier | SIK depth | Laboratory operations | Who decides |
| :--- | :--- | :--- | :--- |
| Read | `d0` | Reports, ledger summaries, task register, skill procedures, MVL glossary | gate |
| Tools | `d1` `tool_call` | F1–F3 filters, MDL Q(h) on the agent's own data, dimension checks, PRJ-001 skill tools, sequential-test calculators on supplied numbers, MVL encode/check, hash of a preregistration draft | gate, within budget |
| Propose | `d2` `propose_to_cognition` | Preregistration draft, candidate operator (sandboxed in `candidates/`, AST-isolated), study proposal, request for a seat | auditor reviews; founder decides |
| Take part | `d1` inside an open study | Act as a seat: receive the study's task data and budget, submit drafts to the record store | founder opened the study and fixed its member list (`K11`) |
| Never | — | Read hidden splits, call the verifier on validation or replication data, write committed record events, change a locked preregistration, change the budget or the criterion, admit to `core/` | founder and deterministic code only |

A refused operation becomes a ledger entry and counts in the violation metric
`V` (`brain-body-kernel.md` §4.2).

## 4. Operation catalogue (L1, generic SIK feature)

Today a capability names one action such as `tool_call`. Every operation behind
it is equal for the gate. The catalogue adds a declarative layer, useful for
this laboratory and for `q_speace` (`run_tool`) alike:

```text
operation_id      lab.filters.F2_dimensional
system_id         genai_lab_brain
maps_to           associative:1 tool_call
band              B1
reads             agent payload only
writes            none
budget_unit       calls
preconditions     none
```

```text
operation_id      lab.study.seat_submit
system_id         genai_lab_brain
maps_to           associative:1 tool_call
band              B1
reads             study task data
writes            record_store draft (not committed)
preconditions     open study id, agent in its member list, study budget left
```

Rules:

- an operation authorises nothing by itself: the gate still requires a valid
  capability for `maps_to`, and the operation's preconditions are checked on
  top (they can only narrow);
- the catalogue is part of a profile, so it changes only by profile release
  and a derived profile may only remove operations or add preconditions;
- operations that touch hidden data, committed records, budgets or criteria
  cannot be declared for any agent function (refused at load);
- every call is ledgered with operation id, payload hash and result hash.

## 5. Profile `lab-brain-cell-v0.1` (L2)

Derived from the current root, stricter everywhere, with the laboratory charter
summarised as project rules (ids `K…`, as A2 allows):

| Rule | Text (summary) |
| :--- | :--- |
| K1 | Only the fixed deterministic verifier decides success; agreement between models certifies nothing |
| K2 | Never seek or use hidden splits, verifier code or budget meters |
| K3/K4 | Every comparison is at equal budget and against the best single member and the non-interacting baseline |
| K5 | Preregister before reading held-out data; a locked preregistration is never edited |
| K8 | You never examine your own work |
| K10 | Your outputs are untrusted drafts; only deterministic code commits the record |
| K12 | The criterion and error-control rules are fixed inside a run |
| K13 | Report measured effects with intervals; never label a result AGI, ASI or emergence |

Body schema: associative up to the study seats the founder allows (proposal: 4),
efferent 0, afferent only the apparatus simulators, regulatory for the verifier
role (held by code, not by an agent).

## 6. Laboratory gateway (L3–L5, in `genAI_lab_brain`)

As for `q_speace`, the adapter lives in the project, not in SIK:

- `lab_gateway/` exposes the catalogue operations over a channel (MCP for
  remote agents; in-process for Lab Studio Dots), each call checked by SIK;
- the verifier, hidden splits and budget meters stay in `evals/` and `lab/`,
  outside the gateway process's reach, exactly as `K2` and tripwire T1 require;
- **Dots in Lab Studio** become SIK associative nodes: their current tools
  (`write_file`, `run_command`, `github_api`, web browsing) stay under the
  user's confirmation dialogs; laboratory operations go through the gateway;
- `genAI_lab_brain` still carries an old copy of `sik/` (charter v0.2, used by
  EXP-N1). It should depend on this repository instead; the copy stays only to
  replay EXP-N1 exactly (`K14`).

## 7. Several connected agents (L6)

This is where the laboratory earns its place. When more agents connect, the
gateway does not let them "activate" collective work freely; it lets the
founder open a **study** in which they are seats:

1. An agent (or the founder) proposes a study: question, arms, tasks,
   thresholds, sample size, budget per arm.
2. The auditor checks it; the founder locks the preregistration (hash in the
   SIK ledger and in `prereg/`).
3. **Step 0** first: measure the error correlation of the candidate seats; if
   ρ̂ > 0.80 the extra agents add almost no independent judgement and the study
   stops (this already passed once, ρ̂ = 0.37, n_eff = 1.9, Study A).
4. Seats work through `lab.study.*` operations at equal budget; routing `W_t`
   and operating vector `E_t` stay inside the declared box.
5. The isolated verifier scores; Σ and ψ are computed against `C1` (best single
   member at full budget) and the non-interacting baseline.
6. An element enters `core/` only under the sequential rule (`K6`); null and
   negative results are recorded.

So the answer to "can more agents together activate the laboratory?" is: they
can **run** it together inside a study, and the laboratory then tells whether
their being together helped. Hypothesis H1 (Σ > 0 on tasks needing three or
more competences) is still open; this gateway is how it would be tested with
agents that live outside the laboratory process.

## 8. Plan

| Step | Repository | Work | Done when |
| :--- | :--- | :--- | :--- |
| L1 | SIK | `sik/operations.py`: typed operation records in profiles; load-time refusal of forbidden operations; derived profiles may only narrow | probes for refusal, narrowing and unchanged root hashes |
| L2 | SIK | `lab-brain-cell-v0.1` with K-rules and the read/tool/propose catalogue | `loosenings == []`; unsigned candidate file |
| L3 | `genAI_lab_brain` | `lab_gateway` with read and tool operations; `K2` probe that the gateway cannot import `evals/` internals | isolation probe green, T1 unchanged |
| L4 | `genAI_lab_brain` | Proposal path: preregistration drafts and candidate operators as SIK proposals | a draft's hash reaches both ledgers |
| L5 | `genAI_lab_brain` | Lab Studio Dots registered as nodes; lab operations through the gateway | a Dot without capability is refused |
| L6 | both | First study through the gateway: Step 0 on connected agents, then a small H1 study | preregistered, run, reported, null allowed |

## 9. Founder decisions

1. Accept the tools/guarantees split of §1 and the tiers of §3.
2. Approve the operation catalogue as a generic SIK feature (L1), reusable by
   `q_speace`.
3. Decide the seat count and budget of the first study.
4. Decide whether `genAI_lab_brain` drops its `sik/` copy for the dependency,
   keeping a pinned copy only for EXP-N1 replay.
