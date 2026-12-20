# SPEACE Macro offline validators

Status: **proposed design probe**, outside the kernel. This document describes
code in `spece_macro/offline.py`; it does not amend the charter, `Self`, trust
policy, root profiles, roles or authorisations.

The module validates descriptive records only:

- `GenomeManifest`: version and SHA-256 bindings for charter, `Self`, policy,
  root profile, regulatory register and objective library;
- `Epigenome`: jurisdiction/domain restrictions and budgets bound to one
  manifest digest. Unknown or widening restrictions are refused;
- `Objective`: SDG/digital-agenda orientation with source, baseline, indicator,
  uncertainty, trade-offs, evidence and accountable person;
- `ImpactAssessment`: per-dimension direction with evidence and uncertainty.
  There is deliberately no aggregate score;
- `SwarmEnvelope`: typed `ANNOUNCE`/`REQUEST`/`PROVIDE` metadata with treaty,
  scope, payload digest, nonce and expiry, plus an in-memory replay guard for
  fixtures;
- `IntegrationTask`: problem, parties, lawful basis, licence/consent,
  interface, baseline, expected effect, uncertainty, risks, accountable
  person, stop rule and review date.

Every result has `authorises_execution=False`. A valid record is not admission,
trust, consent, a capability, a treaty, legal applicability or permission to
contact a device or agent. Signature references are recorded but not verified
by this offline probe. There is no network, discovery, recruitment, voting,
automatic update, SDG weighting or gate integration.

Activation in a kernel would require the applicable charter route, founder or
responsible-principal approval, signed releases where required, independent
audit and separate integration work.
