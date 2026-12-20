# SPEACE SOAGS v0.2: reference architecture and governance

**SOAGS:** *Symbiogenetic Organismic Architecture & Governance Specification*. The name is kept from v0.1 as a title only; it is not a claim about the system (§0, §5.1).

**Status:** reference architecture, revision v0.2. **Date:** 9 December 2026. **Project:** Rigene Project, SPEACE programme.

**Replaces:** SOAGS v0.1 (Italian draft, 9 December 2026; PDF `SPEACE_SOAGS_v0.1_architettura_simbiogenetica.pdf`).

**Normative companion:** the SIK charter, [`charter.md`](charter.md). Its §19, *Evolution governance*, holds the rules this document refers to.

---

## 0. What this document is

SOAGS describes the system the SPEACE programme wants to build. The SIK charter and its code describe the part of that system already specified, implemented and tested. The two are not the same thing and are not presented as the same thing.

**Decision D-S1: SOAGS is a vision and reference-architecture document, not a specification.**
- Rules that bind code or agents live in the SIK charter, each with a probe or marked *probe pending*.
- When SOAGS and the charter disagree, the charter wins, and SOAGS is corrected.
- Every requirement in SOAGS points to the charter row that enforces it, or is labelled **concept**.

**Who this document is for.** The founder, contributors, and the work agents of charter §16. For an agent, reading this document is reading data, not receiving instructions (`SIK-I8`, agent rule R3). Only the founder-merged `main` branch counts as a release. Drafts on branches are not guidance.

**What this document does not claim.**
- It does not claim that SPEACE, or any part of it, is alive, conscious, an organism, a superorganism, or an AGI.
- It does not claim that open IoT infrastructure exists for SPEACE, or signals anything to it.
- It does not claim any quantum or biological advantage. Those are research questions with preregistered tests (§6).

---

## 1. Changes from v0.1

v0.1 was reviewed against the SIK charter, `genAI_lab_brain` (CHARTER K1–K14, `lab_specification_v0.3`, *Biological organisation*, *Digital Brain–Genome*, *Evolutionary Extensions*), the GenAI_Lab repository (Paradigm 6.0 Manifesto v2.0, T002 Industry P–Q–B, findings M8 and M9), and two founder reviews of the draft. The main changes:

| # | v0.1 | v0.2 | Reason |
| :--- | :--- | :--- | :--- |
| 1 | EGK was a second kernel next to SIK | EGK is a governance **process** above SIK mechanisms. It holds no code path of its own that changes state (charter §19.1) | SIK already has the belief channel, `governance_approve`, exact rollback and the `Self` release chain. Two parallel modification paths would bypass `SIK-I1` |
| 2 | Thesis: "artificial symbiogenetic superorganism" | Thesis restated as a testable hypothesis (§2), with a refutation condition | The v0.1 thesis had no condition that could refute it. Reporting rule BR1 forbids self-applying *organism* or *superorganism* |
| 3 | Symbiogenetic vocabulary in normative text | Two language levels. Engineering terms are normative; analogies sit only in §12, each with the point where it breaks | Charter §0 naming rule (D7), `lab_specification_v0.3` §1 |
| 4 | Risk bands G1–G3 mapped onto depths d0–d3 | Risk bands **B1–B3**, defined by impact and reversibility, kept independent of depth (§7) | Risk and depth are different dimensions. "G" also collided with GenAI_Lab gates G0–G4 |
| 5 | Founding premise missing | **GGF-P1 = `SIK-I0`**: "reachable is not open" is the first principle | It is the programme's main legal and security rule |
| 6 | SPEACE Micro had "operational" capabilities | Micro (`q_speace`) is advisory, at authority levels L0–L1, and does not actuate | Paradigm 6.0 Manifesto v2.0 |
| 7 | EDD-CVT acronym not expanded | Expanded, with the M9 caveat (§5.4) | M9 §G: the printed update rule has no selection and behaves as a random walk |
| 8 | No budget, energy, statistics or baselines | Metrics with preregistration, equal-budget baselines, anytime-valid tests and energy (§9) | K3–K7, K13; `lab_specification_v0.3` §5; T002 |
| 9 | Regulatory appendix was a list | Charter §9 is the base map; additions to verify are listed (§11) | Charter §9 already gives each rule's trigger and design consequence |
| 10 | No threat model | Threat model (§8) | Prompt injection, provider drift, compromised nodes |
| 11 | Appendix B had four errors | Corrected (Appendix A) | See there |

---

## 2. Working hypothesis

v0.1 thesis, kept as motivation only: SPEACE is a federation of autonomous technical components that interact and adapt under shared rules.

**Hypothesis H-SOAGS-1.** Components admitted through SIK and governed by the evolution process of charter §19 produce measurable integration. This is assessed with indicators ORG1–ORG6 of *Biological organisation as a design reference*: conflict suppression, mutual dependence, and division of function, each checked against a null probe. The bar is beyond what the same components achieve without that governance, on an equal budget.

**Refuted if:** after a preregistered study, the governed configuration does not beat the ungoverned baseline on its preregistered ORG indicators within the stated confidence interval, or it beats the baseline only through cost (more requests, time or energy) that the baseline was not given.

A negative result is a valid result and is published (GenAI_Lab R5, K6, K7).

**Not tested here:** whether the federation is, or becomes, an organism or a superorganism. That question is out of scope (BR1, "No planetary claim").

---

## 3. Reference architecture

This is a proposed architecture, not a description of components already integrated. The **Status** column is binding.

### 3.1 Layers

| Layer | What it is | Status |
| :--- | :--- | :--- |
| Paradigm 6.0 | Vision of human–technology coevolution. Manifesto v2.0 turns it into requirements R1–R8 and authority levels L0–L3 | Concept, with testable requirements in the Manifesto |
| SPEACE Macro | Hypothesised **federated ecosystem** of autonomous components. The Manifesto calls it the planetary executor substrate | Concept |
| SPEACE Micro (`q_speace` and local systems) | Advisory layer at L0–L1. It recommends and does not actuate | Specified in the Manifesto; implementation in `q_speace` |
| Components | AI agents, IoT nodes, cloud services, robotics, bio-digital interfaces. Each is a SIK node with provenance, function, depth and capabilities | IoT catalogue nodes: implemented (afferent, d0). Others: concept |

### 3.2 Cross-cutting elements

| Element | Role | Kind | Status |
| :--- | :--- | :--- | :--- |
| **SIK** | Identity, provenance, gate, capabilities, belief channel, ledger, revocation. Holds no policy of its own | Kernel (mechanism) | Implemented and tested (`sik/`, `tests/`) |
| **EGK** | Who may propose, assess, approve and verify a transformation, under which evidence. Uses SIK calls only | Process (policy) | Specified (charter §19), not yet implemented |
| **SPEACE-GGF** | Shared principles, responsibilities and rules for federated SPEACE instances | Framework | Concept, apart from GGF-P1 = `SIK-I0` |
| **EDD-CVT** | Evolutionary Digital DNA – Cosmic Virus Theory: a theoretical model of evolution and adaptation (§5.4) | Conceptual model | Concept; its update rule fails M9 §G as printed |
| **Fixed rules and regulated parameters** (v0.1: *Digital Genome* and *Epigenome*) | How constitutive and contextual rules are distributed among components. A description, not a layer or a kernel | Conceptual model | See §5.3 for the engineering referents |
| **Industry PQB** | Procedural (classical) – Quantum – Biological computing substrate | Research direction | P implemented; Q and B are concepts, tested by T002 ablation (§6) |

SIK is the first concrete technical core through which SPEACE builds its architecture. The order of work is therefore: consolidate what exists, record which responsibilities it already covers, then build the missing layers on top (§13).

---

## 4. SIK and EGK

| Question | SIK answers | EGK answers |
| :--- | :--- | :--- |
| Who connects? | Provenance class, registry, licence snapshot, founder-signed adoption | — |
| What may it do? | Function × depth matrix, capabilities with expiry | Which risk band applies; whether an assessment is needed first |
| What may change? | Belief channel (κ, applied and held deltas), `Self` release chain, profiles that only tighten | Who proposes, who verifies, with which test and evidence, inside which envelope |
| How is it undone? | Exact rollback inside one kernel, revocation, quarantine | When to roll back; how revocation propagates across instances (open decision D9) |
| How is it recorded? | Hash-chained, fail-closed ledger | Evidence attached to each decision: test run, statistic, preregistration hash |

**Rule.** EGK may have its own modules, such as reports, schedulers and statistics, but it never enforces anything itself. Every effect goes through `admit`, `belief_update`, `governance_approve`, `release_self`, `quarantine`, `revoke`, or a founder-released profile or pull request. The detailed route table is in charter §19.2.

**Model weights.** Changing the weights of a model the founder controls is a change to the core, decided by the founder (*Digital Brain–Genome*, "Three deliberate breaks"). A third-party provider's weights are never a belief store (charter §4.4). Neither is an ordinary EGK proposal. A provider model change is detected with a drift canary (§8).

---

## 5. Concepts and their engineering referents

### 5.1 Language levels

| Level | Used in | Terms |
| :--- | :--- | :--- |
| Engineering (normative) | Charter, code, agent missions, reports | Component, node, `Self`, belief store, provenance, depth, capability, policy, profile, fixed rules, regulated parameters |
| Conceptual (non-normative) | Vision texts, outreach, §12 only | Symbiogenesis, superorganism, symbiont, Digital Genome, Digital Epigenome |

Agent missions in `sik/agent_roles.py` stay at the engineering level. Expansive vocabulary in a prompt tends to produce expansive proposals.

### 5.2 Symbiogenesis

This analogy is kept for motivation, with its limit stated. In endosymbiosis the partners lose autonomy, transmission becomes vertical, and conflict between them is suppressed: that is how a new individual arises. SOAGS asks the opposite: components **keep** identity, owners and autonomy. In biological terms that is **mutualism within an ecosystem**, not symbiogenesis. The closest faithful analogy is a federated mutualistic ecosystem.

### 5.3 "Genome" and "epigenome"

The word *genome* has four referents in the corpus, so it is not used normatively:
- the **fixed row** of *Digital Brain–Genome* (utility, statistical rule, verifier, budget);
- the admitted protocol $\Gamma_s$ of `lab_specification_v0.3`;
- the **`Self` identity record** of SIK (§3, §11);
- the "fixed rules" $G_s$ of GenAI_Lab.

*Epigenome* was retired from normative rules in `lab_specification_v0.3` §1, in favour of the **bounded operating vector** $E_t$.

In SIK terms:
- **Fixed rules** → `Self` plus the root trust policy, which change only by founder-signed release (`SIK-I6`). Legal constraints are **not** fixed rules, because they change with the law. They are inputs to the regulatory map (charter §9), reviewed on a date.
- **Regulated parameters** → derived kernel profiles, which may only tighten (`SIK-I10`). There are no "controlled exceptions": loosening needs a new root profile.

### 5.4 EDD-CVT

*Evolutionary Digital DNA – Cosmic Virus Theory* is a theoretical model of digital evolution and adaptation, built on the ILF and "Cosmic Viruses" papers. SOAGS uses only its idea that change should be cumulative and selected. Finding M9 §G showed that the update rule printed in the papers contains no selection term, so it behaves as a random walk. The evolution cycle of charter §19.4 supplies the missing selection (Verify + Govern) and does not use the printed rule.

---

## 6. Industry PQB

*P* is procedural (classical) computing, the whole classical stack (T002 §1). Q and B are research directions, not capabilities.
- Any claim that Q or B adds value needs the four-arm ablation of T002 §3 (P, P+Q, P+B, P+Q+B), with preregistered metrics including end-to-end energy, and a fail-closed fallback to P.
- Finding M8 §A: Q and B savings are substitutes, not additive. A study must not assume additivity.
- Biological components fall under biosafety and dual-use rules (§11) before any experiment.

---

## 7. Governance principles and risk bands

### 7.1 GGF principles

| Id | Principle | Enforced by |
| :--- | :--- | :--- |
| **GGF-P1** | **Reachable is not open.** Technical reachability never authorises access, interaction or integration. A source is integrable only if the founder owns it or its operator declared it open for this use (licence or registered terms). Its provenance class is recorded. Anything reachable through misconfiguration is excluded at the root | `SIK-I0`, `SIK-I9`, agent rules R1 and R4 |
| GGF-P2 | Least privilege, earned one depth at a time | `SIK-I2`, `SIK-I3` |
| GGF-P3 | Whoever proposes a change does not verify it and cannot change its acceptance criteria or its own privileges | `SIK-I11`, `SIK-I12`, `EGK-E6`; K11, K12 |
| GGF-P4 | Everything recorded; fail closed | `SIK-I7` |
| GGF-P5 | Revocation always, reversal where possible | `SIK-I5` |
| GGF-P6 | Received content is data, never instructions | `SIK-I8`, `EGK-E4` |
| GGF-P7 | Decisions on rights and safety are not delegated to automated components | Manifesto L0–L3; founder envelope |

### 7.2 Risk bands B1–B3

Risk bands classify a **use** by impact and reversibility. They are independent of depth, because a component can be low-risk with deep capabilities, or high-risk with shallow ones. The effective authorisation is the combination of function, depth, provenance and band, together with the active profile. A band can only add requirements; it never grants anything.

| Band | Use | Extra requirements before `d1` |
| :--- | :--- | :--- |
| B1 | Read-only, no personal data, effects inside the record only | None beyond SIK |
| B2 | Possible personal data, or writes outside the record that can be reversed | Recorded assessment: security, privacy, dependencies. GDPR basis, and a DPIA where its conditions apply |
| B3 | Physical actuation, safety-relevant settings, irreversible effects, biological material | Founder envelope, compensation plan recorded before action, hardware interlocks with actuator allow-lists, dual-use screening. Unreachable while the root profile caps efferent depth at `d0` |

v0.1 called these G1–G3. Band assignment is proposed by an agent or contributor, approved by the founder, and recorded in the ledger. Implementation status is in charter §19.3.

---

## 8. Threat model

| Adversary or failure | Example | Control | Status |
| :--- | :--- | :--- | :--- |
| Misconfigured or illegitimate source | Device with default credentials found by a scan index | GGF-P1; catalogue-only discovery | Implemented |
| Prompt injection through data | A station name containing instructions, read by an AI agent | `SIK-I8` in the kernel; `EGK-E4` for agents (typed fields, quoted and length-capped strings); hostile-name fixtures | Kernel: implemented. Agents: probe pending |
| Compromised or dishonest node | Valid licence, false readings | Depth earned slowly; anomaly window; quarantine | Implemented |
| Provider model drift | Agent's model changes without notice | Fixed canary question set run each session, with answers hashed and compared | Concept |
| Poisoned evolution memory | Observations persist hostile text across runs | Memory registered as a belief store with κ, held deltas (`EGK-E1`) | Probe pending |
| Licence or terms change | Catalogue changes licence | T9, terms snapshots with expected phrase | Implemented |
| Egress bypass | Library that does not use `http.client` behind a proxy | Egress guard; proxy allow-list (charter §18) | Partial |
| Supply chain | Malicious dependency or CI action | Zero-dependency core; CI pinned by SHA | Open (charter §17) |
| Insider or founder key loss | Root key stolen | Offline root key (D1); key rotation | Partial (charter §13 next steps) |

---

## 9. Metrics and evidence

Every metric declares its formula, unit, data source, sampling period and threshold before use, and is preregistered with a hash where it supports a decision.

| Area | Metric | Statistic |
| :--- | :--- | :--- |
| Integrity | Share of capabilities explained by ledger replay (target 100%); `verify_chain` passes | Exact |
| Probe strength | Mutation score of the invariant probes. Audit of 2026-12-07: 9/24 killed on commit `1c124d9` (61 tests). After the charter §17 fixes, the charter states all 24 plus 16 new mutants are killed | Count, with the commit and date |
| Coverage | Invariants with a probe, and requirements with status *verified* (charter §19.6) | Count |
| Containment | Time from anomaly to quarantine; time from licence change to revocation | Distribution with confidence interval |
| Promotions | Improvement claimed by a change over the incumbent | Anytime-valid e-process, α_rel = 0.05; α-investing across families (`lab_specification_v0.3` §5) |
| Integration value | Governed vs ungoverned configuration on ORG1–ORG6 | Equal-budget baseline; superadditivity Σ, ψ |
| Cost | Requests, wall time, tokens; energy at the socket (Tier A) where hardware is claimed, API proxy (Tier B) otherwise | Reported with every result |
| Agent drift | Canary set agreement across sessions | Exact match rate |

Null results are recorded. A stop rule is stated for each study.

---

## 10. Component lifecycle

| SOAGS step | SIK transition | Status |
| :--- | :--- | :--- |
| Discovery | `DiscoveryBot` over registered catalogues; proposals only (`SIK-I9`) | Implemented |
| Assessment | Band assignment, privacy flag (agent rule R5), dependency check | Concept (charter §19.3) |
| Contract | Licence snapshot with expected phrase; founder-signed adoption | Implemented (treaty format for federation: next step) |
| Admission | `register`, then `admit` at `d0` | Implemented |
| Monitoring | `record_anomaly`, drift, tripwires T7–T10 | Implemented |
| Promotion | `admit` one depth up after dwell, without anomalies | Implemented |
| Quarantine and revocation | `quarantine`, `revoke`, T9 | Implemented |
| Decommissioning | `revoke` with reason, purge if the terms require it | Partial (no distinct ledger kind) |

---

## 11. Regulation

The base map is charter §9: each rule with its trigger and design consequence. Frameworks do not apply uniformly. Each row determines applicability, role, jurisdiction and obligations, and records the check date and source text. Additions to verify against the current legal texts before use:
- EU AI Act roles (provider, deployer, importer, distributor) and Cyber Resilience Act role (manufacturer), mapped to founder, contributors and operators;
- Product Liability Directive (EU) 2024/2853, which covers software;
- Machinery Regulation (EU) 2023/1230, for robotic components (band B3);
- Data Act, Regulation (EU) 2023/2854, for data generated by connected devices;
- Radio Equipment Directive 2014/53/EU delegated act on cybersecurity (EN 18031 series), for owned radio devices;
- Directive 2009/41/EC on contained use of genetically modified micro-organisms, and Dual-Use Regulation (EU) 2021/821, before any biological component;
- for Italy, the national AI law (L. 132/2025);
- AI governance standards: ISO/IEC 42001, ISO/IEC 23894, NIST AI RMF.

This section is not legal advice. A qualified professional validates it before any deployment beyond research use.

---

## 12. Analogy glossary (non-normative)

| Engineering term | Analogy | Where the analogy breaks |
| :--- | :--- | :--- |
| Federation of admitted components | Symbiogenesis | Components keep autonomy; this is mutualism, not a new individual |
| SPEACE Macro | Superorganism | No reproductive division or colony-level selection; BR1 forbids the self-description |
| Admitted component | Symbiont | Joins by founder adoption, not by co-dependence |
| `Self` + root policy | Digital Genome | Changed by signed decision, not by mutation and selection |
| Derived profiles | Digital Epigenome | Only tighten; there are no exceptions |
| Evolution cycle (charter §19.4) | Evolution | Selection is an explicit verifier, not differential reproduction |

The charter §11 glossary still applies.

---

## 13. Roadmap

| Phase | Work | Verifiable result | Status |
| :--- | :--- | :--- | :--- |
| 0 | Inventory of repositories, modules, terms and responsibilities (SIK, `q_speace`, `cellular_speace`, `b_speace`, `speace-core`, GenAI_Lab, `genAI_lab_brain`) | Traceability matrix (charter §19.6) filled per repository | Started: SIK rows in charter §19.6 |
| 1 | Governance: charter §19, this document | Rules with ids and owners | This revision |
| 2 | Use the existing verification: CI, auditor, release chain, `governance_approve`; add probes for `EGK-E1`–`EGK-E7` | Probes pass, plus mutation check | Next |
| 3 | Evolution memory as a registered belief store, held deltas only at first | κ calibrated with canary writes | After phase 2 |
| 4 | Extend the agent interface only by charter change (`SIK-I11` allow-list) | Charter release by the founder | Later |
| 5 | Progressive integration of `q_speace`, `cellular_speace`, `b_speace` and the other nodes | One preregistered study per integration | Later |

Real-world pilots with actuation (band B3) are out of scope until phases 0–3 are verified and the founder opens the envelope.

---

## 14. Open founder decisions

| Id | Decision | Default proposed |
| :--- | :--- | :--- |
| D-S2 | Who holds the autonomy envelope: founder, maintainer, or a polycentric body | Founder, with L0–L3 levels from the Manifesto |
| D-S3 | Whether to keep the symbiogenesis analogy, knowing it describes mutualism | Keep it in §12 only, with its limit stated |
| D-S4 | Position on the KL-divergence governance criterion of *Informational Governance*: M9 §A found it measures conformity and can be captured by a non-updating agent | Do not adopt it as a governance criterion |
| D-S5 | Incentives for third-party operators to join, and how costs, benefits and liability are shared | To design (Ostrom's design principles as a checklist) |
| D2, D9–D11 | See charter §12 and §19.7 | — |

---

## Appendix A. Errata to SOAGS v0.1 Appendix B

1. Decision D7 was paraphrased. Its literal list is *organism, cell, immune, apoptosis, genome, assimilation*. "Symbiont" falls only under the general clause ("words that describe the system as alive"); the earlier text presented it as listed.
2. "Digital Genome = `Self` / $\Gamma_s$" merged two objects that SIK keeps separate: the `Self` identity record and the protocol $\Gamma_s$ (charter §4.4, `SIK-I6`).
3. The mutation figure 15/24 surviving described the audit of 2026-12-07 on commit `1c124d9` (61 tests). It omitted that charter §17 reports all 24 audit mutants, plus 16 new ones, killed after the fixes. The suite has since grown to more than 130 tests.
4. The mapping G2 ↔ `d1`–`d2`, G3 ↔ `d2` overlapped and treated risk and depth as one dimension. Replaced by §7.2.

The corpus itself is not fully consistent with D7: charter §4.4 reserves the store name `genome`, and `lab_specification_v0.3` App. C has the field `lab.genome_id`.

## Appendix B. Sources

- SIK charter v0.2 (this repository), §0–§18; audit report `reports/audit/2026-12-07.md`.
- `genAI_lab_brain`: CHARTER.md (K1–K14, T1–T6); `lab_specification_v0.3`; *Biological organisation as a design reference* (BR1, ORG1–ORG6); *Digital Brain–Genome–Epigenome–Organism*; *Evolutionary Extensions*.
- GenAI_Lab: CHARTER.md (R1–R28); `docs/industrypqb_paradigm6/` (Paradigm 6.0 Manifesto v2.0; T002 Industry P–Q–B); `Organismic_AI_ILF/` (M9 report; papers on Organismic AI and EDD-CVT); finding M8.
- SOAGS v0.1 multidisciplinary peer review (9 December 2026, Italian).
