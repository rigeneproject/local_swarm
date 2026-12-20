# SREIL protocol and infrastructure matrix

**Consulted:** 2026-12-09. Documentary research only: no operational API,
wallet, testnet, device or code execution. “Implemented” below means external
technology exists; nothing in this matrix is implemented or authorised in SIK.

Alignment readings use charter §20 concepts for EU/IT: route, band and likely
status if proposed now. They are described assessments, not execution and not
legal advice. Software licence is not data licence, network access or
regulatory authorisation.

## Identity, mandates and agent payments

| Candidate | State / licence or terms | Interface and maturity | SIK reading |
| :--- | :--- | :--- | :--- |
| W3C VC 2.0 + DID Core | Specified; W3C Recommendation; W3C document/software licence, implementations separate | Issuer-holder-verifier, presentations, status lists, DID documents/resolvers | E0/E1 rights/mandates; S2 if issuer accepted for P2. B2 if personal data. Credential ≠ capability |
| OpenID4VCI/OpenID4VP 1.0 | Specified; OIDF Final Specifications, royalty-free specification licence | OAuth issuance/presentation APIs for VC, SD-JWT VC, mdoc | E1/S2; endpoint, replay and privacy assessment required |
| eIDAS/EUDI Wallet | Specified, implementation in progress; Reg. (EU) 2024/1183, national terms to verify | Qualified identity/attributes and national wallets | S2 accountable-person evidence; not an agent identity by itself |
| ERC-8004 | Proposed; ERC document CC0, implementations to verify | On-chain identity/reputation/validation registries, `agentURI` | S0 read candidate, S2 only by D2; reputation must not enter trust/admission |
| ERC-4337 | Specified; ERC CC0, account/entrypoint licences separate | Smart accounts, UserOperations, bundlers/paymasters, JSON-RPC | S3/B3 settlement adapter; wallet/keys/fees |
| EIP-7702 | Specified; EIP CC0, delegated code separate | EOA delegation to smart-account logic | S3/B3 alternative; delegation/phishing risk |
| AP2 | Specified/proposed; Apache-2.0 | Signed checkout/payment mandates and receipts over A2A/UCP | E1 mandate model; S3 when connected to payment rail |
| x402 | Specified; Apache-2.0 | HTTP 402 payment schemes and facilitators | S3/B3; token/finality/AML/accountable person |
| ACP | Specified/proposed, beta; Apache-2.0 specification, provider terms separate | Agentic checkout/delegated payment OpenAPI | E1 interface study; S3 traditional rail; provider lock-in |
| GNU Taler | Implemented externally; component licences LGPL/GPL/AGPL | Wallet, merchant backend, exchange, REST APIs | S3 non-DLT adapter; regulated exchange/operator still required |

Sources: [W3C VC](https://www.w3.org/news/2025/the-verifiable-credentials-2-0-family-of-specifications-is-now-a-w3c-recommendation/),
[DID Core](https://www.w3.org/TR/did-core),
[OpenID specifications](https://openid.net/developers/specs/),
[European Commission EUDI](https://digital-strategy.ec.europa.eu/en/node/12616/printable/pdf),
[ERC-8004](https://eips.ethereum.org/EIPS/eip-8004),
[ERC-4337](https://eips.ethereum.org/EIPS/eip-4337),
[EIP-7702](https://eips.ethereum.org/EIPS/eip-7702),
[AP2](https://github.com/google-agentic-commerce/AP2),
[x402](https://github.com/coinbase/x402),
[ACP](https://github.com/agentic-commerce-protocol/agentic-commerce-protocol),
[GNU Taler licensing](https://docs.taler.net/global-licensing.html).

## DLT, permissioned and traditional registries

| Candidate | State / licence or terms | Interface and maturity | SIK reading |
| :--- | :--- | :--- | :--- |
| Ethereum | Implemented externally; client licences vary, RPC/provider terms separate | JSON-RPC/Beacon APIs, mature ecosystem | S0 read, S1 anchor, S2 attestation, S3 settlement; writes B3 |
| IOTA | Implemented externally; components mainly Apache-2.0, network/data terms to verify | Rebased/Move, SDK/GraphQL; migration churn from Stardust | S0–S3 possible, continuity/API risk requires stronger verification |
| Hedera | Implemented externally; Hiero Apache-2.0, mainnet fees/rules | SDK, EVM/JSON-RPC relay, token/consensus services | S0–S3; council governance and token admin powers are risks |
| Hyperledger Fabric | Implemented externally; mainly Apache-2.0, network agreements separate | Gateway APIs, chaincode, channels/private data | E1 federated registry; S3 if external value/obligations |
| Besu | Implemented externally; Apache-2.0 | Ethereum JSON-RPC; QBFT/IBFT private networks | E1 private/federated; S1–S3 by use; privacy layer separate |
| Corda | Implemented externally; edition/enterprise licence to verify | CorDapps, flows, REST, notary finality | E1 agreements; S3 value/rights; vendor/notary trust |
| EBSI | Implemented externally, permissioned; access/component licences to verify | DID/VC, anchoring, track-and-trace/tokenisation APIs | S1/S2 institutional candidate; S3 only authorised tokenisation |
| OpenTimestamps | Implemented externally; client/libraries LGPL-3.0-or-later, calendars no SLA | Hash aggregation anchored to Bitcoin | S1 lightest candidate; endpoint/terms and D12 still required |
| SEPA Instant / PSD2 | Implemented externally, regulated; EPC rulebook and PSP contracts | ISO 20022 between PSPs; bank APIs vary | S3 traditional settlement; authorised intermediary/KYC/AML |
| Bilateral/federated registers | Specified/proposed for SREIL; component licences separate | SIK ledger, signatures, VC/status lists, treaties | E0/E1 base; S2 if VC evidence accepted for provenance |

Sources: [Ethereum JSON-RPC](https://ethereum.org/developers/docs/apis/json-rpc/),
[Ethereum open source](https://ethereum.org/open-source/),
[IOTA migration](https://docs.iota.org/developer/stardust/stardust-migration),
[Hedera](https://docs.hedera.com/learn/getting-started/what-is-hedera),
[Fabric Gateway](https://github.com/hyperledger/fabric-gateway),
[Besu permissioning](https://docs.besu-eth.org/private-networks/how-to/use-local-permissioning),
[Corda privacy](https://docs.r3.com/en/platform/corda/5.2/developing-applications/ledger/enhanced-ledger-privacy.html),
[EBSI](https://ec.europa.eu/digital-building-blocks/sites/spaces/EBSI/overview),
[OpenTimestamps](https://opentimestamps.org/),
[EPC SCT Instant rulebook](https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2026-09/EPC004-16%202025%20SCT%20Instant%20Rulebook%20v1.2.pdf).

## Compute, data, storage, IoT and energy

| Candidate | State / licence or terms | Interface and maturity | SIK reading |
| :--- | :--- | :--- | :--- |
| Akash | Implemented externally; node/provider Apache-2.0, Console/data terms separate | SDL, provider bids/leases, Console read API, chain/provider APIs | S0 metadata only if data terms verified; lease/payment S3/B3 |
| Golem | Implemented externally; Yagna GPL-3.0, network-data licence unclear | Provider/requestor P2P, SDK/local daemon APIs, GLM payment | S0 conditional; execution/payment S3/B3 |
| Ocean Protocol | Implemented externally; examined components Apache-2.0, asset licence per publisher; continuity to verify | Data NFT/datatoken, DDO/DID, provider, compute-to-data | S2 design reference for rights; purchase/compute S3/B3 |
| Filecoin/IPFS | Implemented externally; provider/on-ramp terms and software licence to re-verify from clean official source | Storage deals/proofs; CID content addressing, gateways/Kubo RPC | IPFS own/federated E1; public metadata S0 conditional; deals S3/B3 |
| Helium | Implemented externally; no clear data licence found, website terms restrictive | Entity API, Solana/oracle data, H3 location | S0 blocked until licence/privacy basis verified; rewards S3 |
| Streamr | Implemented externally; no general data licence, software licence to re-verify | Streams, on-chain permissions, SDK/MQTT/WebSocket/HTTP | S0 only per verified stream; permissions/payment S3 |
| Energy Web | Implemented externally/in migration; examined components GPL-3.0, network/token terms separate | DID/VC, Switchboard/IAM, SSI-Hub, EVM chain | S2 design reference; staking/token/transactions S3 |
| Flexidao | Implemented externally, commercial platform; contract/API terms | Electricity data and Energy Attribute/Granular Certificate APIs | E1 contracted adapter; not an open protocol or public DLT |
| OCPP | Specified/implemented externally; documents/implementations licences vary | Charging station ↔ management system, smart charging/V2X | E0/E1 metadata/signals; charge control B3/efferent |
| OpenADR | Specified/implemented externally; public specification, certification controlled | REST/OpenAPI VTN/VEN demand-response events | E1 signals; DER/load actuation B3 |
| IEEE 2030.5 | Specified/implemented externally; standard text licence to verify | REST/HTTPS DER, metering, pricing, mTLS | E1 metadata/signals; DER control B3 |
| W3C WoT Thing Description | Specified; W3C Recommendation | JSON/JSON-LD resource/interface description and security schemes | Strong E0 Resource Registry model; TD grants no data licence/access |
| OGC SensorThings | Specified/implemented externally; open standard, dataset licence separate | REST/JSON Things/Datastreams/Observations; already used for Hamburg | E0/E1 sensing/catalogue; tasking/control B3 |

Sources: [Akash API](https://akash.network/docs/api-documentation/rest-api/),
[Golem](https://docs.golem.network/docs/golem),
[Ocean](https://docs.oceanprotocol.com/),
[Filecoin](https://docs.filecoin.io/),
[IPFS](https://docs.ipfs.tech/),
[Helium Entity API](https://docs.helium.com/network-data/entity-api/),
[Streamr permissions](https://docs.streamr.network/usage/streams/permissions/),
[Energy Web](https://docs.energyweb.org/),
[Flexidao](https://www.flexidao.com/solutions/granular-scope-2-accounting),
[Open Charge Alliance](https://openchargealliance.org/faq/),
[OpenADR 3](https://www.openadr.org/openadr-3-0),
[IEEE 2030 series](https://sagroups.ieee.org/scc21/ieee-2030-series-selection/),
[W3C WoT TD](https://www.w3.org/TR/wot-thing-description/),
[OGC SensorThings](https://ogcapi.ogc.org/sensorthings/).

## Compatibility conclusions

- **Proposed E0:** W3C WoT + OGC SensorThings descriptive models and the SIK
  ledger; no external candidate is required.
- **Proposed E1:** VC/OpenID4VC mandates, federated registers, contracted
  traditional services and energy signals, without external value movement.
- **S0 conditional:** Akash metadata, a specific Streamr stream, public
  Filecoin/IPFS metadata and public DLT reads only after data licence/terms,
  snapshot, parser and founder adoption. Helium remains blocked.
- **S1:** OpenTimestamps first candidate; EBSI institutional alternative.
- **S2:** VC/OpenID4VC/eIDAS before ERC-8004; external reputation is evidence
  to assess, never trust input by default.
- **S3/B3:** ERC-4337/EIP-7702, x402, ACP, Taler, SEPA/PSD2, marketplace
  leases/deals and token transfers. Adapter choice follows jurisdiction,
  accountable person and reversibility, not chain preference.

## To verify

Filecoin/IPFS and Streamr software licences from clean official sources;
Akash Console and Golem data terms; IEEE 2030.5 text access/licence; Ocean
continuity; Helium privacy basis; Corda/EBSI component licences and access;
current EU/IT applicability of every binding framework. No `verified_on`
value is proposed for the regulatory register.
