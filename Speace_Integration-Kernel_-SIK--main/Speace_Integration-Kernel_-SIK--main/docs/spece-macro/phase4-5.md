# SPEACE Macro Phases 4 and 5

Phase 4 adds a treaty/peer-key registry, Ed25519 verification of
`ANNOUNCE`/`REQUEST`/`PROVIDE` proposal envelopes, proposal-only scope mapping
to `propose_to_cognition`, persistent replay protection and a quarantine inbox.
Transport remains outside `sik/` and is not implemented here; peer admission
still requires identity, accountable operator, treaty, gate, dwell and exit.

Phase 5 evolution releases record previous/new/rollback manifest digests, PR,
auditor, canary profile and baseline, and require a founder Ed25519 signature.
Nothing updates automatically and no swarm vote enacts a guideline.
