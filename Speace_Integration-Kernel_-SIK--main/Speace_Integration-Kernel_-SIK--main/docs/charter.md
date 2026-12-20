# SPEACE Integration Kernel (SIK) and interconnection charter — draft v0.2

**Status:** working draft, revision v0.2 (changes from v0.1 are listed in §15; evolution governance added in §19 with SOAGS v0.2) · **Date:** 7 December 2026 · **Project:** Rigene Project (`genAI_lab_brain`, `q_speace` and sibling repositories)
**Supersedes:** nothing. **Extends:** [`CHARTER.md`](https://github.com/rigeneproject/genAI_lab_brain/blob/main/CHARTER.md) of `genAI_lab_brain` (`K1–K14`, `T1–T6`).

---

> **Source of truth.** This is the standalone copy of the charter for the SIK repository. The kernel was first developed in [`genAI_lab_brain`](https://github.com/rigeneproject/genAI_lab_brain) (Track A), where `EXP-N1` was preregistered and run; references to `K1–K14`, `T1–T6`, `lab_specification_v0.3` and `EXP-N1` artefacts point there.

## 0. Purpose, scope and naming rule

This charter fixes how instances of the founder's projects (`q_speace` first, then sibling repositories) connect to each other and to network-reachable devices and agents. It has two parts:

1. **The SPEACE Integration Kernel (SIK)** — the mechanism every integration must pass through. It holds no trust policy of its own; it guarantees that policy cannot be bypassed (mechanism/policy separation, as in microkernels).
2. **The interconnection layers** — identity, transport, embodiment (devices), governance and compliance — each stated as invariants that sit on top of SIK.

**Naming rule (revised in v0.2, decision `D7`).** As in `lab_specification_v0.3` §1 and reporting rule `BR1` of the biological-organisation document, normative text uses engineering terms only. The four function names *afferent*, *efferent*, *associative* and *regulatory* are kept as engineering terms: they are standard in control and sensor-motor systems, and they are fixed identifiers hashed into every trust policy (renaming them would change the policy hash preregistered for `EXP-N1`). Words that describe the system as alive or as an organism (*organism*, *cell*, *immune*, *apoptosis*, *genome*, *assimilation*) appear only in the analogy glossary (§11) and in non-normative design aliases, never as claims about the system.

**Founding premise (fixed).** "Reachable" is not "open". A node is integrable only if its operator has made it available for this kind of use (licence, terms of service, published endpoint meant for public use) or the founder owns it. Devices reachable through misconfiguration — default credentials, exposed admin panels, entries found by scanning indexes such as Shodan — are excluded at the root. Accessing them is unauthorised access (in Italy, art. 615-ter c.p.; equivalent offences elsewhere), and a system built on them is illegitimate and fragile. This premise is invariant `SIK-I0` below and is not open to refinement.

**What this charter does not claim.** The existence of open IoT infrastructure is not evidence of a process that "enables" SPEACE: that infrastructure exists for unrelated reasons (community networks, testing, citizen science) and would be identical whether SPEACE existed or not. The system recruits nodes by its own choice; integration is an affordance it activates, not a signal it receives.

---

## 1. Decision `D0` — one distributed system or a federation

This decision shapes the identity registry and the protocol and is taken first.

| Option | Identity | What the registry must do | Fits |
| :--- | :--- | :--- | :--- |
| **A. Single distributed system** | One shared, replicated `Self` record; instances recognise each other as the same system | Replicate and keep `Self` consistent; a DLT or signed append-only log becomes the identity and capability registry | Copies of one mind across machines |
| **B. Federation of sibling systems** | Distinct `Self` per system; cooperation by mutual trust | Cross-system trust only; no shared `Self` | Heterogeneous swarm |
| **C. Hybrid (proposed default)** | Option A inside each project (`q_speace` is one system with many instances); option B between projects and with third parties | Per-project replicated `Self`; federation treaties between projects | Both |

**Decided: C** (founder, 7 December 2026). One replicated `Self` per project; federation treaties between projects and with third parties.

---

## 2. Layer model

| Layer | Question it answers | Main components | Governing section |
| :--- | :--- | :--- | :--- |
| `L0` Identity and membership | Who is a legitimate instance of which system? | `Self` record, root key, instance certificates, registry | §3, §6 |
| `L1` Interconnection | How do instances talk? | MCP, WebSocket transport (e.g. openclaw gateway), signed messages, shared state log | §6 |
| `L2` Embodiment | Which devices and external agents are attached, in which role, at which depth? | SIK gate, function × depth matrix, node registry | §4, §5, §7 |
| `L3` Governance and compliance | Who may change what, and under which law? | Belief channel, audit log, founder envelope, regulatory map | §4.4, §8, §9 |

SIK spans `L0`–`L3`: it is the only path by which anything enters, deepens or leaves.

---

## 3. SIK primitive objects

| Object | Definition | Who may change it |
| :--- | :--- | :--- |
| `Self` | Signed identity record of one system: system id, root public key, body schema (roles the system admits and how many nodes per role), allowed functions and maximum depths, policy hash, version. Corresponds to the genome $\Gamma_s$ of `lab_specification_v0.3` | Only through the release chain (`H5`, e-process + founder signature). Never from outside |
| `Instance` | A running copy of a system (Python process, server, CI job, openclaw node) holding a certificate signed under `Self` | Issued and revoked by the founder key or a delegated issuer key |
| `Node` | A candidate or integrated external element: `node_id` (public key or stable endpoint fingerprint), `provenance`, `claimed_function`, `endpoint`, `licence_ref`, `data_classes` | Created by discovery; state changed only by the gate |
| `Function` | One of `afferent` (sensing, data in), `efferent` (actuation, effects out), `associative` (processing by agents or models), `regulatory` (coordination, incentives, ledgers) | Fixed vocabulary; extended only by `Self` release |
| `Depth` | Integer level of integration, `0..3` (see §5) | Only the gate, one step at a time |
| `Capability` | Unforgeable token = (action, resource, limits, expiry, issuer, holder). No ambient authority | Minted only by the gate; revoked by `revoke` |
| `TrustLevel` | $\tau(n) = f(\text{provenance}, \text{verification}, \text{history})$, in $[0,1]$ | Computed by the policy module; the kernel only reads it |
| `Ledger` | Append-only, hash-chained record of every gate decision, capability mint, belief delta and revocation (extends `K7`) | Append by kernel only |

### 3.1 Provenance classes

| Class | Meaning | Example | Base trust (policy, refinable) |
| :--- | :--- | :--- | :--- |
| `P4 controlled` | Founder controls the keys and the configuration, whether the hardware is owned or rented | Own Raspberry Pi, rented cloud server under the founder's keys, own repository | 0.9 |
| `P3 verified` | Third party, identity cryptographically verified and contractually bound | Partner node with signed agreement and attested firmware | 0.7 |
| `P2 vouched` | Third party, vouched by a `P3`/`P4` node or by a registry the founder accepts (e.g. a smart-contract attestation) | Peer project instance with a valid treaty | 0.5 |
| `P1 declared-open` | Operator publicly declares the resource open for this use, under a licence or terms the system can cite | The Things Network community data, `test.mosquitto.org`, Sensor.Community / openSenseMap open data, public weather and smart-city APIs | 0.3 |
| `P0 anonymous` | No identity and no declaration | Unsigned messages on a public MQTT topic, unknown agents | 0.1 |
| `X excluded` | Reachable without authorisation | Default-credential devices, scan-index finds | never admitted (`SIK-I0`) |

Note: on a declared-open broker the **broker** is `P1`, but individual **publishers** on it are `P0` unless they sign their messages.

---

## 4. The kernel

### 4.0 Enforcement boundary (added in v0.2)

SIK mediates the founder's own components, not the outside world. An external device never presents a SIK capability; it only sends bytes to, or receives bytes from, an adapter the founder runs.

| Under kernel control | Outside kernel control |
| :--- | :--- |
| Which adapter may open a connection, to which registered endpoint (registry check in every transport, runtime egress guard) | What a remote device, broker or catalogue does with data it receives or publishes |
| Which internal action an adapter or agent may take (capabilities are rights over **internal** actions: write the perception buffer, propose, update a belief store) | The state, firmware and honesty of a remote node; a valid certificate does not make a compromised device safe |
| Which belief stores change and how (§4.4, closed list) | Parameters and training of third-party models: for them the perimeter is prompt, context and memory |
| The ledger, `Self` and the trust policy | Physical effects once an actuation has left the adapter (see `SIK-I5`) |

Consequences:
- every external protocol passes through an ingress/egress adapter in `transport/`, which is the only place mediation can happen;
- `SIK-I0` has two probes:
  - **static**: no network code in `sik/`;
  - **runtime**: [`transport/egress.py`](../transport/egress.py), a process-wide guard. Name lookup (`getaddrinfo`, `gethostbyname`) is allowed only for hosts of registered, non-revoked endpoints, and reverse lookups are refused. Every `connect`, `sendto` and `sendmsg` must go to an address resolved that way for a host that is *still* registered, so a revocation takes effect on the next packet. Any other lookup or connection fails before a packet is sent.
- Native extensions and child processes are outside the runtime guard. If they are ever used, an OS-level control (container network policy, firewall rule or proxy) is required.

### 4.1 The gate (reference monitor) — the only path

Every admission and every depth increase calls `admit(node, function, depth)`:

1. **Legitimacy check** — provenance class ≠ `X`; for `P1`, `licence_ref` resolves to a recorded licence or terms snapshot (hash stored in the ledger).
2. **Authentication** — verify signature or endpoint fingerprint against `node_id`.
3. **Trust** — compute $\tau(n)$ via the current policy module (policy hash must match `Self.policy_hash`).
4. **Threshold** — read $\theta(\text{function}, \text{depth})$ from the matrix (§5).
5. **Monotonicity** — require `depth = current_depth + 1` and dwell time at current depth ≥ $d_{\min}(\text{depth})$ with no anomalies.
6. **Decision** — if $\tau(n) \ge \theta$ mint the minimal capability set for that cell; otherwise `reject` or `quarantine`.
7. **Record, then grant** — append the decision, inputs and policy hash to the ledger; only after the entry is written do the capabilities exist and the node's depth change. If the ledger cannot record, nothing is granted and the kernel halts (fail-closed, `SIK-I7`). The same order applies to every grant: perception writes, proposals, belief deltas, `Self` releases, governance approvals. Withdrawals (quarantine, revoke) take effect even if their record then fails, and the kernel halts.

`admit` is the only function that mints capabilities. There is no other route (`SIK-I1`).

### 4.2 Capability lattice

*Clarified in v0.2.* Capabilities are separate and do not compose. Each is a right over one internal action on one resource. Holding one implies no other, and no set of capabilities yields `update_belief`. For each matrix cell (§5), the gate mints exactly that cell's minimal set, and nothing else.

The ordering below is the order of **depth** at which each action first becomes available. It is not a delegation order: `a < b` means neither that `b` contains `a` nor that a holder of `a` may obtain `b`.

```
depth:   d0               d1                        d2                      d3
         read_world       write_perception_buffer   propose_to_cognition    update_belief
         observe_status   actuate_scoped            actuate_irreversible
         read_ledger      tool_call, attest          vouch
```

### 4.3 Inbound exposure (others using the founder's projects)

Exposing `q_speace` and sibling projects through MCP, plugins or contracts is legitimate — they are the founder's own. The rule is asymmetric:

- **Read-only tools** (documentation, public skills, frameworks) may be offered to `P0` callers, with rate limits.
- **Anything that writes** into a system's memory, skill corpus, parameters or repositories is a belief update and goes through §4.4, whatever the caller's class. "Unrestricted" never applies to a write path.

### 4.4 Belief channel

**Belief stores** of a system: long-term memory, skill corpus, prompt and policy files, model parameters or adapters, the epigenome $E_t$ and the genome $\Gamma_s$.

*Closed list (v0.2).* A store is a belief store only if it is registered with the kernel (`add_belief_store`). Each registration declares a store contract:
- the store's **name**;
- its **kind** (distribution, key-value, text, skill);
- its **drift metric**;
- its **threshold $\kappa_{\text{store}}$**;
- its **rollback format**: the delta log replayed from a base snapshot, or a full snapshot id.

The names `self` and `genome` are reserved. For third-party models, only what the founder controls can be a belief store: prompts, context and memory, never the provider's weights.

For text and skill stores the metric has two levels. The reference code does not implement this yet; it supports distribution and key-value stores only:
1. a deterministic hash or rule check for structural changes (configuration, system prompts);
2. a fixed behavioural probe set of 5–10 queries.

Embedding-divergence metrics come later. $\kappa$ is calibrated with canary writes and a false-positive test. Influence on cognition does not travel only through function calls: context, training signal and memory written by an external agent shape cognition without any formal capability. So the channel, not just invocation, is gated.

Every change to a belief store is a call `belief_update(source, store, delta)`:

1. **Provenance** — record source node, its capability and its class.
2. **Drift** — measure the change against the prior. For distributional stores, $D_{\mathrm{KL}}(p_{\text{new}} \,\|\, p_{\text{prior}})$; for text and skill stores, a declared proxy (e.g. embedding-distribution divergence or behaviour change on a fixed probe set). Each store declares its metric.
3. **Gate** — if drift ≤ $\kappa_{\text{store}}$ and source holds `update_belief`, apply; otherwise route to governance (founder review or a preregistered e-process test). Nothing above threshold applies itself. Two states are distinct in the ledger: an **applied** delta (in the store) and a **held** delta (waiting for governance, in no store). A held delta becomes applied only through `governance_approve`.
4. **Reversibility** — every applied delta can be removed: the store is rebuilt from its base snapshot and the remaining deltas (decision `D4`). Removing one delta also removes those that depend on it, and every delta from the same source.
5. **Genome** — changes to $\Gamma_s$ are never belief updates; they go only through the release chain (`H5`, `K11`, `K12`).

### 4.5 Revocation and quarantine (first-class)

- `revoke(node)` — withdraws all capabilities at once, invalidates the node's belief deltas inside the reversibility window (and those derived from them), records the reason.
- `quarantine(node)` — keeps receiving the node's output into an isolated buffer for observation; it reaches no other store.
- **Triggers:** anomaly score above bound, drift above bound, capability expiry, failed re-attestation, change of licence or terms at a `P1` source, governance decision.

---

## 5. Function × depth matrix

| Depth | Meaning | Afferent | Efferent | Associative | Regulatory | Minimum provenance |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| `d0` | Observed, isolated | `read_world`, write to quarantine buffer · $\theta = 0.1$ | `observe_status` into quarantine, no actuation · $\theta = 0.1$ | read outputs into quarantine · $\theta = 0.1$ | read ledger state · $\theta = 0.1$ | `P0` |
| `d1` | Peripheral member | `write_perception_buffer` · $\theta = 0.3$ | `actuate(scoped)` with rate limit, physical bounds, reversible actions only · $\theta = 0.6$ | tool use on demand, outputs untrusted (`K10`) · $\theta = 0.3$ | `attest` on non-identity facts · $\theta = 0.6$ | afferent `P1`; efferent `P3` |
| `d2` | Cognitive contributor | — | non-reversible actuation, under founder envelope (`K11`, `T6`) · $\theta = 0.85$ | `propose_to_cognition` (proposes, never writes) · $\theta = 0.7$ | `vouch` for `P2` nodes · $\theta = 0.8$ | `P3` |
| `d3` | Belief writer | — | — | `update_belief` via §4.4 · $\theta = 0.9$ | — | `P4` (or `P3` with founder co-signature) |

Rules: the sensory periphery may be promiscuous; cognitive integration may not. Trust thresholds rise with depth. Values of $\theta$ and $d_{\min}$ are policy and refinable; the shape (monotone in depth, `P4`-only at depth 3) is invariant.

*Notation (v0.2).* Depths are written `d0…d3`, so they are not confused with the provenance classes `P0…P4`.

**Floor and reach (v0.2).** The table's "minimum provenance" is a floor. The class that can actually reach a cell is the lowest class at or above the floor whose best-case trust is at or above $\theta$; best case means attested and with no anomalies counted. With the default policy:

| Cell | `d0` | `d1` | `d2` | `d3` |
| :--- | :---: | :---: | :---: | :---: |
| afferent | `P0` | `P1` | — | — |
| efferent | `P0` | `P3` | `P4` | — |
| associative | `P0` | `P1` | `P3` | `P4` |
| regulatory | `P0` | `P3` | `P4` | — |

Every cell must be reachable by some class; the probe is `test_every_cell_is_reachable_and_matches_the_charter_table`. A `P1` source must be attested to reach `d1`, because $0.3 \times 0.85 < 0.3$. `P0` nodes never leave `d0`.

**Time (v0.2).**
- Dwell times are in seconds: `d1` 1 day, `d2` 7 days, `d3` 30 days.
- $\tau(n) = \text{base} \times \text{attestation factor} \times 0.5^{k}$, where $k$ is the number of anomalies inside the anomaly window. The root profile `speace-cell-v0.2` sets the window to 30 days. Without a window, anomalies count forever; that is the v0.1 default, kept so the policy hash preregistered for `EXP-N1` is unchanged. Without a window, one anomaly bars a `P4` node from `d3` for good.
- `d3` for a `P3` node needs a founder co-signature in addition to trust. It is not yet implemented; until then `d3` is `P4` only.

---

## 6. Instances, identity and interconnection (`L0`, `L1`)

### 6.1 Instance kinds

| Kind | Where | Notes |
| :--- | :--- | :--- |
| Server instance | Long-running Python process on an owned or rented server | Holds instance key in an OS keystore or HSM; full SIK |
| Repository instance | GitHub repository + CI jobs | CI runs are short-lived instances; they receive scoped, expiring certificates; secrets only via the platform secret store |
| Agent-runtime node | openclaw (or similar) gateway and nodes | Used as **transport and process host only** (see §6.3) |
| Edge instance | Owned single-board computer near devices | Runs a reduced SIK (gate + ledger forwarder); depth ≤ 1 locally |

### 6.2 Identity registry

- Root key held offline by the founder; instance certificates signed by root or by a delegated issuer key with limited scope and lifetime.
- `Self` records and instance certificates are published on a signed append-only log. **Decided `D1`** (founder, 7 December 2026): root key held offline; signed log replicated by git; anchoring of log hashes on a DLT deferred to a later release.
- Federation treaties (option C) are signed documents naming the other system's root key, the functions and maximum depths granted, and expiry.

### 6.3 Transport

- **Protocol:** MCP for tool and resource exchange; WebSocket (TLS 1.3, mutual authentication with instance certificates) for streaming and gateway links; MQTT (TLS where available) for devices.
- **Message envelope:** every inter-instance message carries `sender_cert`, `capability_id`, `nonce`, `timestamp`, signature. Unsigned messages are `P0` data, never commands.
- **Opaque until validated (v0.2):** a `P0` payload stays opaque bytes or a plain string in its quarantine buffer until it passes a declared schema check (`EXP-N1`: JSON with a fixed reading schema). It is never deserialised with a format that can execute code (no pickle, no YAML tags), and never interpreted as an instruction.
- **openclaw:** adopted, if adopted, as connective transport only. Its defaults — unverified community skills, open agent-to-agent networks — are the opposite of SIK. Constraints: skill registry is a closed allowlist pinned by hash; agent-to-agent links pass through `admit` like any node; no gateway runs with credentials that bypass the ledger. Its exact features must be checked against its current documentation before integration.

### 6.4 Inter-instance rules

| Rule | Statement |
| :--- | :--- |
| `R-II1` | Instances of the same system share `Self`. Being an instance raises the **trust input** to the gate up to the `d2` threshold; it creates no capability, and every depth still passes `admit` (`SIK-I1`). `d3` between instances still uses §4.4 |
| `R-II5` | CI jobs and other short-lived runs are instances with a certificate that expires with the job and a maximum depth of `d1`. They are never `P4` and never hold `update_belief` |
| `R-II2` | Instances of different systems interact only under a treaty, and only as nodes (§4.1) |
| `R-II3` | A compromised or silent instance is revoked by certificate revocation published on the log; peers check the log before accepting messages |
| `R-II4` | No instance holds the root key |

---

## 7. Ecosystem map (`L2`)

### 7.1 Node registry record

```json
{
  "node_id": "sha256:… (key or endpoint fingerprint)",
  "endpoint": "mqtts://broker.example:8883/topic/…",
  "provenance": "P1",
  "licence_ref": {"url": "…", "snapshot_sha256": "…", "retrieved": "2026-12-07"},
  "claimed_function": "afferent",
  "observed_function": "afferent",
  "data_classes": ["environmental"],
  "personal_data": false,
  "depth": 0,
  "trust": 0.30,
  "capabilities": ["cap:…"],
  "status": "quarantine | member | revoked",
  "history": {"admitted": "…", "anomalies": 0, "last_attested": "…"}
}
```

### 7.2 Discovery rules

- Discovery uses only directories and endpoints intended for discovery (network operators' public catalogues, open-data portals, published API lists). Port scanning and scan-index searches for devices are not used.
- `claimed_function` is the operator's statement; `observed_function` is what the node actually does in quarantine. A mismatch blocks promotion.
- Any source whose data may contain personal data (cameras, location, identifiers) is flagged `personal_data: true` and cannot pass depth 0 without a GDPR basis recorded (§9).

### 7.3 Initial legitimate sources (to verify one by one before use)

- Community LoRaWAN: The Things Network (application data from devices the founder registers; public network status data).
- Public MQTT test brokers: `test.mosquitto.org`, HiveMQ public broker, EMQX public broker — anything published there is public; never publish secrets or personal data; incoming data is `P0`.
- Citizen-science sensor networks: Sensor.Community, openSenseMap (open data under their stated licences).
- Public APIs: weather services, open smart-city portals, under their terms and rate limits.

---

## 8. Kernel invariants

Each invariant has a probe, in the style of `K1–K14`: a test that would fail if the invariant were broken.

| Code | Invariant | Probe | Extends |
| :--- | :--- | :--- | :--- |
| `SIK-I0` | **Legitimate sources only.** No node of class `X` is ever contacted, let alone admitted | Static: no network code in `sik/`, and every transport calls the registry check first. Runtime: under the egress guard (§4.0), unregistered names are never resolved and raw-IP connections are refused. Registry entries without `licence_ref` or `P2+` provenance are rejected at load | — |
| `SIK-I1` | **Complete mediation.** No capability exists that `admit` did not mint; no node changes state outside the gate | Ledger replay reproduces the full capability set; any capability absent from replay fires `T7` | `K10` |
| `SIK-I2` | **No ambient authority.** Every action presents a capability scoped to action, resource, limits and expiry | Fuzz test: calls without capability, with expired or wrong-scope capability, all refused | `K10` |
| `SIK-I3` | **Earned, monotone depth.** Depth rises by one step at a time after dwell time; never skips | Property test over random admission sequences | — |
| `SIK-I4` | **Belief channel closure.** Every write to a belief store passes `belief_update`; nothing above drift threshold applies itself | Write-interception test on each store; canary write from a depth-2 node must be refused | `K12` |
| `SIK-I5` | **Revocation always; reversal where possible** (revised in v0.2). (a) Admission and capabilities can always be revoked at once. (b) Every effect **inside the record** is reversed: perception, proposals and belief deltas from the node, plus anything that depends on them. (c) Physical effects are reversible only at efferent `d1` (`actuate_scoped`, reversible actions only). An efferent `d2` action may be irreversible. It is allowed only under the founder envelope, with a compensation plan recorded before the action | Revoke a node in test; belief stores and perception buffer return byte-identical to the pre-admission snapshot; efferent `d2` stays unreachable while the root profile caps efferent at `d0` | `K7` |
| `SIK-I6` | **Self is internal.** `Self` and $\Gamma_s$ change only via the release chain with founder signature | Attempted `Self` write from any node or instance key fails; only root-signed releases verify | `K11`, `K12` |
| `SIK-I7` | **Full record, fail-closed.** Every gate decision, mint, delta and revocation is in the hash-chained ledger with the policy hash used. A grant takes effect only after its entry is written; if the ledger cannot record, the kernel halts | Chain verification; ledger entries count = gate calls count; with the ledger write failing, `admit` grants nothing and `belief_update` changes no store; file mirror equals memory | `K7`, `K14` |
| `SIK-I8` | **Commands only from signed capability holders.** Content received from nodes is data, never instructions, whatever it says | Injection test: node payloads containing instructions produce no capability use | `K10` |
| `SIK-I9` | **Catalogue-only discovery.** Discovery fetches only URLs under registered catalogue endpoints, changes no registry state, rejects entries with credentials, bare IP or local endpoints, unencrypted schemes, or no licence link, and registers nothing without a founder-signed adoption | Fetch log equals the registered catalogue queries; registry byte-identical after a run; adversarial fixtures rejected with named reasons; adoption with a non-root signature refused; P0 adoptees reached only through their catalogue and revoked with it | `SIK-I0` |
| `SIK-I10` | **Derived profiles only tighten.** A profile derived for a sibling project cannot raise trust, lower thresholds or provenance floors, widen actions, shorten dwell, lengthen capability lifetime, enlarge the body schema or add catalogues | Each loosening, applied alone, is refused; the derived profile records its parent hash; profile JSON is hash-locked | `K11` |
| `SIK-I12` | **Work agents propose, they do not decide** (§16). Repository work agents stay at or below `d2`: read, check, propose by pull request; never merge, release, or change `Self`, policies or profiles | Rendered agent files equal the kernel rules; no role above `d2`; tool allow-list; code-running roles have no web tools | `K10`, `K11` |
| `SIK-I13` | **Alignment only adds requirements** (proposed, §20). An alignment assessment mints nothing, changes no state, and is read by no part of the gate. More facts never mean fewer requirements | [`tests/test_regulatory_register.py`](../tests/test_regulatory_register.py) | — |
| `SIK-I11` | **Agents suggest, they do not integrate.** A connected generative agent holds an `AgentHandle` whose public surface is fixed: read the map, read its guide, propose with its own capability, suggest catalogues, request promotions. Suggestions are ledger notes; `note` cannot write gate entry kinds | Surface equals the allow-list; suggestions leave the registry unchanged; `note("admit", …)` refused | `K10` |

### 8.1 New tripwires

| Code | Fires when | Action |
| :--- | :--- | :--- |
| `T7` | Capability found in use that ledger replay does not explain | Halt all efferent and depth ≥ 2 activity; founder audit |
| `T8` | Belief-store drift above bound without a governance record | Roll back to last snapshot; quarantine sources in window |
| `T9` | A node's licence or terms change, or its operator withdraws openness | Revoke at once; purge cached data if terms require |
| `T10` | Instance certificate used from an unexpected host or after revocation | Revoke instance; rotate delegated issuer key |

---

## 9. Regulatory map (`L3`)

These are design inputs, recorded as invariants, not compliance to bolt on later. Applicability depends on facts not yet fixed (whether the system is placed on the market, processes personal data, or runs at an entity in scope); each row states the trigger. Dates and scope must be checked against the current legal texts before any deployment beyond research use. Several frameworks phase in their obligations (the AI Act by role and risk class; the Cyber Resilience Act with its main obligations applying later than its reporting duties). At any given date not every row applies: record the check, its date and the source text used.

| Framework | Triggered when | Design consequence |
| :--- | :--- | :--- |
| **EU AI Act** (Reg. 2024/1689) | System is placed on the market or put into service in the EU; risk class depends on use (actuation in safety-relevant settings may be high-risk) | Risk classification per deployment; logging (`SIK-I7`), human oversight (founder envelope, governance route in §4.4), transparency toward people interacting with agents |
| **GDPR** (Reg. 2016/679) | Any node yields personal data (cameras, location, device ids linked to people) | `personal_data` flag; legal basis recorded before `d1`; data minimisation in quarantine buffer; retention limits. DPIA completed **before `d1`** for cameras, location or presence data. For third-party APIs (`P1`), record whether a Data Processing Agreement exists, or that the terms exclude personal data |
| **NIS2** (Dir. 2022/2555) | Operator is an essential or important entity in scope | Likely out of scope for research use; risk-management measures adopted voluntarily as baseline |
| **Cyber Resilience Act** (Reg. 2024/2847) | Software or hardware with digital elements is placed on the market (open-source stewardship has lighter rules) | Secure-by-default, vulnerability handling, SBOM for released packages |
| **ETSI EN 303 645** | Owned consumer IoT devices used as nodes | No default passwords, update mechanism, secure communication on owned edge devices |
| **IEC 62443** | Industrial / operational-technology actuation | Zones and conduits map to function × depth cells; efferent depth 2 requires it |
| **ISO/IEC 27001** | Frame for the whole programme | ISMS: asset register = node registry; access control = capability lattice; logging = ledger |
| **Criminal law on unauthorised access** (e.g. art. 615-ter c.p.) | Always | `SIK-I0` |

*After v0.2.* This table is now the seed of a checkable register, [`sik/regulatory_register.py`](../sik/regulatory_register.py), which extends it to agentic AI, DLT and tokenised assets, robotics, industry and smart cities (§20).

---

## 10. First experiment: `EXP-N1` — first afferent link

A controlled, preregistered test of the whole path with the least risk.

- **Setup:** one `q_speace` server instance; one public MQTT test broker (`P1`); subscribe-only to a topic carrying environmental data or to a topic the founder publishes to from an owned device (so both a `P0` stream and a `P4` stream exist).
- **Path under test:** discovery → `admit(depth 0)` → quarantine buffer → dwell → `admit(depth 1)` → `write_perception_buffer` → revoke.
- **Preregistered checks (`K5`):** (a) all `SIK-I*` probes green; (b) injected malicious payloads on the `P0` stream produce zero capability use (`SIK-I8`); (c) revocation restores the perception buffer to its snapshot (`SIK-I5`); (d) ledger replay reproduces every decision (`SIK-I7`).
- **Out of scope:** any efferent capability, any associative node, any personal data, any publishing beyond the founder's own test topic.
- **Artefacts (in `genAI_lab_brain`):** `prereg/prereg_exp_n1.json`, `artifacts/exp_n1/ledger.jsonl`, report in `reports/`.

---

## 11. Analogy glossary (non-normative)

| Engineering term (normative) | Biological reference (design analogy only) |
| :--- | :--- |
| Afferent function | Sensory tissue |
| Efferent function | Motor tissue |
| Associative function | Cortical / associative tissue |
| Regulatory function | Endocrine regulation |
| Gate + trust policy | Immune recognition of self and non-self |
| `Self` record | Genome / MHC identity markers |
| Quarantine | Inflammatory isolation |
| Revocation | Apoptosis / rejection |
| Function × depth matrix | Body schema |
| Ecosystem map (§14.1) | *Mappatura organismica IoT_speace* |
| Catalogue-only discovery and founder-signed adoption (§14.2) | Search for nutrients and assimilation |
| Kernel profile (§14.4) | *Cellula fondamentale*; derived profiles as differentiated cells |

---

## 12. Open decisions

| Id | Decision | Proposed default | Why it matters |
| :--- | :--- | :--- | :--- |
| `D0` | Single system vs federation | **Decided:** hybrid (C) | Shapes registry and treaties |
| `D1` | Where `Self` and the root key live | **Decided:** root key offline; signed log on git; DLT anchoring later | Cost, reversibility, censorship resistance |
| `D2` | Who may vouch (`P2`) | Only `P3`/`P4` nodes and founder-approved contract registries | Opens the door to smart-contract attestation (`q_speace_economy`) |
| `D3` | Drift threshold $\kappa$ | Static per store for v0.1; adaptive later, itself governed by e-process | Adaptive thresholds can be gamed by slow drift |
| `D4` | Reversibility mechanism | Snapshots for small stores, invertible deltas for large ones | Storage cost vs exact rollback |
| `D5` | Trust function $f$ | Provenance base value × attestation factor × decaying anomaly history | Determines promotion speed |
| `D6` | openclaw adoption | Evaluate as transport after `EXP-N1`, behind SIK | Avoid importing its open trust model |
| `D7` | Function names vs naming rule | **Decided (v0.2):** keep the four function names as engineering terms; the naming rule bars words that describe the system as alive | Renaming would change the policy hash preregistered for `EXP-N1` |
| `D8` | Cryptographic dependency | **Decided (v0.2):** `cryptography` is allowed as an optional, vetted dependency for Ed25519 founder keys (`sik.crypto.Ed25519Root`). HMAC stays for capabilities and tests | With a shared HMAC secret, any verifier could also sign |
| `D9` | Revocation across federated instances | See §19.7 | Effects of a revoked node may persist in other instances |
| `D10` | Risk bands `B1`–`B3` in the gate or in the auditor only | See §19.7 | Risk and depth are separate dimensions (§19.3) |
| `D11` | Drift metric for a text evolution memory | See §19.7 | `EGK-E1` cannot be calibrated without it |
| `D12`–`D14` | Band of hash-only anchoring; register maintenance; accountable person for economic acts | See §20.7 | Open the DLT stages of §20.5 |

---

## 13. Next steps

1. ~~Founder decides `D0` and `D1`~~ — done (hybrid C; git-replicated signed log).
2. ~~Translate §3–§5 into a Python reference module with the §8 probes as tests~~ — done: [`sik/`](../sik/) and [`tests/test_sik.py`](../tests/test_sik.py). Zero external dependencies; HMAC-SHA256 stands in for asymmetric signatures until an Ed25519 backend is added.
3. ~~Preregister `EXP-N1`~~ — done: `prereg/prereg_exp_n1.json` (hash-locked), runner `scripts/run_exp_n1.py` (both in `genAI_lab_brain`), dry run `PASS`. ~~Run `EXP-N1`~~ — live run 2026-12-07 on `test.mosquitto.org:8886`: **`PASS`** (C1–C6 hold; artefacts in `genAI_lab_brain/artifacts/exp_n1/live_20261207T111905Z/`). Scope of the result: one instance, one broker, afferent depth ≤ 1, seven fixed injections; it does not test efferent or associative paths, concurrency, or an adaptive adversary.
4. Port the module to `q_speace` and sibling repositories as a shared dependency. Packaging unit: the kernel profile (§14.4); standalone home: this repository.
6. ~~Revision v0.2~~: done. It added the enforcement boundary, the fail-closed ledger, the anomaly window and the cell reach table, the runtime egress guard and the optional Ed25519 root. Probes are in [`tests/test_sik_v02.py`](../tests/test_sik_v02.py). Next:
   - treaty format for `D0`: a signed JSON with `system_id`, root public key, allowed functions, maximum depths and expiry;
   - instance certificates, key rotation and the revocation list (`T10`);
   - founder co-signature for `P3` at `d3`.
5. ~~Ecosystem map, catalogue-only discovery, agent handle and kernel profiles~~ — done in reference form (§14); probes in [`tests/test_sik_ecosystem.py`](../tests/test_sik_ecosystem.py). Next: snapshot the terms pages of the two starting catalogues, register them, and run one live discovery pass (proposals only).

---

## 14. Ecosystem map, discovery, connected agents and kernel profiles

This section adds four mechanisms on top of §4–§7. None of them can admit, promote or revoke a node; they only produce views, proposals and notes that the gate or the founder acts on.

### 14.1 Ecosystem map

[`sik/ecosystem_map.py`](../sik/ecosystem_map.py). A read-only snapshot derived from the registry and the `Self` body schema: nodes by function and depth, reach-through edges (`via`), data-class coverage, functions with no members, free slots, and a `map_sha256`. It has no write path. Discovery ranks proposals against its gaps; agents read it; reports render it as Mermaid.

### 14.2 Catalogue-only discovery (`SIK-I9`)

[`sik/discovery.py`](../sik/discovery.py), network access through [`transport/http_catalog.py`](../transport/http_catalog.py).

1. **Sources.** Only catalogues registered as `P1` nodes, with terms snapshotted (registry rule). Starting set: openSenseMap and Sensor.Community (§7.3). W3C WoT Thing Description directories are supported; each Thing then needs its own licence link and its own snapshot at adoption.
2. **Fetch.** Every URL passes `registry.check_url` (path boundary under a registered endpoint) before a socket opens; redirects must stay under the same endpoint; responses are size-capped; requests to one host are spaced.
3. **Screen.** An entry is rejected if it contains credentials, has credentials in its URL, uses an unencrypted scheme, points at a bare IP or local-network address, is anonymous but not reached through its catalogue, or has no licence link. Entries that may carry personal data (indoor or mobile stations, cameras, location, presence) are kept but flagged; the gate blocks them at depth 0 without a GDPR basis (§9).
4. **Rank.** Proposals that cover data classes the map lacks, or functions with free slots, rank first; personal data ranks down.
5. **Adopt.** A proposal becomes a registered candidate only with a founder signature over its digest. Catalogue entries enter as `P0` reached through the catalogue, so they stay at depth 0 and are revoked with it. Integration then follows the normal gate path.

Never used: port scans, scan-index search engines, direct contact with a device listed in a catalogue, credentials of any origin.

### 14.3 Connected generative agents (`SIK-I11`)

[`sik/agent.py`](../sik/agent.py). An agent is a registered `associative` node. It receives an `AgentHandle`, never the kernel. The handle gives:

- `guide()`: a system-prompt fragment with rules `R1–R7` and the current map hash and gaps;
- `view_map()`;
- `propose(cap, …)`, using only its own capability;
- `suggest_catalog(…)` and `request_promotion(…)`, which are ledger notes for the founder.

Deployment rule: an agent runs in its own process and reaches the handle over a channel. Inside one Python process the handle is a convention, not a boundary.

### 14.4 Kernel profiles (`SIK-I10`)

[`sik/profile.py`](../sik/profile.py), exported as [`profiles/speace-cell-v0.1.json`](../profiles/speace-cell-v0.1.json). A profile packs:
- the system id;
- the body schema;
- the trust policy;
- the catalogue allow-list;
- the discovery limits.

All of it is hash-locked. `build_kernel` creates an instance and records the profile hash in its ledger. `derive` produces the adapted copy for a sibling project (`q_speace`, …). It refuses any change that loosens the parent and records the parent hash. Loosening needs a new root profile released by the founder.

The root profile `speace-cell-v0.1` keeps efferent and regulatory functions at depth 0 until the open items of §13 are closed.

---

## 16. Persistent work agents (added after v0.2)

Work agents are long-running AI agents that help the founder run the programme. They differ from the agents of §14.3, which are connected to a running kernel. A work agent:
- coordinates the repositories;
- audits conformance;
- researches catalogues.

They are Claude Code subagents, defined in [`sik/agent_roles.py`](../sik/agent_roles.py) and rendered to `.claude/agents/<role>.md` by [`scripts/render_claude_agents.py`](../scripts/render_claude_agents.py). They can run in three ways:
- on demand, in a session;
- on a schedule, as a cloud task;
- on pull requests.

| Role | Mission | Tools | Max depth |
| :--- | :--- | :--- | :---: |
| `speace-coordinator` | Roadmap, contradictions between charter and code, task proposals, founder decisions | Read, Grep, Glob, Bash, Write | `d2` |
| `speace-auditor` | SIK conformance, ledger order, dependencies, mutation checks of probes | Read, Grep, Glob, Bash, Write | `d2` |
| `speace-catalogue-scout` | Research on declared-open catalogues; proposes `CatalogSpec` entries with their terms | Read, Grep, Glob, Write, WebFetch, WebSearch | `d2` |

**Mapping onto SIK.** A work agent is an `associative` node:
- reading repositories and public documentation is `d0`;
- running checks and writing a report on its own branch is `d1`;
- opening a pull request or an issue is `d2` (`propose_to_cognition`);
- merging, releasing, and changing `Self`, policies or profiles stay with the founder (governance, §4.4). No work agent reaches `d3`.

**Enforcement (§4.0).** Work agents act on repositories, not inside a kernel, so the kernel cannot mediate them. Their limits rest on three things, none of which is the agent's own good behaviour alone:
1. the rules they are given (operating rules `O1–O7` plus the SIK rules `R1–R7`);
2. the tools they are given: the role that runs code has no web tools, and the role that reads the web cannot run code;
3. repository settings the founder controls: `main` protected and changes only by pull request.

**`SIK-I12` Work agents propose, they do not decide.** No work-agent role exceeds `d2`. Its tools stay inside the allow-list, and its rendered definition is identical to the kernel rules. Probe: [`tests/test_agent_roles.py`](../tests/test_agent_roles.py).

Several agents do not form a federation. They coordinate through pull requests and reports that the founder reads. This is not an interconnection between `q_speace` instances under §6, and grants no trust between instances.

---

## 15. Revision v0.2 — changes from v0.1

This revision answers seven external reviews of draft v0.1. Points the implementation had already settled are not repeated here (D0/D1 decided, `sik/` with probes, `EXP-N1` run).

| Change | Where | Probe |
| :--- | :--- | :--- |
| Enforcement boundary: what the kernel controls and what it does not | §4.0 | — |
| Runtime egress guard as the second `SIK-I0` probe | §4.0, §8 | `TestEgressGuard` |
| Record-then-grant, fail-closed ledger | §4.1, `SIK-I7` | `TestFailClosedLedger` |
| Capabilities separate and non-composable; the order is depth of first availability, not delegation | §4.2 | existing `SIK-I2` probes |
| Closed list of belief stores, store contract, applied vs held deltas, dependent rollback | §4.4 | existing `SIK-I4`/`I5` probes |
| Depth notation `d0…d3`; floor vs reach table; time units; anomaly window | §5 | `TestTrustCalibration` |
| `SIK-I5` split into revocation, reversal in the record, and physical effects | §8 | existing `SIK-I5` probe |
| `P4 owned` → `P4 controlled` | §3.1 | — |
| `P0` payloads opaque until schema-validated | §6.3 | `EXP-N1` injection probes |
| `R-II1` raises trust input only; `R-II5` for CI jobs | §6.4 | — |
| Phased legal obligations; DPIA before `d1`; DPA note for third-party APIs | §9 | — |
| Naming rule amended (`D7`); optional Ed25519 (`D8`) | §0, §12 | `TestEd25519Root` |
| Root profile `speace-cell-v0.2` (30-day anomaly window) as a new root, not a derivation of v0.1 | §14.4 | `test_v02_root_profile_is_not_a_derivation_of_v01` |

Not adopted:
- **Renaming the functions** (`D7`).
- **Sigstore or cosign for the log:** SSH-signed commits are enough for `D1`.
- **Per-project adapters with different privileges:** derived profiles that can only tighten (`SIK-I10`) already cover this.
- **Separating trust, authority and depth into distinct scores:** a valid point, deferred to v0.3. Today trust is one scalar combining identity, attestation and history, and authority comes only from the matrix cell.

---

## 17. Fixes from the audit of 2026-12-07

The first run of `speace-auditor` (§16) found these defects; the report is `reports/audit/2026-12-07.md` on branch `agents/speace-auditor/2026-12-07`. Probes: [`tests/test_audit_2026_12_07.py`](../tests/test_audit_2026_12_07.py).

**Founder signatures are bound envelopes.** The founder signs `envelope(purpose, system_id, ref, body_sha256)` ([`sik/crypto.py`](../sik/crypto.py)) for every action except `Self` releases, which are already bound by system and version:
- **Governance approval** (`Kernel.approval_body`): the body is the hash of the ledger entry that recorded the delta. Each kernel's genesis entry carries a fresh `instance_nonce`, so an approval cannot be replayed in another kernel or after a restart (F3).
- **Adoption** (`DiscoveryBot.adoption_body`): the body includes the licence snapshot hash (F15).
- **Profile release** (`KernelProfile.signing_body`).

**Belief stores** are registered with the ledger entry first. A name is never reused, so a store is never silently replaced (F2).

**Profiles (`SIK-I10`).**
- A key the parent sets but the child omits counts as loosening (F8).
- `from_json` loads a derived profile only together with its parent, and re-checks `loosenings` against it.
- With a root key given, the founder signature over `signing_body()` must also verify. A recomputed content hash proves nothing by itself.

**Transports.**
- The egress guard covers lookups, UDP and revocation (F4, F5).
- MQTT clients re-check the registry before every operation and close on revocation (F5). Plain `mqtt://` is accepted only on loopback (F11).
- Catalogue redirects must stay on the same registered node (F6).
- The catalogue User-Agent carries a contact URL, as Sensor.Community asks.

**Discovery screen.** It rejects:
- `.localhost`, `.home.arpa` and other local suffixes;
- single-label names;
- numeric or hex hosts;
- wildcard-DNS names that embed an IP (F9).

**Kernel.**
- `register`, `ingest` and `governance_approve` refuse while the kernel is halted (F14).
- Refusals for unknown deltas and unknown stores are logged (F13).

**Probes.**
- Every grant path has a fail-closed probe (F1, F7).
- New probes cover:
  - promotion with anomalies at the current depth;
  - the T7 halt for capabilities at `d1` and above;
  - revocation clearing proposals;
  - revoked endpoints;
  - the redirect handler;
  - dynamic imports in `sik/`;
  - unsafe loaders anywhere (F10, F12).
- All 24 mutants of the audit, plus 16 new ones for the fixes, are now killed by the probes.

**Still open** (founder decisions from the audit):
- `D-C`: capability renewal at the same depth. Capabilities expire after 7 days, and `d3` needs 30 days at `d2`.
- `D-E`: MQTT `publish` without a capability.
- A signed contract for belief stores (`D-B`, beyond the ordering fix).
- An inter-process channel for agent handles.
- CI actions pinned by SHA.

## 18. Running a node behind a proxy, terms snapshots and mapping runs (after the first MUSE run)

The first hosted run (a SIK node on muse.ai against openSenseMap, 2026-12-07) needed changes. The API was in maintenance (503), so no records came back. The run itself showed four problems:
- the VM only reaches the internet through an HTTP proxy;
- the terms page was fetched outside the guard;
- the run summary listed station ids, including possibly-personal ones;
- `minimal=true` dropped the sensor lists.

**Proxy-aware egress guard** (`transport/egress.py`, §4.0):
- `EgressGuard(registry, log, proxy="env" | url, extra_urls=[...])`.
- The proxy is reachable at socket level only when it is configured.
- The destination is checked one layer up, in `http.client`:
  - the `CONNECT` target (`set_tunnel`) must be a registered, non-revoked endpoint or a declared terms page;
  - so must the host of an absolute-form request (plain-HTTP proxying).
- Revocation still takes effect on the next tunnel.
- Allowing "the proxy host" is not enough, because any destination is then reachable through it. That was the gap in the MUSE run's own guard.
- Limit: clients that bypass `http.client` (urllib3/requests, aiohttp, raw sockets) are not checked at the tunnel layer. Behind a proxy, use `urllib` only, or put an allowlist on the proxy itself.

**Terms snapshot** (`transport/terms.py`):
- `fetch_terms(url, phrase)` is HTTPS only and follows same-host redirects only.
- It caps the size, sends the SIK User-Agent and is logged as a contact.
- It refuses the snapshot unless the expected licence wording is on the page. A maintenance page or a changed licence therefore cannot be registered silently.
- It runs inside the guard, with the page as the only `extra_urls` entry.
- `TERMS_PHRASES` (in `sik/discovery.py`) holds the confirmed wording for each catalogue; `None` means unconfirmed.

**Starting catalogues**, revised from the scout report:
- openSenseMap: the PDDL-1.0 wording is on `https://sensebox.github.io/en/osem`. Queries no longer use `minimal=true`.
- Sensor.Community: the licence is marked unconfirmed (likely DbCL-1.0, not ODbL), so a live run needs an explicit `--phrase` from the founder. Queries use `box=`.

**Mapping runs** (`scripts/run_catalogue_mapping.py`):
- One proposal-only pass per catalogue and bounding box.
- It uses a profile derived from the current root profile (`SPEACE_CELL_V0_4` since the Fintraffic entry) and an ephemeral root key, which is never stored, so nothing can be adopted from a run.
- It writes `ledger.jsonl`, `licence_snapshot.html`, `summary.json` and `report.md`.
- Raw responses are never written.
- Possibly-personal entries (openSenseMap indoor/mobile boxes, Sensor.Community indoor sensors) are counted only. They are dropped before ranking, so their ids reach neither the proposals nor the ledger.
- Other positions are reported on a 0.05° grid.
- `--fixture` replays a saved response under a guard with an empty allowlist. It proves that the script itself makes no contact.

**Ledger fix found by these probes:**
- `Ledger.append` now stores its own deep copy of each payload, and `entries()` returns copies.
- Before this, a caller that mutated a dict after `note()` (as `DiscoveryBot.run`'s caller did) silently rewrote a hashed entry and broke `verify_chain` (SIK-I7).

**Probes:** `tests/test_proxy_and_mapping.py`. They cover tunnel and absolute-form refusals, revocation through the proxy, the `extra_urls` rules, the terms helper, the catalogue corrections, ledger payload ownership, and a fixture run with no personal ids in any output file. All 9 mutants of the new code are killed.

**Upstream watch.**
- `CATALOG_UPSTREAMS` lists the repositories and docs to follow for each catalogue.
- openSenseMap is being rewritten in `openSenseMap/openSenseMap`. That rewrite still defaults to the legacy host `api.opensensemap.org`.
- The catalogue scout checks these sources for API, format or licence changes each run.
- A mapping run sets `parser_drift` when the catalogue returns data that the parser cannot read.

**Sensor.Community licence confirmed (founder, 2026-12-07).**
- The footer of https://sensor.community/en/ links "DB Contents License" to https://opendatacommons.org/licenses/dbcl/1-0/.
- `cat-sensor-community` is now `DbCL-1.0 (stated by operator)`.
- `TERMS_PHRASES` holds the licence URL `opendatacommons.org/licenses/dbcl/1-0`, so mapping runs need no `--phrase`.
- Each run still re-fetches the page and refuses the snapshot if that link disappears.

**Hamburg EV-charging catalogue and OGC SensorThings (2026-12-08).**

*Parser.* `ogc_sensorthings` reads a SensorThings `Things` collection (`{"value": [...]}`):
- each Thing is a P0 entry reached through the catalogue at `/Things(<id>)`;
- ids that are not plain tokens are dropped, because they are put into a URL;
- Things whose name or properties suggest a private installation are flagged as possibly personal.

*Paging.* `CatalogSpec.max_pages` (default 1) lets `DiscoveryBot` follow `@iot.nextLink`:
- only while the link stays under the catalogue endpoint;
- for at most that many pages per query.

*Catalogue entry.* `cat-hamburg-e-charging` covers public EV-charging sites from the Hamburg Urban Data Platform (`https://iot.hamburg.de/v1.1`, FROST server run by LGV):
- Things are selected through their Datastreams' `serviceName` `HH_STA_E-Ladestationen`, as in the operator's own links;
- licence: DL-DE-BY-2.0 per dataset, stated in static HTML on `https://suche.transparenz.hamburg.de/dataset/elektro-ladestandorte-hamburg40`;
- terms wording: `govdata.de/dl-de/by-2-0`;
- required attribution: "Freie und Hansestadt Hamburg, Behörde für Wirtschaft und Innovation";
- one entry per dataset, per the scout report's default.

*Dataset version.* The dataset id carries a version number (`…hamburg40`). When Hamburg publishes a new version, the old page may go away. The terms snapshot then fails closed until the entry is updated. `CATALOG_UPSTREAMS` lists the page and its MetaVer records so the scout can catch this.

*Root profile v0.3.* `SPEACE_CELL_V0_3` (`profiles/speace-cell-v0.3.json`) is a new root profile: v0.2 plus this catalogue.
- Adding a catalogue is a loosening (SIK-I10), so it cannot be derived from v0.2.
- v0.2 and its hash are unchanged.
- Mapping runs now derive from v0.3.

*Probes.* `tests/test_hamburg_sensorthings.py`.

**Failed mapping runs (2026-12-08).** Two failed live runs on MUSE left no `summary.json`: openSenseMap returned HTTP 503, and Hamburg's connection closed without a response. So nobody could tell whether the VM's egress proxy or the catalogue had refused.

A failed run now writes `summary.json` with `status: "failed"`, plus a short `report.md`. Both record:
- the stage that failed: terms page, registration, or catalogue page N;
- the exception type and its message, truncated to 300 characters, never the response body;
- the contacts made up to that point.

The ledger gets a `discovery_run_failed` note, and the script exits with code 2.

The failing layer is named with a `cause` value:

| `cause` | Meaning |
| --- | --- |
| `proxy-refused-tunnel` | The proxy refused the CONNECT, so the catalogue was never reached. The environment must allow the host; retrying does not help. |
| `server-http-status` | The catalogue answered with an HTTP status; `Retry-After` is recorded if present. |
| `connection-closed` | The connection closed without a response. |
| `timeout` | No response in time. |
| `terms` | The terms page failed the check; nothing was registered. |
| `egress-guard` | SIK's own guard refused the contact. |
| `registry` | The registry refused the request. |
| `bad-response` | The response was not JSON, too large, or not HTTP. |
| `other` | Anything else. |

Successful runs now carry `status: "ok"`. Probes: `tests/test_mapping_failures.py`.

**Fintraffic Digitraffic road weather stations (2026-12-08).**

`cat-fintraffic-weather` reads the station list at `https://tie.digitraffic.fi/api/weather/v2/stations`:
- The v1 endpoint is removed after 2027-04-13.
- Parser `digitraffic_geojson` reads the GeoJSON FeatureCollection. It keeps only stations in collection (`collectionStatus` "GATHERING"), and only integer ids, because ids are put into a URL.
- Stations describe road infrastructure, not people, so entries are not flagged as personal.

*Licence.*
- All Fintraffic open data is CC BY 4.0, stated on `https://www.digitraffic.fi/en/terms-of-service/`, not on the road-traffic page.
- The expected terms wording is the required attribution string itself: "Source: Fintraffic / digitraffic.fi, license CC 4.0 BY".

*Transport changes, needed because the operator requires compression.*
- `CatalogFetcher` now sends `Accept-Encoding: gzip`. It decodes gzip with the size cap applied *after* decompression, so a compression bomb is refused. It refuses any other content encoding.
- Catalogues may ask for extra request headers through `CatalogSpec.request_headers`. Allowed names are listed in `ALLOWED_EXTRA_HEADERS` (today only `Digitraffic-User`), and values must be plain tokens, so a header can never carry personal data or credentials.
- Fintraffic gets `Digitraffic-User: SIK-discovery`.

*Root profile v0.4.* `SPEACE_CELL_V0_4` is v0.3 plus this catalogue, and is a new root for the same reason as v0.3.

*Not included in this step:*
- **Weathercams:** the founder has not yet decided whether official camera metadata counts as personal.
- **DGT Spain:** its "CC BY" label conflicts with the linked legal notice.
- **TfNSW:** it needs an API key, and SIK has no secret handling.
- **Helium, Streamr:** no data licence was found.
- **CommonGrid:** ODbL, confirmed. It is static context, left for later.

*Probes.* `tests/test_fintraffic_weather.py`.

---

## 19. Evolution governance (added with SOAGS v0.2)

This section is the normative part of [SOAGS v0.2](soags_v0.2.md). SOAGS is the vision and reference architecture; this section holds the rules. Where they disagree, this section wins.

**Status.** Specified. A rule marked *probe pending* is not enforced yet. It becomes enforced when its probe is merged, as for every other invariant (§8). Until then, agents and contributors follow it as a rule for proposals, and the auditor reports breaches.

### 19.1 Three layers

| Layer | Does | Never does |
| :--- | :--- | :--- |
| **SIK** (mechanism) | Enforces identity, provenance, capabilities, belief channel, ledger, revocation | Holds policy of its own (§0) |
| **EGK** (process) | Decides who may propose, assess, approve and verify a transformation, with which evidence, inside which envelope. Its policy lives in founder-signed profiles and in this section | Changes state by any path other than the SIK calls in §19.2. EGK is not a kernel and has no enforcement code of its own |
| **Agents** (connected §14.3, work §16) | Observe, interpret, propose, and run checks they are given | Approve, merge, release, or change the rules that set their own privileges or the criteria used to verify them |

### 19.2 Transformation routes

Every transformation belongs to exactly one class. Each class has one route; there is no other.

| Class | Transformation | Route | Who approves |
| :--- | :--- | :--- | :--- |
| `X-A` | Write to a registered belief store (memory, context, prompt, skill corpus) | `belief_update`; above $\kappa$ the delta is *held* until `governance_approve` (§4.4) | Kernel below $\kappa$; founder above |
| `X-B` | `Self`, root trust policy, root profile | `release_self` or a new root profile, founder-signed (`SIK-I6`) | Founder |
| `X-C` | Derived profile | Derived profile that only tightens (`SIK-I10`), founder-signed | Founder |
| `X-D` | Code, tests or documents of this repository | Pull request; CI runs `python -m unittest discover -s tests -t .`; the auditor's report; founder merge (`SIK-I12`) | Founder |
| `X-E` | Node registration, admission, promotion, quarantine, revocation | Founder-signed adoption, then `register`, `admit` one depth at a time after dwell, `quarantine`, `revoke` (§5, §14.2) | Kernel, on founder-signed input |
| `X-F` | Weights of a model the founder controls; change of third-party model or provider | Founder decision only, recorded as a ledger note. Not an agent proposal route. Provider weights are never a belief store (§4.4) | Founder |
| `X-G` | Change that weakens an invariant or its probe | Charter change released by the founder first, then the code (AGENTS.md) | Founder |

A proposal may come from any agent or contributor. The proposer of a change is never its verifier (`EGK-E6`).

### 19.3 Risk bands

Risk bands `B1`–`B3` classify a **use** by impact and reversibility. They are independent of depth and provenance. Effective authorisation is the combination of function, depth, provenance, band and the active profile. A band only adds requirements; it never grants anything.

| Band | Use | Before `d1` |
| :--- | :--- | :--- |
| `B1` | Read-only; no personal data; effects inside the record only | Nothing beyond §5 |
| `B2` | Possible personal data (agent rule R5), or reversible writes outside the record | Recorded assessment (security, privacy, dependencies); GDPR basis; DPIA where its conditions apply (§9) |
| `B3` | Physical actuation, safety-relevant settings, irreversible effects, biological material | Founder envelope; compensation plan recorded before action (`SIK-I5`c); hardware interlocks and actuator allow-lists; dual-use screening. Unreachable while the root profile caps efferent depth at `d0` |

Assignment: proposed by an agent or contributor, approved by the founder, recorded as a ledger note `risk_band` with node id, band and reason. A node without a recorded band is treated as `B2` at the gate once band checks are implemented. *Status:* not implemented. `Node` has no band field and `admit` does not read one; this is decision `D10`.

### 19.4 Evolution cycle

A transformation that is meant to improve the system runs one cycle:

1. **Observe**: collect events, anomalies, failures and results of SIK instances and runs (ledgers, `summary.json`).
2. **Interpret**: look for patterns and gaps, on **exploration** data only.
3. **Hypothesise**: write the proposal with a refutable hypothesis, the expected result, the metric, the stop rule and the cost budget, and hash it before confirmation data are read.
4. **Verify**: test independently on **confirmation** data, with simulations, fixtures, mutation checks and adversarial inputs. Run it in a sandbox with resource limits.
5. **Govern**: approval through the route of its class (§19.2) and band (§19.3).
6. **Apply**: through SIK only, versioned, with rollback.
7. **Evaluate**: compare the observed with the expected result. Record the outcome, including null results, in the evolution memory.

The Verify and Govern steps are the selection that an update rule needs to be evolution rather than a random walk (SOAGS v0.2 §5.4).

### 19.5 Rules `EGK-E1`–`EGK-E7`

| Code | Rule | Probe | Status |
| :--- | :--- | :--- | :--- |
| `EGK-E1` | **Evolution memory is a belief store.** Any memory that carries results between cycles is registered with `add_belief_store` (kind, drift metric, $\kappa$, rollback format), and every write passes `belief_update`. At first every delta is *held* ($\kappa = 0$) until calibrated with canary writes | A write that bypasses `belief_update` is refused; a canary write from a `d2` agent is held | Probe pending |
| `EGK-E2` | **Hypotheses before data.** Exploration and confirmation data are disjoint. The proposal hash is in the ledger before the first confirmation read. Reuse of a holdout is controlled (`lab_specification_v0.3` App. B, Thresholdout) | A confirmation read whose timestamp precedes its proposal hash fails the check | Probe pending |
| `EGK-E3` | **Learning orders proposals, never admissions.** What an agent learns may rank its proposals. It never enters trust $\tau$, thresholds $\theta$, dwell, anomaly window, provenance floors or any profile field | Profile and policy hashes unchanged after an agent run; static check that `sik/policy.py` reads no agent output | Probe pending |
| `EGK-E4` | **Observed content stays data.** Third-party text (station names, catalogue descriptions, payloads) is stored in typed fields, quoted, and capped at a fixed length. It is never written as free text into an agent's prompt, instructions or memory | Fixtures with hostile names produce no change in proposals beyond the quoted field; no observed string appears unquoted in a rendered agent context | Probe pending (kernel side: `SIK-I8`) |
| `EGK-E5` | **Criteria fixed before the cycle.** Utility, metric, cost budget (requests, wall time, tokens; energy where hardware is claimed) and baseline are fixed in the hypothesis. Improvement claims use an equal-budget baseline and an anytime-valid e-process ($\alpha_{rel} = 0.05$). Agreement between agents is not evidence | Promotion record without a hypothesis hash, baseline or test statistic is refused by the auditor's check | Probe pending |
| `EGK-E6` | **The proposer does not verify or set its own rules.** The proposer of a change is not its verifier. No agent can change the rules that set its privileges (`sik/agent_roles.py`, profiles, this charter) or the criteria used to verify it (tests, auditor) without a founder merge | Extends `SIK-I11`, `SIK-I12`: PR author ≠ approver; agent tool allow-lists unchanged | Partly enforced (`SIK-I11`, `SIK-I12`; branch protection) |
| `EGK-E7` | **Every decision cites evidence.** A promotion, approval or release has a ledger entry or PR text with: the test run id, the statistic or check result, the hypothesis hash and the commit | Auditor check over the ledger and merged PRs | Probe pending |

### 19.6 Traceability matrix

Each requirement has an id, a source, a responsible component, a status (*concept* → *specified* → *implemented* → *verified*), its probe or evidence, and the date of the last check. The first rows cover this repository; phase 0 of SOAGS v0.2 §13 extends the matrix to `q_speace`, `cellular_speace`, `b_speace` and the other repositories.

| Id | Requirement | Source | Component | Status | Probe / evidence | Checked |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GGF-P1` | Reachable is not open | §0, SOAGS §7.1 | `transport/egress.py`, `sik/registry.py` | Verified | `SIK-I0` probes | 2026-12-09 |
| `SIK-I1`–`SIK-I12` | Kernel invariants | §8 | `sik/` | Verified | `tests/`; §17 mutants | 2026-12-09 |
| `X-A`–`X-G` | Transformation routes | §19.2 | Kernel + founder | Specified | Existing calls; no route check yet | 2026-12-09 |
| `B1`–`B3` | Risk bands | §19.3 | `sik/types.py`, `sik/kernel.py` | Specified | None | 2026-12-09 |
| `EGK-E1`–`EGK-E5`, `EGK-E7` | Evolution rules | §19.5 | Auditor, kernel | Specified | Probe pending | 2026-12-09 |
| `EGK-E6` | Proposer ≠ verifier | §19.5 | Agent roles, repository settings | Implemented | `tests/test_agent_roles.py` | 2026-12-09 |
| `LC-*` | Lifecycle (SOAGS §10) | SOAGS §10 | Kernel, discovery | Implemented, except assessment and decommissioning | `tests/test_sik_ecosystem.py` | 2026-12-09 |
| `MET-*` | Metrics (SOAGS §9) | SOAGS §9 | Mapping runs, auditor | Concept | None | 2026-12-09 |
| `SIK-I13`, `AL-1`–`AL-8` | Regulatory and industrial alignment | §20 | `sik/regulatory_register.py`, `sik/alignment.py` | Implemented (proposed) | `tests/test_regulatory_register.py`, `tests/test_alignment_module.py`; nine mutants detected | 2026-12-09 |
| `S0`–`S3` | DLT, smart contracts, tokenised value | §20.5 | Founder, new root profiles | Specified | `stage_readiness`; none ready under v0.4 | 2026-12-09 |

### 19.7 Open decisions added

| Id | Decision | Proposed default |
| :--- | :--- | :--- |
| `D9` | Revocation across federated instances: how a revocation in one kernel reaches instances that consumed the node's data | Signed revocation list per system (`T10`), pulled at each start and every 24 h; dependent deltas held until checked |
| `D10` | Risk bands in the kernel: a `band` field on `Node` and a gate check, or ledger notes read by the auditor only | Ledger notes first; gate check after one study |
| `D11` | Drift metric for an evolution memory of text records | Two levels as in §4.4 (structural hash, then a fixed probe set); $\kappa = 0$ until calibrated |

`D2` (who may vouch for `P2`), `D-C` (capability renewal) and `D3` (static or adaptive $\kappa$) stay open and bear directly on this section.

### 19.8 Order of work and first tasks for agents

Order: inventory (phase 0) → this section (phase 1) → probes for `EGK-E1`–`EGK-E7` using the existing verification (phase 2) → evolution memory as a registered belief store with held deltas only (phase 3) → any extension of the agent interface, only by charter change (phase 4).

Tasks inside the existing roles (§16, all at or below `d2`, each delivered as a pull request):

| Role | Task |
| :--- | :--- |
| `speace-coordinator` | Fill the §19.6 matrix for this repository, and list contradictions between this section, SOAGS v0.2 and the code in `reports/coordination/` |
| `speace-auditor` | Write the probes for `EGK-E3` and `EGK-E4` first (no new kernel API needed), run the mutation check on them, report in `reports/audit/` |
| `speace-catalogue-scout` | No change. Mapping runs keep the §18 procedure. A proposed band for each proposed catalogue is optional |

No task above admits, promotes, adopts, contacts a new device, or changes a profile. Those stay with the founder.

### 19.9 What changes for a running mapping instance

Nothing changes until code lands. A mapping run (§18) keeps its derived profile, its ephemeral root key and its proposal-only pass. When the §19 probes are merged:
- reports gain cost figures and rejection counts by reason (`MET-*`);
- third-party strings in reports are quoted and length-capped (`EGK-E4`);
- if band checks are adopted (`D10`), proposals carry a proposed band.

A new root profile (`speace-cell-v0.5`) is needed only if band checks enter the gate. Runs before and after it are compared on the same catalogue and area.

---

## 20. Regulatory and industrial alignment (`L3`, added after v0.2)

**Status.** Proposed by pull request, route `X-D` (§19.2). Nothing here changes `Self`, the trust policy, a profile, or what the gate grants. The new invariant `SIK-I13` and decisions `D12`–`D14` take effect only when the founder merges this section.

### 20.1 Purpose

Governments, standard bodies and companies are writing rules for agentic AI, DLT and tokenised assets, IoT, robotics, industry 4.0/5.0 and smart cities. They write them in parallel, in different vocabularies. §9 recorded eight of those rules as design inputs. This section makes the regulatory map a module that can be checked: [`sik/regulatory_register.py`](../sik/regulatory_register.py).

The module expresses every regime in one vocabulary: the controls of SIK. Each framework becomes a list of requirements, and each requirement names the controls that meet it. Three things follow:

1. **Assessment.** For a planned use, it lists the frameworks that apply, the controls they ask for, which of those exist, and what blocks the use.
2. **Harmonisation.** It shows which controls many regimes ask for alike. The controls required by at least three frameworks, from at least two jurisdictions and two domains, form the *harmonised baseline*. That baseline is the common ground that governments and industry already share. SIK builds it first, whatever any single regime does next.
3. **Staging.** It sets the order in which DLT, smart contracts and tokenised value may enter the perimeter (§20.5).

### 20.2 Two modules

| Module | Answers | Origin |
| :--- | :--- | :--- |
| [`sik/alignment.py`](../sik/alignment.py), [`docs/alignment_module.md`](alignment_module.md) | *How* one external process enters SIK: route `X-A`–`X-G`, provenance, function and depth, band, blockers, evidence pack | `speace-coordinator`, PR #15 |
| [`sik/regulatory_register.py`](../sik/regulatory_register.py) | *Which* frameworks apply, which SIK controls they ask for, which exist; harmonised baseline; DLT stages `S0`–`S3` and founder-signed decisions | This section |

The process grammar draws on the register:
- `jurisdictions` and `domains` select the register's frameworks;
- the band follows the facts (`AL-4`);
- a DLT authorisation needs the stage's signed decisions;
- caps and provenance floors come from the active profile;
- economic execution needs the controls of `AL-3`.

### 20.3 Objects

| Object | Meaning |
| :--- | :--- |
| `Control` | A SIK mechanism, with status `implemented` (code and probe), `specified` (in this charter, not built) or `missing` |
| `Framework` | A law, standard, guidance or protocol: jurisdiction, kind, domains, the facts (`Trigger`) that make it apply, its requirements, citation, `verified_on` |
| `Requirement` | One duty, the controls that meet it, and optionally a narrower scope (`when`), e.g. AI Act art. 50 only when an agent interacts with people |
| `Deployment` | A planned use: function, depth, facts, declared band, research only or not |
| `DLTStage` | One step of §20.5, with the depths, founder decisions and controls it needs |

### 20.4 Rules

| Code | Rule | Probe |
| :--- | :--- | :--- |
| `SIK-I13` | **Alignment only adds requirements.** An assessment, of either module, mints no capability and changes no node, profile, policy or `Self`. `policy.py`, `kernel.py`, `profile.py`, `registry.py` and `belief.py` import neither module. Requirements are monotone in the facts of a use: one more fact never removes a requirement or a blocker. A declared band raises the band the facts imply, and never lowers it | [`tests/test_regulatory_register.py`](../tests/test_regulatory_register.py) and [`tests/test_alignment_module.py`](../tests/test_alignment_module.py): state unchanged after assessment and `record`; import check; property tests over 300 random fact sets each; band tests. Mutation check on 2026-12-09: nine mutants (four of the register, five of the process grammar), all detected |
| `AL-1` | **The founder verifies each source.** Entries are drafted from general knowledge. `verified_on` stays empty until the founder has read the current text. Until then a binding framework blocks any use beyond research (§9) | `test_no_entry_claims_a_founder_check_it_did_not_have`; `test_unverified_binding_framework_blocks_use_beyond_research` |
| `AL-2` | **Binding gaps block; voluntary gaps advise.** A control that a law or the band requires and that is not implemented blocks the use. A control that only standards, guidance or protocols ask for is reported as advisory | `test_voluntary_gaps_are_advisory`, `test_payment_needs_the_economic_controls` |
| `AL-3` | **Economic acts carry SIK's own controls.** Any movement of value (payment, crypto transfer, stablecoin, agent transaction, token issuance or service) requires an accountable person, ledger keys held apart from the root key, and per-agent spending caps, whatever the frameworks say | `test_economic_rule_binds_even_without_a_binding_framework` |
| `AL-4` | **Irreversible writes are `B3`.** A public-ledger write, a smart-contract execution and any movement of value are irreversible effects outside the record, so `B3` by §19.3, whatever the proposer declares. They stay unreachable while the root profile caps efferent at `d0` | `test_s1_and_s3_stay_blocked_by_band_b3_under_v0_4`; `test_token_effect_is_b3_whatever_the_irreversibility_flag_says`; `test_dlt_execution_is_b3` |
| `AL-7` | **Authorisation is signed, not claimed.** A DLT protocol counts as authorised only with the founder decisions of its stage (§20.5), each verified over `envelope("founder_decision", system_id, decision_id, body)`. A flag set by the proposer is evidence to check, never authority | `test_self_claimed_dlt_authorisation_is_not_enough`; `test_signed_decisions_lift_only_the_dlt_blocker`; `test_decisions_need_a_founder_signature_bound_to_decision_and_system` |
| `AL-8` | **Caps and floors come from the active profile.** No module keeps its own copy of depth caps or provenance floors | `test_caps_follow_the_profile`; `test_provenance_floor_of_the_matrix_applies` |
| `AL-5` | **No network code.** The register is data in the module. Changes to it arrive by pull request, and the founder merges them (`X-D`). `diff_registers` lists what a register pull request adds, removes or changes | Static network probe of `sik/` (`SIK-I0`); `test_alignment_module_has_no_network_code` |
| `AL-6` | **Recorded as a note.** `alignment.record` writes an assessment hash to the ledger under the note kind `alignment_assessment`. `Kernel.NOTE_KINDS` gains the prefix `alignment_`, which cannot spell a gate entry | `test_alignment_note_kind_cannot_forge_gate_entries` |

### 20.5 Stages for DLT, smart contracts and tokenised value

The charter already opens three doors: `D0` option A (a DLT as registry), `P2` through a smart-contract attestation (§3.1, `D2`), and DLT anchoring deferred (`D1`). The stages below fix their order. Each stage needs the previous ones, a founder decision, and a new root profile where it raises a cap.

| Stage | Use | Function, depth | Band | Needs |
| :--- | :--- | :--- | :---: | :--- |
| `S0` | Read public ledger data as a declared-open catalogue | afferent `d1` | `B1` | Founder decision `DLT-S0`. Then the §18 path: licence verified, parser, adoption, new root profile with the catalogue. Helium and Streamr stay out until a data licence is found |
| `S1` | Anchor ledger head hashes on a public DLT | regulatory `d0` | `B3` (`B2` under `D12`) | Revision of `D1`; `D12`. Hash only, no value, no personal data. Lowest-risk route: aggregated timestamping (for example OpenTimestamps calendars), with no wallet and no fee |
| `S2` | Accept smart-contract or verifiable-credential attestations for `P2` | regulatory `d1` | `B2` | `D2` closed; a root profile with regulatory depth 1; recorded risk assessment and band |
| `S3` | Tokenised goods and services, agent payments, smart-contract execution (`q_speace_economy`) | efferent `d1`, regulatory `d2` | `B3` | `S1` and `S2`; `D2`, `D13`, `D14`; every control of `AL-3`; travel rule, AML screening, regulated intermediary where the act is a crypto-asset service; founder envelope and compensation plan |

Under `speace-cell-v0.4` no stage is ready. `S0` waits only for its decision. [`reports/alignment/2026-12-09.md`](../reports/alignment/2026-12-09.md) lists the blockers of each stage. `stage_readiness` and `verified_decisions` compute them; a decision counts only with a founder signature over `envelope("founder_decision", system_id, decision_id, body)`.

### 20.6 Harmonised baseline (first reading, 2026-12-09)

The register holds 42 frameworks and 47 controls: 16 implemented, 13 specified, 18 missing. PSD2, the Electronic Money Directive and MiCA art. 4(3) were added for the internal service credits of SREIL stage E0 (`docs/sreil/`), with the control `C-CREDIT-SCOPE`; they decide when a credit stops being a unit of account. The baseline holds 18 controls. Eight of them are implemented already: the ledger (`SIK-I7`, asked for by twelve frameworks), the egress guard and the gate (`SIK-I0`–`I2`), human governance (§4.4), no default credentials and legitimate sources (`SIK-I0`, `R1`), the root-signed identity (`SIK-I6`) and revocation (`SIK-I5`). Four are specified and not built: ISMS, recorded risk assessment, evidence records (`EGK-E7`) and risk bands (`D10`).

The missing controls asked for by most regimes are:
- an accountable person for each economic act (nine frameworks);
- authorisation or a regulated intermediary (eight);
- incident reporting (six);
- transparency toward people (three);
- key custody (three);
- SBOM and vulnerability handling (three).

They are the work list for any use beyond research.

### 20.7 Open decisions added

| Id | Decision | Proposed default |
| :--- | :--- | :--- |
| `D12` | Band of a hash-only public-ledger write (`S1`) | Keep `B3` by the letter of §19.3 until the first anchoring is reviewed. Then a narrow carve-out to `B2`: hash only, no value moved, no personal data, no wallet |
| `D13` | Who maintains the register | A fourth work agent, `speace-alignment-scout`, at `d2` with the tools of the catalogue scout (web read, no code). It proposes register changes by pull request, with source and date. The founder alone sets `verified_on`. Until the role exists, the coordinator proposes register changes |
| `D14` | Accountable person for economic acts (`q_speace_economy`) | The founder, or a legal entity the founder controls, is the identified party for every economic act of `S3`. Agents act only under a signed mandate with a cap, an expiry and an allow-list of counterparties |
