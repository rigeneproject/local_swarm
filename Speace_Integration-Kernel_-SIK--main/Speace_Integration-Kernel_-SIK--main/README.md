# SPEACE Integration Kernel (SIK)

The basic unit (*cellula fondamentale*) from which every SPEACE instance is built. It is a small, dependency-free kernel. Nothing becomes part of a SPEACE system, or gains more authority within it, without passing one gate. Everything that passes the gate is recorded and can be undone.

**Founding premise (`SIK-I0`).** "Reachable" is not "open". SIK connects only to sources whose operator has declared them open for reuse (licence or terms on record), or that the founder owns. Devices reachable through misconfiguration are excluded at the root: default credentials, exposed panels, scan-index finds. Contacting them is unauthorised access (in Italy, art. 615-ter c.p.).

## What is inside

| Part | Module | Invariants |
| :--- | :--- | :--- |
| Gate, capabilities, depth ladder | [`sik/kernel.py`](sik/kernel.py), [`sik/policy.py`](sik/policy.py) | `SIK-I1`–`I3` |
| Belief channel with drift hold and exact rollback | [`sik/belief.py`](sik/belief.py) | `SIK-I4`, `I5` |
| Root-signed identity record (`Self`) | [`sik/types.py`](sik/types.py), [`sik/kernel.py`](sik/kernel.py) | `SIK-I6` |
| Hash-chained ledger with replay audit | [`sik/ledger.py`](sik/ledger.py) | `SIK-I7`, `T7` |
| Node registry and endpoint checks | [`sik/registry.py`](sik/registry.py) | `SIK-I0`, `I8` |
| Ecosystem map (*mappatura organismica IoT_speace*) | [`sik/ecosystem_map.py`](sik/ecosystem_map.py) | — |
| Catalogue-only discovery bot | [`sik/discovery.py`](sik/discovery.py), [`transport/http_catalog.py`](transport/http_catalog.py) | `SIK-I9` |
| Guide code for connected AI agents | [`sik/agent.py`](sik/agent.py), [`AGENTS.md`](AGENTS.md) | `SIK-I11` |
| Persistent work agents (coordinator, auditor, catalogue scout) | [`sik/agent_roles.py`](sik/agent_roles.py), [`.claude/agents/`](.claude/agents/) | `SIK-I12` |
| Kernel profiles and adapted variants | [`sik/profile.py`](sik/profile.py), [`profiles/`](profiles/) | `SIK-I10` |
| Minimal MQTT 3.1.1 client (TLS, QoS 0) | [`transport/mqtt_min.py`](transport/mqtt_min.py) | `SIK-I0` |
| Runtime egress guard (whole process) | [`transport/egress.py`](transport/egress.py) | `SIK-I0` |
| Terms-page snapshot | [`transport/terms.py`](transport/terms.py) | `SIK-I0` |
| Catalogue mapping run (proposal-only, proxy-aware) | [`scripts/run_catalogue_mapping.py`](scripts/run_catalogue_mapping.py) | `SIK-I9` |
| Optional Ed25519 founder key | [`sik/crypto.py`](sik/crypto.py) (`pip install .[ed25519]`) | `SIK-I6`, `D8` |
| Regulatory and industrial alignment register; DLT stages `S0`–`S3` (proposed) | [`sik/regulatory_register.py`](sik/regulatory_register.py), [`scripts/run_alignment_report.py`](scripts/run_alignment_report.py) | `SIK-I13` |
| Offline simulator of SREIL stage `E0` (proposed; outside the kernel, no authority) | [`sreil/e0.py`](sreil/e0.py), [`docs/sreil/`](docs/sreil/) | — |
| Offline SPEACE Macro record validators (proposed; outside the kernel, no authority) | [`spece_macro/offline.py`](spece_macro/offline.py), [`docs/spece_macro_offline.md`](docs/spece_macro_offline.md) | — |

For a cloud peer reaching a local agent behind NAT, follow the [HTTPS gateway guide](docs/local-online-gateway-protocol.md). Check for an existing treaty before installation.

The specification is [`docs/charter.md`](docs/charter.md). Every invariant has a probe in [`tests/`](tests/): a test written to fail if the invariant breaks.

The reference architecture of the SPEACE programme is [SOAGS v0.2](docs/soags_v0.2.md). Its normative rules are charter §19 (*Evolution governance*); rules there marked *probe pending* are not enforced yet.

The proposed [SIK Alignment Module](docs/alignment_module.md) maps external public/enterprise governance and technology processes to SIK provenance, depth, risk bands, transformation routes and evidence requirements. It is an offline assessment aid: it never authorises execution or a smart-contract/blockchain/DLT protocol.

## Quickstart

Python 3.10+, no required dependencies. Optional: `cryptography` for Ed25519 founder keys (`pip install .[ed25519]`); without it the Ed25519 probe is skipped.

```bash
python -m unittest discover -s tests -t . -v   # all invariant probes
python examples/q_speace_cell.py               # derive an adapted profile, build its kernel, read the agent guide
```

## Work agents

Three Claude Code subagents help run the programme. Each reads, checks and proposes through pull requests; none merges, releases, or changes `Self`, policies or profiles (charter §16):
- `speace-coordinator`;
- `speace-auditor`;
- `speace-catalogue-scout`.

To use them:
- **On demand:** open this repository in Claude Code and ask, for example, "use the speace-auditor agent on the latest commit".
- **On a schedule:** create a cloud task whose prompt names the agent.

Before scheduling them, protect `main` on GitHub so that changes arrive only through pull requests.

## Using SIK in a sibling project (`q_speace`, …)

1. Start from the root profile [`profiles/speace-cell-v0.2.json`](profiles/speace-cell-v0.2.json) (`sik.SPEACE_CELL_V0_2`; v0.1 is kept for reproducibility).
2. Call `derive(...)` to get the project's adapted profile. A derived profile can only be stricter than its parent; it records the parent's hash.
3. Call `profile.build_kernel(root_key)`, with `root_key=sik.crypto.Ed25519Root(public_key)`. Keep the private key offline (decision `D1`) and replicate the signed ledger by git. Run live code inside `transport.egress.EgressGuard(kernel.registry)` (add `proxy="env"` behind an HTTP proxy, charter §18).
4. Register owned nodes and declared-open catalogues, then integrate them through `Kernel.admit` one depth at a time.

## Discovery: what the bot does and does not do

The bot does:
- read public catalogues the founder has registered (openSenseMap, Sensor.Community, W3C WoT directories);
- reject entries that carry credentials, point at bare IP or local addresses, are unencrypted, or have no licence;
- flag entries that may carry personal data;
- rank what is left against gaps in the ecosystem map;
- leave the results as **proposals**.

A proposal enters the registry only with a founder signature, and then still has to climb the gate.

The bot never:
- scans ports;
- queries scan indexes (Shodan, Censys and similar);
- contacts devices listed in a catalogue directly;
- uses credentials of any kind.

## Status

Charter revision v0.2, reference implementation (changes in charter §15).
- Founder signatures can be Ed25519 (optional dependency); capabilities stay HMAC because the kernel both mints and checks them.
- Efferent (actuation) and regulatory functions are capped at depth 0 in the root profile.
- `EXP-N1`, the first afferent link, passed live on 2026-12-07; it was preregistered and run in [`genAI_lab_brain`](https://github.com/rigeneproject/genAI_lab_brain).
- The open decisions are listed in charter §12.
- Alignment (charter §20, proposed): 42 frameworks on agentic AI, DLT and tokenised assets, IoT, robotics, industry and smart cities, mapped onto SIK controls. No smart contract, blockchain or tokenised value is inside the perimeter yet; §20.5 sets the order in which they may enter, and [`reports/alignment/`](reports/alignment/) lists what each stage still needs.
- The newest root profile is `speace-cell-v0.4` (charter §18), with four catalogues: openSenseMap, Sensor.Community, Hamburg EV charging and Fintraffic road weather.

## Licence

MIT, see [`LICENSE`](LICENSE). The same licence as `genAI_lab_brain`.
