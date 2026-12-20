# SPEACE Macro Phase 2 — epigenome guard

Phase 2 adds `EpigenomeGuard` and an optional `Kernel(..., epigenome_guard=...)`
integration. Without a guard, kernel behaviour is unchanged. With one:

- expired/revoked/mismatched signed manifest or epigenome blocks admission;
- `proposal_only`, `read_only`, `catalogue_only`,
  `no_direct_device_contact` and `no_personal_data` restrictions are enforced
  in authorize/ingest/proposal paths;
- message, proposal, request and runtime budgets are counted per UTC day and
  fail closed when exceeded.

The guard can only refuse or count. It cannot mint capabilities, admit nodes,
change trust/provenance, widen profiles or authorise execution. Objectives
remain proposal metadata and evaluation criteria, never trust or capability.
