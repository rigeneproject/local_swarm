# SPEACE Macro Phase 1 — verifiable records

Phase 1 is implemented in `spece_macro/phase1.py`.

- Genome manifests and epigenomes carry a real Ed25519 signature and `key_id`,
  verified through `sik.crypto.Ed25519Root` over a purpose-separated envelope.
- Manifest hashes must match the loaded charter, `Self`, policy, root profile,
  regulatory-register version and objective-library version.
- Expiry, signer/key mismatch, revoked manifest/key/epigenome and binding
  mismatch fail closed.
- JSON loaders are size-bounded and reject unknown or missing fields.
- Conservative phase-1 budget caps: 100 messages/day, 20 proposals/day,
  100 requests/day and 3600 runtime seconds/day.
- Initial swarm scope allow-list: `proposal:announce`, `proposal:request`,
  `proposal:provide`. These are proposal scopes, not commands.

The founder private key remains offline; only the public `Ed25519Root` is
loaded by a cell. Verification still returns `authorises_execution=False`:
Phase 1 proves configuration identity, while admission and capabilities remain
exclusively with the SIK gate.
