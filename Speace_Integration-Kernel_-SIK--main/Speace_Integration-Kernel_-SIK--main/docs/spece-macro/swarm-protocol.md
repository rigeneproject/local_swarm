# SIK swarm protocol — safe proposal

**Status:** proposed. No swarm, peer discovery, recruitment or inter-agent
connection is authorised by this document.

## 1. Topology

A swarm is a federation of accountable cells, not an anonymous mob. Each cell
has an operator, instance certificate, local ledger, resource budgets and
exit/revocation path. Roles are separated: scout, coordinator, auditor,
simulator, operator, diplomat and steward. Work agents remain at most `d2`;
external agents are nodes under treaty, never trusted peers by default.

## 2. Discovery and recruitment

Allowed discovery sources are opt-in registries, signed invitations and
official operator documentation read as data. Forbidden: unsolicited
handshakes, scraping forums/social networks for agents, probing endpoints,
credential use, or treating a public repository/tag as consent.

Joining requires:

1. operator identity and accountable person;
2. licence/terms and data-processing basis;
3. typed capability descriptor and dependency/skill allow-list pinned by hash;
4. alignment and risk-band assessment;
5. signed treaty with function/depth/resource/duration limits;
6. gate admission one depth at a time after dwell;
7. quarantine, revocation and exit terms.

Similarity, reputation or expected fitness never admits a peer.

## 3. Message layers

Authority uses typed, canonical, signed envelopes:

```text
sender_cert, treaty_id, capability_id, schema_version, nonce,
timestamp, expiry, payload_hash, payload, signature
```

Unsigned payloads are `P0` data in quarantine, never commands. `ANNOUNCE`,
`REQUEST` and `PROVIDE` create no authority by themselves.

Embeddings/vectors may index evidence and rank proposals. They are not a
command language, identity proof, privacy mechanism or trust input. A
768-dimensional float vector is also not automatically smaller or lower-energy
than a short typed message; quantisation, model identity/version, distance
metric and evidence hash must be declared, and energy must be measured against
a baseline under EGK-E5.

No heartbeat every few seconds by default. Use event-driven messages, coarse
state summaries and explicit budgets for requests, tokens, wall time and
energy.

## 4. Trust and immune response

Trust for admission comes from provenance, treaty, gate thresholds and dwell.
Learned reputation may order proposals only (EGK-E3); it must not change
`tau`, thresholds, provenance floors, profiles or capabilities.

Isolation/quarantine requires pre-agreed treaty/safety conditions and an
accountable authority, except immediate local fail-closed refusal of invalid,
expired, replayed or out-of-scope messages. Rollback means compensating
entries and capability revocation, not rewriting history or deleting another
cell's records.

Signed releases and replicated ledgers improve resilience. Consensus can order
shared records; it cannot establish scientific truth, legality or fitness.
GitHub/IPFS/NATS/libp2p are candidate transports/storage layers to assess for
availability, privacy, moderation, pinning, metadata leakage and exit.

## 5. Security claims rejected

- Vectors do not prevent prompt injection; adversarial embeddings and semantic
  injection remain possible.
- Embeddings can leak or permit reconstruction/correlation of source data.
- A signature proves key possession, not honest intent or correct fitness.
- Automatic connection on cosine similarity is forbidden.
- Automatic isolation from a scalar fitness/trust score is forbidden.
- “Energy -90%” and sub-second immune response are unmeasured claims.

## 6. Pilot

Start with three founder-controlled cells offline: scout, coordinator and
auditor. Exchange signed fixtures, prove replay/expiry/scope refusal,
quarantine and revocation, and measure cost/energy against typed-message and
natural-language baselines. Only then propose a treaty with one external agent
runtime.
