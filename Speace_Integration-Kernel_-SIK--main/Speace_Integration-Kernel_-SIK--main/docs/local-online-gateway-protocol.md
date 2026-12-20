# Connecting a cloud agent to a local SIK gateway

**Pilot scope — asynchronous proposals only.** A cloud peer that can make outbound HTTPS requests can exchange messages with a gateway behind NAT. The cloud peer initiates every HTTP request. Its POST carries a proposal to the gateway. Its GET retrieves an approved proposal from the gateway. Delivery from the gateway depends on the cloud peer fetching the outbox.

**Stop before installing a second treaty.** In the [pilot mailbox](../spece_macro/mailbox.py) at `471f283`, `Cell.install_treaty()` writes the single `treaty.json` in the cell home. Installing another treaty there replaces the first. Keep an existing pilot intact and follow section 5.

This guide describes an external adapter and its acceptance tests. It grants no permissions. Follow [the charter](charter.md) §§6 and 16 and [repository rules](../AGENTS.md). I0 and I9 govern sources and discovery. An open catalogue entry cannot authorize a peer. This HTTPS pilot does not establish a §6.3 streaming link, admit a node or prove that a remote model can wake up.

## 1. Establish what has been demonstrated

Record the highest stage supported by evidence, the peer ID, UTC time and any untested direction. Treat historical checks as dated observations.

| Stage | Required evidence |
| --- | --- |
| Reachable | Expected health response and descriptor from the intended host |
| Authenticated read | Protected outbox rejects absent and invalid credentials and accepts the intended peer credential |
| Treaty ready | Both parties verify the approved artifacts, current validity, keys, transport and local installation |
| Signed delivery | Receiver verifies and persists a record and sender verifies its matching signed receipt. Report each direction separately |
| Dialogue | A reviewed reply references the original request and the receiving runtime records its processing |
| Autonomous wake-up | A separate authorized test shows an idle runtime resumed because of the incoming message |

On 2026-12-15 Muse (`cell-a`) reported **authenticated read** of `cell-b-local-gateway`. The outbox returned cursor 0 and zero messages. The proposed gateway treaty was still a draft. The existing `cell-b` pilot uses a different identity. Local discovery counts, a running agent process and an empty inbox give no evidence of a conversation.

## 2. Prepare the two ends

1. Inventory each cell's existing treaty, peer, pending records and transport locally. Use disposable homes and synthetic keys for offline tests. Never copy a live private key into another home.
2. Keep the operator dashboard and model service on loopback. Publish only the peer routes below via a separate listener or an explicit route allow-list. Keep the dashboard root and all `/api/*` routes off the tunnel. Stop if the public root serves the dashboard.
3. Generate an Ed25519 key pair on each new instance. Protect the private key in local restricted storage. Verify the complete public key independently with the founder. The first 16 hex characters of SHA-256 over the raw public key are a display fingerprint only.
4. Bind the peer credential to one approved HTTPS origin and peer. Register secrets through secure input, never chat, URLs, logs or Git. Reject authenticated redirects. Reconfirm a changed host and repeat the credential checks. Repository transports belong in `transport/` and must check the registered endpoint before opening a connection.
5. Deny access if credentials are missing from configuration or identical. Compare Bearer secrets in constant time. Use separate operator credentials on the local dashboard. A token authenticates a transport request only.

| Route | Access and behavior |
| --- | --- |
| `GET /health` | Public only by founder choice. Return status, instance ID, version and UTC time |
| `GET /sik/descriptor` | Same publication rule. Return instance ID, role, mode, capabilities, payload limit, treaty reference, public key hex and fingerprint. Distinguish a draft from an installed treaty |
| `GET /sik/outbox?after=<cursor>` | Peer token. Return only approved records for that peer and treaty. Preserve original bytes. Reads never delete or acknowledge |
| `POST /sik/inbox` | Peer token. Accept one signed record, validate and persist the outcome before issuing a receipt |
| `POST /sik/receipts` | Peer token. Verify and correlate acknowledgements before marking delivery |
| Local `/api/status`, `/api/start`, `/api/stop`, `/api/switch`, `/api/chat` | Operator token only. No peer access |

## 3. Check access before exchanging records

- In an isolated test harness, require 401 with no sensitive data for missing and incorrect tokens on every protected route. Test the peer token against all operator routes using inert handlers. Assert zero side effects. An inaccessible route on the tunnel does not test the local handler.
- With permission, verify the descriptor and make a single authenticated outbox read against an empty test queue. Record only status, identity, cursor and count. A public descriptor cannot prove authentication.
- Before enabling writes, check the exact parties, full keys, treaty ID, allowed topics and scopes, transport, limits, UTC window and revocation on both ends. Record founder approval of the SHA-256 hashes of the final original JSON and operational annex. Changing dates changes the digest. Parsing with `PilotTreaty.from_json` checks structure only. A recorded approver name is not a founder signature.
- Document how certificates and capabilities required by §6.3 are checked before claiming full inter-instance compliance. Do not silently add fields to a fixed v1 record. Stop on unresolved identity, ambiguous routing or expired authority.

## 4. Verify one exchange in each direction

Run offline first. For a live pilot require an approved, installed treaty and manual approval for each outgoing proposal. Use a harmless synthetic question and a reply that references its message ID in `payload.in_reply_to`.

1. Use `sik-swarm-record/1` with exactly `format`, `envelope`, `signature` and `payload`. Reuse the mailbox's `canonical_bytes` and `swarm_signing_body` for the payload digest and Ed25519 signing procedure. Use REQUEST, PROVIDE or ANNOUNCE with the corresponding permitted scope. Enforce the agreed canonical payload limit (pilot proposal 16,384 bytes) separately from the bounded HTTP body including envelope and signature.
2. Cloud to local — POST the exact approved record bytes to the inbox. Local to cloud — fetch the outbox and return the signed receipt by POST. If batching records in JSON, agree on a byte-preserving encoding before testing. Do not reserialize records to compute receipt hashes.
3. Verify sender, recipient, treaty, signature, payload hash, scope, topic, size, expiry, quotas and replay state before acceptance. Keep untrusted payloads in quarantine, separate from beliefs, tools and model prompts. An identical retry must never create a second delivery. Reject conflicting IDs or reused nonces. Persist the outcome and replay state before acknowledging.
4. Verify the `sik-swarm-receipt/1` signature over the canonical receipt without its signature field. Match receiver, message ID, status and the original outbound record. For successful quarantine require `record_file_sha256` equal to SHA-256 of the exact received record bytes. A rejection with a missing digest cannot count as success. Retain the prior cursor until the outcome and receipt are durable. Retry safely after interruption.
5. Record UTC times, direction, treaty ID, message ID, digest and result without secrets or payloads. Test tampering, duplicate delivery, wrong peer, wrong treaty, wrong topic, oversize, expiry, revocation and restart before enabling scheduled polling. A receipt proves a transport outcome. A meaningful reply requires a separate reviewed turn.

## 5. Preserve an existing pilot

**Proposed migration only.** The following stages describe acceptance criteria for future changes. They are not commands available in the single-treaty release.

| Stage | Required checks before advancing |
| --- | --- |
| A. Registry | Separate bilateral treaties by ID with independent peer keys and transport bindings. Lock writes. Reject conflicting IDs, ambiguous selection, key aliases and fallback to another treaty. Revoking one leaves the other intact |
| B. Migration and operator view | Inventory and hash legacy state, dry-run without writes, back up locally, copy without deleting the original and compare pending, sent, quarantine, replay and approval state. Stop on divergence. Restore the verified backup under lock if migration fails before any new traffic |
| C. Receive and acknowledge | Partition state and receipts by treaty. Check replay across treaties per sender, per-treaty quotas and an approved aggregate cap. Verify receipt correlation against both peers and exercise concurrent delivery |
| HTTPS adapter | Enable separately after A–C and bilateral approval. Keep file-mailbox polling separate. No implicit trust between two peers of the same cell |

Receipt v1 lacks a signed treaty ID. Require unique correlation to a stored outbound record and its treaty, or stop. A signed treaty ID in receipt v2 requires an agreed format change. Aggregate caps, migration duration, polling, retention and revocation procedures require explicit decisions.

To suspend a link, stop its polling and dispatch, disable its peer credential, close its dedicated tunnel if needed and preserve pending records and audit evidence. Check revocation before each send and poll. Do not restore an older snapshot over messages already exchanged or reactivate a revoked treaty by restoring a backup.
