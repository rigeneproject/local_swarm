"""Regulatory and industrial alignment register (charter §9 `L3`, §20; proposed invariant `SIK-I13`).

The register expresses external regimes in one vocabulary: the controls of SIK. Laws, standards and
industry protocols on agentic AI, DLT and tokenised assets, IoT, robotics, industry 4.0/5.0 and smart
cities each become a list of requirements, and each requirement names the SIK controls that meet it.
Three uses follow:

- **assess** one planned use (a `Deployment`): which frameworks apply, which controls they ask for,
  which of those SIK has, and what blocks the use;
- **crosswalk** all frameworks: which controls many regimes ask for alike. The controls required
  across several jurisdictions and domains form the harmonised baseline (`harmonised_baseline`);
- **stage** the entry of DLT, smart contracts and tokenised value (`DLT_STAGES`): what each stage
  needs from the profile, from founder decisions and from the controls.

Rules (charter §20):

- Alignment only adds requirements. It never mints a capability, changes a node, a profile, a policy
  or `Self`, and nothing in `policy.py` or `kernel.py` reads it (`SIK-I13`, as `B1`–`B3` in §19.3).
- More facts never mean fewer requirements: requirements are monotone in the deployment's triggers.
- An entry is a design input, not legal advice. `verified_on` stays `None` until the founder has
  checked the current legal text; a binding framework that is not verified blocks any use beyond
  research (§9: "record the check, its date and the source text used").
- No network code: the register is data in this module. Agents propose register changes by pull
  request (route `X-D`); the founder merges.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from .canonical import sha256_canonical
from .crypto import envelope, verify_root
from .types import Function

REGISTER_VERSION = "2026-12-09.1"
# Date of the knowledge the entries were written from. Each entry still needs the founder's check.
DRAFTED_ON = "2026-12-09"


class Trigger(str, Enum):
    """Facts about a planned use that make a framework apply. `ALWAYS` is part of every use."""

    ALWAYS = "always"
    ITALY = "italy"                                    # the founder or an instance operates in Italy
    EU_MARKET = "eu_market"                            # an AI system placed on the market or put into service in the EU
    AI_INTERACTS_WITH_PEOPLE = "ai_interacts_with_people"
    HIGH_RISK_AI = "high_risk_ai"                      # an Annex III use of the AI Act
    PERSONAL_DATA = "personal_data"
    PUBLIC_SECTOR_DATA = "public_sector_data"          # reuse of open or public-sector data (catalogues)
    PUBLIC_BODY = "public_body"                        # operated with or for a public body (smart-city partner)
    DATA_INTERMEDIATION = "data_intermediation"        # SIK offered as a data-sharing service to others
    ACTUATION = "actuation"                            # physical effects out of an adapter
    SAFETY_RELEVANT = "safety_relevant"
    INDUSTRIAL_OT = "industrial_ot"
    MACHINERY = "machinery"                            # robots or machinery placed on the market
    PRODUCT_DIGITAL_ELEMENTS = "product_digital_elements"  # software or hardware placed on the EU market
    RADIO_EQUIPMENT = "radio_equipment"
    CONSUMER_IOT = "consumer_iot"                      # owned consumer IoT devices used as nodes
    ESSENTIAL_ENTITY = "essential_entity"              # NIS2 scope
    FINANCIAL_ENTITY = "financial_entity"              # DORA scope (includes crypto-asset service providers)
    DLT_READ = "dlt_read"                              # reading public ledger data
    DLT_WRITE = "dlt_write"                            # writing to a public ledger (irreversible, outside the record)
    TRUST_SERVICE = "trust_service"                    # electronic ledger or attestation offered as a trust service
    ATTESTATION_INTAKE = "attestation_intake"          # third-party attestations accepted as input to provenance
    SMART_CONTRACT_EXECUTION = "smart_contract_execution"
    SMART_CONTRACT_DATA_SHARING = "smart_contract_data_sharing"  # Data Act art. 36
    CRYPTO_ASSET_ISSUANCE = "crypto_asset_issuance"
    CRYPTO_ASSET_SERVICE = "crypto_asset_service"      # custody, exchange or transfer on behalf of others
    CRYPTO_TRANSFER = "crypto_transfer"
    STABLECOIN_PAYMENT = "stablecoin_payment"
    TOKENISED_FINANCIAL_INSTRUMENT = "tokenised_financial_instrument"
    PAYMENT = "payment"                                # any movement of value, fees included
    AUTONOMOUS_AGENT_TRANSACTION = "autonomous_agent_transaction"
    INTERNAL_CREDITS = "internal_credits"              # SREIL E0 service credits recorded in the SIK ledger
    US_NEXUS = "us_nexus"


class Domain(str, Enum):
    AGENTIC_AI = "agentic_ai"
    DLT = "dlt"
    TOKENISATION = "tokenisation"
    IOT = "iot"
    ROBOTICS = "robotics"
    INDUSTRY = "industry"
    SMART_CITY = "smart_city"
    DATA = "data"
    CYBER = "cyber"
    CRIMINAL = "criminal"
    PAYMENTS = "payments"


class Kind(str, Enum):
    LAW = "law"                # binding legal act
    STANDARD = "standard"      # technical standard (binding only where a law refers to it)
    GUIDANCE = "guidance"      # international principles, recommendations
    PROTOCOL = "protocol"      # industry or open protocol, voluntary


class ControlStatus(str, Enum):
    IMPLEMENTED = "implemented"   # code and probe in this repository
    SPECIFIED = "specified"       # in the charter, no code or no probe yet
    MISSING = "missing"           # neither


class Band(str, Enum):
    B1 = "B1"
    B2 = "B2"
    B3 = "B3"


@dataclass(frozen=True)
class Control:
    control_id: str
    title: str
    sik_ref: str
    status: ControlStatus


@dataclass(frozen=True)
class Requirement:
    """One duty of a framework. With `when` set, it applies only if one of those facts is also present
    (a narrower scope than the framework's own triggers)."""

    ref: str
    summary: str
    controls: Tuple[str, ...]
    when: Tuple["Trigger", ...] = ()

    def applies(self, facts: FrozenSet["Trigger"]) -> bool:
        return not self.when or any(t in facts for t in self.when)


@dataclass(frozen=True)
class Framework:
    framework_id: str
    title: str
    jurisdiction: str
    kind: Kind
    domains: Tuple[Domain, ...]
    triggers: Tuple[Trigger, ...]
    status: str
    citation: str
    requirements: Tuple[Requirement, ...]
    url: Optional[str] = None
    verified_on: Optional[str] = None

    @property
    def binding(self) -> bool:
        return self.kind == Kind.LAW

    def applies(self, facts: FrozenSet[Trigger]) -> bool:
        return any(t in facts for t in self.triggers)

    def canonical(self) -> Dict[str, Any]:
        return {
            "framework_id": self.framework_id, "title": self.title, "jurisdiction": self.jurisdiction,
            "kind": self.kind.value, "domains": sorted(d.value for d in self.domains),
            "triggers": sorted(t.value for t in self.triggers), "status": self.status,
            "citation": self.citation, "url": self.url, "verified_on": self.verified_on,
            "requirements": [{"ref": r.ref, "summary": r.summary, "controls": sorted(r.controls),
                              "when": sorted(t.value for t in r.when)} for r in self.requirements],
        }


# --------------------------------------------------------------------------------------- controls

_I, _S, _M = ControlStatus.IMPLEMENTED, ControlStatus.SPECIFIED, ControlStatus.MISSING

CONTROLS: Dict[str, Control] = {c.control_id: c for c in (
    # Implemented: code and probe in this repository.
    Control("C-LEDGER", "Hash-chained, fail-closed record of every decision", "SIK-I7", _I),
    Control("C-GATE", "Complete mediation; no ambient authority", "SIK-I1, SIK-I2", _I),
    Control("C-DEPTH", "Earned, monotone depth with dwell", "SIK-I3", _I),
    Control("C-REVOKE", "Revocation at once; reversal inside the record", "SIK-I5 (a)(b)", _I),
    Control("C-ROLLBACK", "Belief channel with drift hold and exact rollback", "SIK-I4, SIK-I5", _I),
    Control("C-LEGIT", "Legitimate sources only: reachable is not open", "SIK-I0", _I),
    Control("C-EGRESS", "Runtime egress guard on registered endpoints", "SIK-I0, §4.0", _I),
    Control("C-LICENCE", "Licence and terms snapshot; revoke on change", "transport/terms.py, T9", _I),
    Control("C-PD-FLAG", "Personal-data flag on nodes", "R5, §7.2", _I),
    Control("C-GDPR-BASIS", "No depth above d0 with personal data and no recorded basis", "kernel._refusal, §9", _I),
    Control("C-IDENTITY", "Root-signed Self; optional Ed25519 founder key", "SIK-I6, D8", _I),
    Control("C-DATA-NOT-COMMANDS", "Received content is data, never instructions", "SIK-I8, EGK-E4", _I),
    Control("C-HUMAN-GOVERNANCE", "Held deltas; founder approval above threshold", "§4.4, X-A", _I),
    Control("C-PROFILE-TIGHTEN", "Derived profiles only tighten", "SIK-I10", _I),
    Control("C-AGENTS-PROPOSE", "Agents suggest and propose; they do not decide", "SIK-I11, SIK-I12", _I),
    Control("C-NO-DEFAULT-CREDENTIALS", "No default or leaked credentials; credentialed entries rejected", "R1, SIK-I9", _I),
    # Specified in the charter, not built.
    Control("C-FOUNDER-ENVELOPE", "Founder envelope for non-reversible actions", "K11, T6, §5 efferent d2", _S),
    Control("C-COMPENSATION", "Compensation plan recorded before an irreversible action", "SIK-I5 (c)", _S),
    Control("C-RISK-BAND", "Risk band per use, recorded", "§19.3, D10", _S),
    Control("C-RISK-ASSESSMENT", "Recorded assessment: security, privacy, dependencies", "§19.3 B2", _S),
    Control("C-DPIA", "Data protection impact assessment before d1 where required", "§9", _S),
    Control("C-INSTANCE-CERTS", "Instance certificates, key rotation, revocation list", "§13, T10", _S),
    Control("C-TREATIES", "Signed federation treaties", "§6.2, §13", _S),
    Control("C-DLT-ANCHOR", "Ledger head hashes anchored on a DLT", "D1 (deferred)", _S),
    Control("C-ATTESTATION-REGISTRY", "Founder-accepted attestation registry for P2", "§3.1, D2", _S),
    Control("C-INTERLOCKS", "Hardware interlocks and actuator allow-lists", "§19.3 B3", _S),
    Control("C-ZONES-CONDUITS", "Zones and conduits mapped onto function x depth cells", "§9 IEC 62443", _S),
    Control("C-ISMS", "ISMS: asset register, access control, logging", "§9 ISO/IEC 27001", _S),
    Control("C-EVIDENCE", "Every decision cites test run, statistic, hypothesis hash, commit", "EGK-E7", _S),
    # Missing: neither in the charter's mechanisms nor in code.
    Control("C-AI-TRANSPARENCY", "People are told they interact with an AI agent", "—", _M),
    Control("C-INCIDENT-REPORTING", "Incident and vulnerability reporting process", "—", _M),
    Control("C-SBOM", "Vulnerability handling and SBOM for released packages", "§9 CRA (stated, not built)", _M),
    Control("C-ACCOUNTABLE-PERSON", "Identified legal or natural person accountable for each economic act (KYC)", "—", _M),
    Control("C-KEY-CUSTODY", "Custody of ledger keys apart from the root key, with limits", "—", _M),
    Control("C-SPEND-LIMITS", "Per-agent spending caps, rate limits and allow-listed counterparties", "—", _M),
    Control("C-TRAVEL-RULE", "Originator and beneficiary information with each crypto transfer", "—", _M),
    Control("C-AML-SCREENING", "Sanctions and anti-money-laundering screening of counterparties", "—", _M),
    Control("C-SC-TERMINATION", "Smart contract can be safely terminated or interrupted", "—", _M),
    Control("C-SC-ACCESS-CONTROL", "Access control inside the smart contract", "—", _M),
    Control("C-SC-ARCHIVING", "Archiving and continuity of contract data and transactions", "—", _M),
    Control("C-SC-AUDIT", "Independent audit or formal verification of contract code", "—", _M),
    Control("C-TOKEN-DISCLOSURE", "White paper or prospectus for issued tokens", "—", _M),
    Control("C-AUTHORISATION", "Licence or authorisation from the competent authority, or a regulated intermediary", "—", _M),
    Control("C-ICT-RISK", "ICT risk management and resilience testing", "—", _M),
    Control("C-CONFORMITY", "Conformity assessment and CE marking of products", "—", _M),
    Control("C-SAFETY-FUNCTIONS", "Functional safety of robots and machinery", "—", _M),
    Control("C-CREDIT-SCOPE", "Internal credits resource-denominated, non-transferable outside founder-controlled "
            "instances, non-convertible, capped, expiring, voidable", "SREIL E0 (proposed)", _M),
)}


def _r(ref: str, summary: str, *controls: str, when: Tuple[Trigger, ...] = ()) -> Requirement:
    return Requirement(ref, summary, tuple(controls), when)


T, D, K = Trigger, Domain, Kind
# AI Act high-risk duties: safety components (actuation, machinery, OT) or an Annex III use.
_HR = (Trigger.HIGH_RISK_AI, Trigger.SAFETY_RELEVANT, Trigger.MACHINERY, Trigger.INDUSTRIAL_OT)


def _eli(kind: str, year: int, number: int) -> str:
    return f"http://data.europa.eu/eli/{kind}/{year}/{number}/oj"


def _nir(kind: str, year: int, number: int) -> str:
    return f"https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:{kind}:{year};{number}"


# --------------------------------------------------------------------------------------- register
# Each entry was drafted on DRAFTED_ON from general knowledge. Dates and scope can be out of date or
# wrong; `verified_on` stays None until the founder has read the current text (§9).

REGISTER: Tuple[Framework, ...] = (
    # ---------------------------------------------------------------- agentic and general AI
    Framework(
        "eu-ai-act", "Artificial Intelligence Act, Reg. (EU) 2024/1689", "EU", K.LAW,
        (D.AGENTIC_AI, D.ROBOTICS, D.SMART_CITY), (T.EU_MARKET, T.AI_INTERACTS_WITH_PEOPLE),
        "Phasing in: prohibitions from 2025-02-02, general-purpose models from 2025-08-02, high-risk "
        "from 2026-08-02 (postponements proposed by the 2025 Digital Omnibus: check)",
        "Reg. (EU) 2024/1689", (
            _r("Art. 9", "Risk management for high-risk systems", "C-RISK-ASSESSMENT", "C-RISK-BAND", when=_HR),
            _r("Art. 12", "Automatic logging of events", "C-LEDGER", when=_HR),
            _r("Art. 14", "Human oversight", "C-HUMAN-GOVERNANCE", "C-FOUNDER-ENVELOPE", when=_HR),
            _r("Art. 15", "Accuracy, robustness, cybersecurity", "C-GATE", "C-EGRESS", "C-DATA-NOT-COMMANDS", when=_HR),
            _r("Art. 50", "Transparency toward people interacting with AI", "C-AI-TRANSPARENCY",
               when=(T.AI_INTERACTS_WITH_PEOPLE,)),
            _r("Art. 73", "Reporting of serious incidents", "C-INCIDENT-REPORTING", when=_HR),
        ), url=_eli("reg", 2024, 1689)),
    Framework(
        "it-l-132-2025", "Legge 23 settembre 2025, n. 132 (disposizioni sull'intelligenza artificiale)", "IT",
        K.LAW, (D.AGENTIC_AI,), (T.ITALY,),
        "In force from 2025-10-10; implementing decrees pending: check",
        "L. 132/2025", (
            _r("principles", "Human oversight and decision of the person in charge", "C-HUMAN-GOVERNANCE"),
            _r("principles", "Transparency and information toward users", "C-AI-TRANSPARENCY",
               when=(T.AI_INTERACTS_WITH_PEOPLE,)),
            _r("art. 612-quater c.p.", "Unlawful spreading of AI-generated content (criminal)", "C-DATA-NOT-COMMANDS", "C-LEDGER"),
        ), url=_nir("legge", 2025, 132)),
    Framework(
        "coe-ai-convention", "Council of Europe Framework Convention on AI (CETS No. 225)", "international",
        K.LAW, (D.AGENTIC_AI,), (T.EU_MARKET,),
        "Opened for signature 2024-09-05; binding on parties after ratification: check status",
        "CETS No. 225", (
            _r("Art. 8", "Transparency and oversight", "C-LEDGER", "C-HUMAN-GOVERNANCE"),
            _r("Art. 9", "Accountability and responsibility", "C-ACCOUNTABLE-PERSON", "C-EVIDENCE"),
            _r("Art. 16", "Risk and impact management", "C-RISK-ASSESSMENT"),
        )),
    Framework(
        "iso-iec-42001", "ISO/IEC 42001:2023 AI management system", "international", K.STANDARD,
        (D.AGENTIC_AI, D.INDUSTRY), (T.ALWAYS,), "Published 2023; voluntary, certifiable",
        "ISO/IEC 42001:2023", (
            _r("6.1", "AI risk assessment and treatment", "C-RISK-ASSESSMENT", "C-RISK-BAND"),
            _r("8", "Operational control and records", "C-LEDGER", "C-EVIDENCE"),
            _r("9", "Performance evaluation", "C-EVIDENCE"),
        )),
    Framework(
        "nist-ai-rmf", "NIST AI Risk Management Framework 1.0", "US", K.GUIDANCE,
        (D.AGENTIC_AI,), (T.ALWAYS,), "Published 2023-01; voluntary",
        "NIST AI 100-1", (
            _r("GOVERN", "Accountability structures", "C-ACCOUNTABLE-PERSON", "C-HUMAN-GOVERNANCE"),
            _r("MAP", "Context and risk identification", "C-RISK-BAND"),
            _r("MEASURE", "Testing and evaluation", "C-EVIDENCE"),
            _r("MANAGE", "Response and recovery", "C-REVOKE", "C-INCIDENT-REPORTING"),
        ), url="https://www.nist.gov/itl/ai-risk-management-framework"),
    Framework(
        "oecd-ai", "OECD Recommendation of the Council on AI", "international", K.GUIDANCE,
        (D.AGENTIC_AI,), (T.ALWAYS,), "Adopted 2019, revised 2024; non-binding",
        "OECD/LEGAL/0449", (
            _r("1.3", "Transparency and explainability", "C-AI-TRANSPARENCY", "C-LEDGER"),
            _r("1.4", "Robustness, security and safety", "C-GATE", "C-REVOKE"),
            _r("1.5", "Accountability", "C-ACCOUNTABLE-PERSON", "C-LEDGER"),
        )),
    # ---------------------------------------------------------------- DLT, crypto-assets, tokenisation
    Framework(
        "eu-mica", "Markets in Crypto-Assets Regulation, Reg. (EU) 2023/1114", "EU", K.LAW,
        (D.DLT, D.TOKENISATION),
        (T.CRYPTO_ASSET_ISSUANCE, T.CRYPTO_ASSET_SERVICE, T.STABLECOIN_PAYMENT, T.INTERNAL_CREDITS),
        "Fully applicable from 2024-12-30; national transitional periods for service providers up to 2026-07-01",
        "Reg. (EU) 2023/1114", (
            _r("Titles II-IV", "White paper for crypto-assets, ARTs and EMTs", "C-TOKEN-DISCLOSURE", "C-ACCOUNTABLE-PERSON",
               when=(T.CRYPTO_ASSET_ISSUANCE, T.STABLECOIN_PAYMENT)),
            _r("Title V", "Authorisation of crypto-asset service providers", "C-AUTHORISATION",
               when=(T.CRYPTO_ASSET_SERVICE,)),
            _r("Art. 75", "Custody and segregation of clients' crypto-assets", "C-KEY-CUSTODY",
               when=(T.CRYPTO_ASSET_SERVICE,)),
            _r("Art. 4(3)", "Scope and exemptions for credits recorded on a DLT (free offers, existing services, "
               "limited networks): check whether internal credits stay outside", "C-CREDIT-SCOPE",
               when=(T.INTERNAL_CREDITS,)),
        ), url=_eli("reg", 2023, 1114)),
    Framework(
        "eu-psd2", "Payment Services Directive (EU) 2015/2366 (Italy: D.Lgs. 218/2017)", "EU", K.LAW,
        (D.PAYMENTS, D.TOKENISATION), (T.PAYMENT, T.INTERNAL_CREDITS),
        "In force; replacement by PSD3 and a Payment Services Regulation in progress: check",
        "Dir. (EU) 2015/2366", (
            _r("Art. 3(k)", "Limited-network exclusion: instruments usable only within a limited network or for a "
               "limited range of goods or services", "C-CREDIT-SCOPE", when=(T.INTERNAL_CREDITS,)),
            _r("Art. 37(2)", "Notification to the authority when limited-network transactions exceed the threshold",
               "C-CREDIT-SCOPE", "C-LEDGER", when=(T.INTERNAL_CREDITS,)),
            _r("Title II", "Authorisation of payment service providers", "C-AUTHORISATION", when=(T.PAYMENT,)),
            _r("Art. 97", "Strong customer authentication", "C-ACCOUNTABLE-PERSON", "C-KEY-CUSTODY", when=(T.PAYMENT,)),
        ), url=_eli("dir", 2015, 2366)),
    Framework(
        "eu-emd2", "Electronic Money Directive 2009/110/EC", "EU", K.LAW,
        (D.PAYMENTS, D.TOKENISATION), (T.PAYMENT, T.INTERNAL_CREDITS),
        "In force; to be merged into the PSD3 framework: check", "Dir. 2009/110/EC", (
            _r("Art. 2(2)", "E-money is monetary value issued on receipt of funds and accepted by third parties: "
               "credits issued without funds and not accepted outside the issuer stay outside", "C-CREDIT-SCOPE",
               when=(T.INTERNAL_CREDITS,)),
            _r("Title II", "Authorisation of electronic money institutions", "C-AUTHORISATION", when=(T.PAYMENT,)),
        ), url=_eli("dir", 2009, 110)),
    Framework(
        "it-dlgs-129-2024", "D.Lgs. 5 settembre 2024, n. 129 (adeguamento a MiCA)", "IT", K.LAW,
        (D.DLT, D.TOKENISATION), (T.CRYPTO_ASSET_ISSUANCE, T.CRYPTO_ASSET_SERVICE),
        "In force; CONSOB and Banca d'Italia are competent authorities: check", "D.Lgs. 129/2024", (
            _r("authorities", "Authorisation and supervision in Italy", "C-AUTHORISATION"),
        ), url=_nir("decreto.legislativo", 2024, 129)),
    Framework(
        "eu-dlt-pilot", "DLT Pilot Regime, Reg. (EU) 2022/858", "EU", K.LAW,
        (D.DLT, D.TOKENISATION), (T.TOKENISED_FINANCIAL_INSTRUMENT,),
        "Applies from 2023-03-23; review of scope under way: check", "Reg. (EU) 2022/858", (
            _r("Arts. 8-10", "Only authorised DLT market infrastructures trade and settle", "C-AUTHORISATION"),
            _r("Art. 7", "Business plan, IT and cyber arrangements, safekeeping", "C-ICT-RISK", "C-KEY-CUSTODY"),
        ), url=_eli("reg", 2022, 858)),
    Framework(
        "it-dl-25-2023", "D.L. 17 marzo 2023, n. 25 (Decreto Fintech, strumenti finanziari digitali)", "IT",
        K.LAW, (D.DLT, D.TOKENISATION), (T.TOKENISED_FINANCIAL_INSTRUMENT,),
        "Converted by L. 52/2023; register managers supervised by CONSOB", "D.L. 25/2023", (
            _r("register", "Issuance and circulation only on a registered DLT register", "C-AUTHORISATION"),
        ), url=_nir("decreto.legge", 2023, 25)),
    Framework(
        "eu-transfer-of-funds", "Transfer of Funds Regulation, Reg. (EU) 2023/1113", "EU", K.LAW,
        (D.DLT, D.TOKENISATION), (T.CRYPTO_TRANSFER,),
        "Applies from 2024-12-30 (travel rule for crypto-asset transfers)", "Reg. (EU) 2023/1113", (
            _r("Arts. 14-16", "Originator and beneficiary information travels with each transfer", "C-TRAVEL-RULE", "C-ACCOUNTABLE-PERSON"),
        ), url=_eli("reg", 2023, 1113)),
    Framework(
        "eu-amlr", "Anti-Money Laundering Regulation, Reg. (EU) 2024/1624", "EU", K.LAW,
        (D.DLT, D.TOKENISATION), (T.CRYPTO_ASSET_SERVICE, T.CRYPTO_TRANSFER, T.PAYMENT),
        "Applies from 2027-07-10; bars anonymous crypto-asset accounts", "Reg. (EU) 2024/1624", (
            _r("CDD", "Customer due diligence; no anonymous accounts", "C-ACCOUNTABLE-PERSON", "C-AML-SCREENING"),
        ), url=_eli("reg", 2024, 1624)),
    Framework(
        "fatf-r15", "FATF Recommendation 15 and guidance on virtual assets", "international", K.GUIDANCE,
        (D.DLT, D.TOKENISATION), (T.CRYPTO_ASSET_SERVICE, T.CRYPTO_TRANSFER),
        "Standard for national AML laws; updated guidance 2021 and later", "FATF R.15, INR.15", (
            _r("INR.15", "Licensing of providers; travel rule", "C-AUTHORISATION", "C-TRAVEL-RULE"),
        )),
    Framework(
        "eu-dora", "Digital Operational Resilience Act, Reg. (EU) 2022/2554", "EU", K.LAW,
        (D.DLT, D.CYBER), (T.FINANCIAL_ENTITY,), "Applies from 2025-01-17", "Reg. (EU) 2022/2554", (
            _r("Ch. II", "ICT risk management framework", "C-ICT-RISK", "C-ISMS"),
            _r("Ch. III", "ICT incident reporting", "C-INCIDENT-REPORTING"),
        ), url=_eli("reg", 2022, 2554)),
    Framework(
        "us-genius-act", "GENIUS Act (payment stablecoins)", "US", K.LAW,
        (D.DLT, D.TOKENISATION), (T.STABLECOIN_PAYMENT,),
        "Signed 2025-07-18; effective after implementing rules: check whether US_NEXUS applies",
        "S.1582, 119th Congress", (
            _r("issuers", "Only permitted issuers; reserves and disclosure", "C-AUTHORISATION", "C-TOKEN-DISCLOSURE"),
            _r("AML", "Issuers subject to Bank Secrecy Act duties", "C-AML-SCREENING"),
        ), url="https://www.congress.gov/bill/119th-congress/senate-bill/1582"),
    Framework(
        "eu-data-act", "Data Act, Reg. (EU) 2023/2854", "EU", K.LAW,
        (D.DATA, D.IOT, D.DLT), (T.SMART_CONTRACT_DATA_SHARING,),
        "Applicable from 2025-09-12; art. 36 on smart contracts executing data-sharing agreements",
        "Reg. (EU) 2023/2854", (
            _r("Art. 36(1)(a)", "Robustness and access control", "C-SC-ACCESS-CONTROL", "C-SC-AUDIT"),
            _r("Art. 36(1)(b)", "Safe termination and interruption", "C-SC-TERMINATION", "C-REVOKE"),
            _r("Art. 36(1)(c)", "Data archiving and continuity", "C-SC-ARCHIVING", "C-LEDGER"),
            _r("Art. 36(1)(d)", "Access control and confidentiality", "C-SC-ACCESS-CONTROL"),
            _r("Art. 36(1)(e)", "Consistency with the agreement it executes", "C-SC-AUDIT", "C-EVIDENCE"),
        ), url=_eli("reg", 2023, 2854)),
    Framework(
        "eu-eidas2", "European Digital Identity Framework, Reg. (EU) 2024/1183", "EU", K.LAW,
        (D.DLT, D.AGENTIC_AI), (T.TRUST_SERVICE,),
        "In force from 2024-05-20; qualified electronic ledgers as a trust service; wallets due 2026: check",
        "Reg. (EU) 2024/1183", (
            _r("Arts. 45k-45l", "Electronic ledgers: integrity, ordering, time", "C-LEDGER", "C-DLT-ANCHOR"),
            _r("Ch. III", "Trust service provider duties", "C-AUTHORISATION", "C-ISMS"),
        ), url=_eli("reg", 2024, 1183)),
    Framework(
        "iso-tc307", "ISO/TC 307 blockchain and DLT standards (ISO 22739, ISO 23257)", "international",
        K.STANDARD, (D.DLT,), (T.DLT_READ, T.DLT_WRITE, T.SMART_CONTRACT_EXECUTION),
        "Published series; voluntary", "ISO 22739, ISO 23257", (
            _r("23257", "Reference architecture: roles and trust boundaries", "C-GATE", "C-IDENTITY"),
        )),
    Framework(
        "w3c-vc-did", "W3C Verifiable Credentials 2.0 and DID 1.0", "international", K.STANDARD,
        (D.DLT, D.AGENTIC_AI), (T.TRUST_SERVICE, T.ATTESTATION_INTAKE, T.AUTONOMOUS_AGENT_TRANSACTION),
        "W3C Recommendations; voluntary", "W3C VC Data Model 2.0; DID Core 1.0", (
            _r("VC", "Verifiable attestations of identity and claims", "C-ATTESTATION-REGISTRY", "C-IDENTITY"),
        ), url="https://www.w3.org/TR/vc-data-model-2.0/"),
    Framework(
        "erc-8004", "ERC-8004 Trustless Agents (identity, reputation, validation)", "open protocol",
        K.PROTOCOL, (D.AGENTIC_AI, D.DLT), (T.AUTONOMOUS_AGENT_TRANSACTION, T.ATTESTATION_INTAKE),
        "Ethereum standards draft: check status", "EIP-8004", (
            _r("registries", "On-chain identity, reputation and validation for agents", "C-ATTESTATION-REGISTRY", "C-IDENTITY"),
        ), url="https://eips.ethereum.org/EIPS/eip-8004"),
    Framework(
        "x402", "x402 HTTP payments protocol", "open protocol", K.PROTOCOL,
        (D.AGENTIC_AI, D.TOKENISATION), (T.AUTONOMOUS_AGENT_TRANSACTION, T.STABLECOIN_PAYMENT),
        "Industry protocol; voluntary", "x402", (
            _r("payment", "Per-request stablecoin payment by agents", "C-SPEND-LIMITS", "C-KEY-CUSTODY", "C-ACCOUNTABLE-PERSON"),
        ), url="https://www.x402.org"),
    Framework(
        "ap2", "Agent Payments Protocol (AP2): signed mandates for agent purchases", "open protocol",
        K.PROTOCOL, (D.AGENTIC_AI, D.TOKENISATION), (T.AUTONOMOUS_AGENT_TRANSACTION, T.PAYMENT),
        "Industry protocol; voluntary", "AP2", (
            _r("mandates", "User-signed intent and cart mandates bound each purchase", "C-SPEND-LIMITS", "C-ACCOUNTABLE-PERSON", "C-LEDGER"),
        )),
    # ---------------------------------------------------------------- data, open data, smart city
    Framework(
        "eu-gdpr", "General Data Protection Regulation, Reg. (EU) 2016/679", "EU", K.LAW,
        (D.DATA, D.IOT, D.SMART_CITY), (T.PERSONAL_DATA,), "Applies from 2018-05-25", "Reg. (EU) 2016/679", (
            _r("Art. 6", "Legal basis for processing", "C-GDPR-BASIS", "C-PD-FLAG"),
            _r("Art. 5(1)(c)", "Data minimisation", "C-PD-FLAG"),
            _r("Art. 35", "Impact assessment for high-risk processing", "C-DPIA"),
            _r("Art. 33", "Breach notification", "C-INCIDENT-REPORTING"),
        ), url=_eli("reg", 2016, 679)),
    Framework(
        "eu-open-data", "Open Data Directive (EU) 2019/1024 and High-Value Datasets, Impl. Reg. (EU) 2023/138",
        "EU", K.LAW, (D.DATA, D.SMART_CITY), (T.PUBLIC_SECTOR_DATA,),
        "High-value datasets available from 2024-06-09", "Dir. (EU) 2019/1024; Reg. (EU) 2023/138", (
            _r("licences", "Reuse under the stated licence and conditions", "C-LICENCE", "C-LEGIT"),
        ), url=_eli("dir", 2019, 1024)),
    Framework(
        "eu-dga", "Data Governance Act, Reg. (EU) 2022/868", "EU", K.LAW, (D.DATA,), (T.DATA_INTERMEDIATION,),
        "Applies from 2023-09-24", "Reg. (EU) 2022/868", (
            _r("Ch. III", "Notification and neutrality of data intermediation services", "C-AUTHORISATION", "C-LEDGER"),
        ), url=_eli("reg", 2022, 868)),
    Framework(
        "eu-interoperable-europe", "Interoperable Europe Act, Reg. (EU) 2024/903", "EU", K.LAW,
        (D.SMART_CITY, D.DATA), (T.PUBLIC_BODY,),
        "Applies from 2024-07-12; binds public bodies, relevant to partners", "Reg. (EU) 2024/903", (
            _r("assessments", "Interoperability assessments of trans-European services", "C-RISK-ASSESSMENT"),
        ), url=_eli("reg", 2024, 903)),
    Framework(
        "w3c-wot", "W3C Web of Things Thing Description 1.1", "international", K.STANDARD,
        (D.IOT, D.SMART_CITY), (T.PUBLIC_SECTOR_DATA, T.DLT_READ), "W3C Recommendation 2023; voluntary",
        "W3C WoT TD 1.1", (
            _r("TD", "Machine-readable description of things and their security schemes", "C-LEGIT", "C-NO-DEFAULT-CREDENTIALS"),
        ), url="https://www.w3.org/TR/wot-thing-description11/"),
    # ---------------------------------------------------------------- cyber, IoT, products
    Framework(
        "eu-cra", "Cyber Resilience Act, Reg. (EU) 2024/2847", "EU", K.LAW,
        (D.CYBER, D.IOT, D.INDUSTRY), (T.PRODUCT_DIGITAL_ELEMENTS,),
        "Reporting duties from 2026-09-11, main obligations from 2027-12-11; lighter rules for open-source stewards",
        "Reg. (EU) 2024/2847", (
            _r("Annex I part I", "Secure by default; no known exploitable vulnerabilities", "C-NO-DEFAULT-CREDENTIALS", "C-EGRESS"),
            _r("Annex I part II", "Vulnerability handling and SBOM", "C-SBOM"),
            _r("Art. 14", "Reporting of exploited vulnerabilities and incidents", "C-INCIDENT-REPORTING"),
        ), url=_eli("reg", 2024, 2847)),
    Framework(
        "eu-nis2", "NIS2 Directive (EU) 2022/2555 (Italy: D.Lgs. 138/2024)", "EU", K.LAW,
        (D.CYBER, D.SMART_CITY, D.INDUSTRY), (T.ESSENTIAL_ENTITY,),
        "Transposition due 2024-10-17; likely out of scope for research use", "Dir. (EU) 2022/2555", (
            _r("Art. 21", "Cybersecurity risk-management measures", "C-ISMS", "C-RISK-ASSESSMENT"),
            _r("Art. 23", "Incident reporting", "C-INCIDENT-REPORTING"),
        ), url=_eli("dir", 2022, 2555)),
    Framework(
        "eu-red-cyber", "Radio Equipment Directive delegated act, Reg. (EU) 2022/30 (EN 18031)", "EU", K.LAW,
        (D.IOT, D.CYBER), (T.RADIO_EQUIPMENT,), "Applies from 2025-08-01", "Del. Reg. (EU) 2022/30", (
            _r("Art. 3(3)(d)(e)(f)", "Network protection, personal data, fraud", "C-NO-DEFAULT-CREDENTIALS", "C-CONFORMITY"),
        ), url="http://data.europa.eu/eli/reg_del/2022/30/oj"),
    Framework(
        "etsi-en-303-645", "ETSI EN 303 645 consumer IoT security", "international", K.STANDARD,
        (D.IOT, D.CYBER), (T.CONSUMER_IOT,), "Published standard; basis for EN 18031", "ETSI EN 303 645", (
            _r("5.1", "No universal default passwords", "C-NO-DEFAULT-CREDENTIALS"),
            _r("5.3", "Keep software updated", "C-SBOM"),
            _r("5.5", "Communicate securely", "C-EGRESS"),
        )),
    Framework(
        "iso-iec-27001", "ISO/IEC 27001:2022 information security management", "international", K.STANDARD,
        (D.CYBER,), (T.ALWAYS,), "Frame for the whole programme (§9)", "ISO/IEC 27001:2022", (
            _r("A.5.9", "Inventory of assets", "C-ISMS"),
            _r("A.5.15", "Access control", "C-GATE"),
            _r("A.8.15", "Logging", "C-LEDGER"),
        )),
    # ---------------------------------------------------------------- robotics, industry 4.0/5.0
    Framework(
        "iec-62443", "IEC 62443 industrial automation and control systems security", "international",
        K.STANDARD, (D.INDUSTRY, D.CYBER, D.ROBOTICS), (T.INDUSTRIAL_OT,), "Published series",
        "IEC 62443", (
            _r("3-2", "Zones and conduits", "C-ZONES-CONDUITS", "C-GATE"),
            _r("3-3", "System security requirements and levels", "C-RISK-BAND", "C-ISMS"),
        )),
    Framework(
        "eu-machinery", "Machinery Regulation, Reg. (EU) 2023/1230", "EU", K.LAW,
        (D.ROBOTICS, D.INDUSTRY), (T.MACHINERY,),
        "Applies from 2027-01-20; covers machinery with self-evolving behaviour", "Reg. (EU) 2023/1230", (
            _r("Annex III 1.1.9", "Protection against corruption, incl. remote", "C-GATE", "C-EGRESS"),
            _r("Annex III 1.2.1", "Safety and reliability of control systems", "C-SAFETY-FUNCTIONS", "C-INTERLOCKS"),
            _r("conformity", "Conformity assessment and CE marking", "C-CONFORMITY"),
        ), url=_eli("reg", 2023, 1230)),
    Framework(
        "iso-10218", "ISO 10218-1/-2:2025 industrial robot safety (with ISO/TS 15066 for collaboration)",
        "international", K.STANDARD, (D.ROBOTICS, D.INDUSTRY), (T.ACTUATION, T.MACHINERY),
        "Published 2025; harmonised status under the Machinery Regulation: check", "ISO 10218:2025", (
            _r("safety", "Safety functions, limits, protective stops", "C-SAFETY-FUNCTIONS", "C-INTERLOCKS"),
        )),
    Framework(
        "eu-product-liability", "Product Liability Directive (EU) 2024/2853", "EU", K.LAW,
        (D.ROBOTICS, D.INDUSTRY, D.AGENTIC_AI), (T.PRODUCT_DIGITAL_ELEMENTS, T.MACHINERY),
        "Applies to products placed on the market from 2026-12-09; software is a product",
        "Dir. (EU) 2024/2853", (
            _r("liability", "Liability for defective software and its updates", "C-ACCOUNTABLE-PERSON", "C-SBOM", "C-LEDGER"),
        ), url=_eli("dir", 2024, 2853)),
    Framework(
        "industry-5-0", "European Commission, Industry 5.0 (human-centric, sustainable, resilient)", "EU",
        K.GUIDANCE, (D.INDUSTRY, D.ROBOTICS), (T.INDUSTRIAL_OT, T.ACTUATION), "Policy orientation, 2021; non-binding",
        "EC, Industry 5.0 (2021)", (
            _r("human-centric", "Human oversight of automated production", "C-HUMAN-GOVERNANCE", "C-FOUNDER-ENVELOPE"),
            _r("resilient", "Reversibility and recovery", "C-REVOKE", "C-ROLLBACK"),
        )),
    Framework(
        "iec-63278-aas", "Asset Administration Shell (IEC 63278; IDTA specifications)", "international",
        K.STANDARD, (D.INDUSTRY, D.TOKENISATION), (T.INDUSTRIAL_OT, T.TOKENISED_FINANCIAL_INSTRUMENT),
        "Standard in progress and industry specifications: check", "IEC 63278", (
            _r("identity", "Unique identity and provenance of industrial assets", "C-IDENTITY", "C-LEDGER"),
        )),
    # ---------------------------------------------------------------- criminal law
    Framework(
        "it-cp-615ter", "Codice penale art. 615-ter (accesso abusivo a sistema informatico)", "IT", K.LAW,
        (D.CRIMINAL, D.CYBER, D.IOT), (T.ALWAYS,), "In force", "art. 615-ter c.p.", (
            _r("615-ter", "No access to systems without authorisation", "C-LEGIT", "C-EGRESS", "C-NO-DEFAULT-CREDENTIALS"),
        ), url="https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:regio.decreto:1930-10-19;1398~art615ter"),
    Framework(
        "coe-budapest", "Council of Europe Convention on Cybercrime (ETS No. 185)", "international", K.LAW,
        (D.CRIMINAL, D.CYBER), (T.ALWAYS,), "In force; Italy is a party", "ETS No. 185", (
            _r("Art. 2", "Illegal access", "C-LEGIT", "C-EGRESS"),
        )),
)


# --------------------------------------------------------------------------------------- bands

# Facts that make a use B3 by the letter of §19.3: physical actuation, safety-relevant settings,
# irreversible effects. A public-ledger write and any movement of value are irreversible.
B3_TRIGGERS = frozenset({
    T.ACTUATION, T.SAFETY_RELEVANT, T.MACHINERY, T.DLT_WRITE, T.SMART_CONTRACT_EXECUTION,
    T.CRYPTO_TRANSFER, T.STABLECOIN_PAYMENT, T.PAYMENT, T.AUTONOMOUS_AGENT_TRANSACTION,
    T.CRYPTO_ASSET_ISSUANCE, T.CRYPTO_ASSET_SERVICE, T.TOKENISED_FINANCIAL_INSTRUMENT,
})
B2_TRIGGERS = frozenset({T.PERSONAL_DATA, T.DATA_INTERMEDIATION, T.SMART_CONTRACT_DATA_SHARING, T.TRUST_SERVICE,
                         T.ATTESTATION_INTAKE})

BAND_CONTROLS: Dict[Band, Tuple[str, ...]] = {
    Band.B1: (),
    Band.B2: ("C-RISK-BAND", "C-RISK-ASSESSMENT"),
    Band.B3: ("C-RISK-BAND", "C-RISK-ASSESSMENT", "C-FOUNDER-ENVELOPE", "C-COMPENSATION"),
}
PHYSICAL = frozenset({T.ACTUATION, T.SAFETY_RELEVANT, T.MACHINERY, T.INDUSTRIAL_OT})
# SIK's own rule for movements of value (§20.4), whatever any framework says: an accountable person,
# keys apart from the root key, and per-agent spending caps.
ECONOMIC = frozenset({T.PAYMENT, T.CRYPTO_TRANSFER, T.STABLECOIN_PAYMENT, T.AUTONOMOUS_AGENT_TRANSACTION,
                      T.CRYPTO_ASSET_ISSUANCE, T.CRYPTO_ASSET_SERVICE, T.TOKENISED_FINANCIAL_INSTRUMENT})
ECONOMIC_CONTROLS = ("C-ACCOUNTABLE-PERSON", "C-KEY-CUSTODY", "C-SPEND-LIMITS")
_BAND_ORDER = {Band.B1: 1, Band.B2: 2, Band.B3: 3}


def derived_band(facts: Iterable[Trigger]) -> Band:
    facts = set(facts)
    if facts & B3_TRIGGERS:
        return Band.B3
    if facts & B2_TRIGGERS:
        return Band.B2
    return Band.B1


# --------------------------------------------------------------------------------------- deployment

@dataclass(frozen=True)
class Deployment:
    """A planned use. Declared band can raise, never lower, the band its facts imply."""

    use_id: str
    function: Function
    depth: int
    triggers: FrozenSet[Trigger] = frozenset()
    band: Optional[Band] = None
    research_only: bool = True

    def facts(self) -> FrozenSet[Trigger]:
        return frozenset(self.triggers) | {T.ALWAYS}

    def effective_band(self) -> Band:
        b = derived_band(self.facts())
        if self.band is not None and _BAND_ORDER[self.band] > _BAND_ORDER[b]:
            return self.band
        return b

    def canonical(self) -> Dict[str, Any]:
        return {
            "use_id": self.use_id, "function": self.function.value, "depth": self.depth,
            "triggers": sorted(t.value for t in self.facts()),
            "declared_band": self.band.value if self.band else None,
            "effective_band": self.effective_band().value, "research_only": self.research_only,
        }


def register_canonical(register: Sequence[Framework] = REGISTER,
                       controls: Mapping[str, Control] = CONTROLS) -> Dict[str, Any]:
    return {
        "version": REGISTER_VERSION,
        "frameworks": [f.canonical() for f in sorted(register, key=lambda f: f.framework_id)],
        "controls": {cid: {"title": c.title, "sik_ref": c.sik_ref, "status": c.status.value}
                     for cid, c in sorted(controls.items())},
    }


def register_sha256(register: Sequence[Framework] = REGISTER, controls: Mapping[str, Control] = CONTROLS) -> str:
    return sha256_canonical(register_canonical(register, controls))


def check_register(register: Sequence[Framework] = REGISTER, controls: Mapping[str, Control] = CONTROLS) -> List[str]:
    """Integrity problems of a register. Empty list means it is well formed."""
    out: List[str] = []
    ids = [f.framework_id for f in register]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(f"duplicate framework id {dup}")
    for f in register:
        if not f.requirements:
            out.append(f"{f.framework_id}: no requirements")
        if not f.triggers:
            out.append(f"{f.framework_id}: no triggers")
        if not f.citation:
            out.append(f"{f.framework_id}: no citation")
        if f.url is not None and not f.url.startswith(("https://", "http://data.europa.eu/eli/")):
            out.append(f"{f.framework_id}: url must be https or an EU ELI")
        for r in f.requirements:
            if not r.controls:
                out.append(f"{f.framework_id} {r.ref}: no controls")
            for c in r.controls:
                if c not in controls:
                    out.append(f"{f.framework_id} {r.ref}: unknown control {c}")
    for band, cs in BAND_CONTROLS.items():
        for c in cs:
            if c not in controls:
                out.append(f"band {band.value}: unknown control {c}")
    return out


# --------------------------------------------------------------------------------------- assessment

def required_controls(deployment: Deployment, register: Sequence[Framework] = REGISTER) -> Dict[str, List[str]]:
    """control id -> sorted list of sources that require it (framework refs and the band)."""
    facts = deployment.facts()
    req: Dict[str, Set[str]] = {}
    for f in register:
        if f.applies(facts):
            for r in f.requirements:
                if not r.applies(facts):
                    continue
                for c in r.controls:
                    req.setdefault(c, set()).add(f"{f.framework_id} {r.ref}")
    band = deployment.effective_band()
    for c in BAND_CONTROLS[band]:
        req.setdefault(c, set()).add(f"band {band.value}")
    if band == Band.B3 and facts & PHYSICAL:
        req.setdefault("C-INTERLOCKS", set()).add("band B3 (physical)")
    if facts & ECONOMIC:
        for c in ECONOMIC_CONTROLS:
            req.setdefault(c, set()).add("band B3 (economic)")
    return {c: sorted(s) for c, s in sorted(req.items())}


def assess(deployment: Deployment, register: Sequence[Framework] = REGISTER,
           controls: Mapping[str, Control] = CONTROLS, profile: Any = None) -> Dict[str, Any]:
    """What a planned use needs and what blocks it. Reads only; returns a hashable record.

    Blocking: a control required by a binding framework or by the band that is not implemented; a
    binding framework not verified by the founder, unless the use is research only; a function depth
    above the profile cap; band B3 while the profile caps efferent at d0 (§19.3).
    Advisory: controls that only voluntary standards, guidance or protocols ask for.
    """
    facts = deployment.facts()
    applicable = sorted((f for f in register if f.applies(facts)), key=lambda f: f.framework_id)
    binding_sources = {f.framework_id for f in applicable if f.binding}
    req = required_controls(deployment, register)

    blocking: List[Dict[str, Any]] = []
    advisory: List[Dict[str, Any]] = []
    for cid, sources in req.items():
        status = controls[cid].status
        if status == ControlStatus.IMPLEMENTED:
            continue
        item = {"control": cid, "status": status.value, "required_by": sources}
        binding = any(s.split(" ", 1)[0] in binding_sources or s.startswith("band ") for s in sources)
        (blocking if binding else advisory).append(item)

    unverified = [f.framework_id for f in applicable if f.binding and f.verified_on is None]
    if unverified and not deployment.research_only:
        blocking.append({"control": "source-check", "status": "missing", "required_by": unverified})

    caps: List[str] = []
    if profile is not None:
        limits = profile.body_schema.get(deployment.function.value, {"max_depth": -1})
        if deployment.depth > limits.get("max_depth", -1):
            caps.append(f"{deployment.function.value} depth {deployment.depth} above profile cap "
                        f"{limits.get('max_depth', -1)} ({profile.profile_id}): needs a new root profile")
        eff = profile.body_schema.get(Function.EFFERENT.value, {"max_depth": -1}).get("max_depth", -1)
        if deployment.effective_band() == Band.B3 and eff < 1:
            caps.append(f"band B3 unreachable while {profile.profile_id} caps efferent at d{eff} (§19.3)")
    for c in caps:
        blocking.append({"control": "profile-cap", "status": "missing", "required_by": [c]})

    out = {
        "kind": "alignment_assessment",
        "deployment": deployment.canonical(),
        "register_version": REGISTER_VERSION,
        "register_sha256": register_sha256(register, controls),
        "profile": {"profile_id": profile.profile_id, "profile_sha256": profile.sha256()} if profile is not None else None,
        "applicable": [{"framework_id": f.framework_id, "binding": f.binding, "verified_on": f.verified_on}
                       for f in applicable],
        "required_controls": {cid: {"status": controls[cid].status.value, "required_by": s} for cid, s in req.items()},
        "blocking": blocking,
        "advisory": advisory,
        "unverified_binding": unverified,
        "ready": not blocking,
    }
    out["assessment_sha256"] = sha256_canonical(out)
    return out


def record(kernel: Any, assessment: Mapping[str, Any], now: int) -> Dict[str, Any]:
    """Write an assessment to the ledger as a note. It grants nothing and changes no kernel state."""
    return kernel.note("alignment_assessment", {
        "use_id": assessment["deployment"]["use_id"],
        "assessment_sha256": assessment["assessment_sha256"],
        "register_sha256": assessment["register_sha256"],
        "ready": assessment["ready"],
        "blocking": sorted(b["control"] for b in assessment["blocking"]),
    }, now)


# --------------------------------------------------------------------------------------- harmonisation

def crosswalk(register: Sequence[Framework] = REGISTER, controls: Mapping[str, Control] = CONTROLS) -> Dict[str, Dict[str, Any]]:
    """For each control: which frameworks, jurisdictions and domains ask for it."""
    cw: Dict[str, Dict[str, Set[str]]] = {}
    for f in register:
        for r in f.requirements:
            for c in r.controls:
                e = cw.setdefault(c, {"frameworks": set(), "jurisdictions": set(), "domains": set(), "binding": set()})
                e["frameworks"].add(f.framework_id)
                e["jurisdictions"].add(f.jurisdiction)
                e["domains"].update(d.value for d in f.domains)
                if f.binding:
                    e["binding"].add(f.framework_id)
    return {c: {"status": controls[c].status.value, "title": controls[c].title,
                **{k: sorted(v) for k, v in e.items()}} for c, e in sorted(cw.items())}


def harmonised_baseline(register: Sequence[Framework] = REGISTER, controls: Mapping[str, Control] = CONTROLS,
                        min_frameworks: int = 3, min_jurisdictions: int = 2, min_domains: int = 2) -> List[Dict[str, Any]]:
    """Controls that several regimes ask for alike: the common ground governments, standard bodies and
    industry already share. Ordered by how many frameworks require them."""
    rows = []
    for c, e in crosswalk(register, controls).items():
        if (len(e["frameworks"]) >= min_frameworks and len(e["jurisdictions"]) >= min_jurisdictions
                and len(e["domains"]) >= min_domains):
            rows.append({"control": c, "title": e["title"], "status": e["status"],
                         "frameworks": len(e["frameworks"]), "jurisdictions": e["jurisdictions"],
                         "domains": e["domains"]})
    return sorted(rows, key=lambda r: (-r["frameworks"], r["control"]))


def diff_registers(old: Mapping[str, Any], new: Mapping[str, Any]) -> Dict[str, List[str]]:
    """Changes between two `register_canonical` records, for review of a register pull request."""
    of = {f["framework_id"]: f for f in old["frameworks"]}
    nf = {f["framework_id"]: f for f in new["frameworks"]}
    changed = sorted(i for i in set(of) & set(nf) if of[i] != nf[i])
    status_changed = sorted(c for c in set(old["controls"]) & set(new["controls"])
                            if old["controls"][c]["status"] != new["controls"][c]["status"])
    return {"added": sorted(set(nf) - set(of)), "removed": sorted(set(of) - set(nf)),
            "changed": changed, "control_status_changed": status_changed}


# --------------------------------------------------------------------------------------- DLT stages

@dataclass(frozen=True)
class DLTStage:
    stage_id: str
    title: str
    deployment: Deployment
    needs_depth: Dict[str, int]
    decisions: Tuple[str, ...]
    note: str


DLT_STAGES: Tuple[DLTStage, ...] = (
    DLTStage(
        "S0", "Read public ledger data as a declared-open catalogue",
        Deployment("dlt-s0-read", Function.AFFERENT, 1, frozenset({T.DLT_READ, T.PUBLIC_SECTOR_DATA})),
        {"afferent": 1}, ("DLT-S0",),
        "Same path as every catalogue (§18): licence or terms verified, parser, founder adoption, new root "
        "profile with the catalogue. Helium and Streamr stay out until a data licence is found."),
    DLTStage(
        "S1", "Anchor ledger head hashes on a public DLT",
        Deployment("dlt-s1-anchor", Function.REGULATORY, 0, frozenset({T.DLT_WRITE})),
        {"regulatory": 0}, ("D1-anchor", "D12"),
        "Revises D1. Hash only: no value, no personal data. Lowest-risk route: aggregated timestamping "
        "(e.g. OpenTimestamps calendars), no wallet and no fee. By the letter of §19.3 a public-ledger write "
        "is irreversible, so B3; decision D12 proposes a hash-only carve-out to B2."),
    DLTStage(
        "S2", "Accept smart-contract or verifiable-credential attestations for P2",
        Deployment("dlt-s2-attest", Function.REGULATORY, 1, frozenset({T.DLT_READ, T.ATTESTATION_INTAKE})),
        {"regulatory": 1}, ("D2",),
        "Closes D2. The registry is read, not written: an accepted attestation raises provenance to P2 for "
        "the gate. Needs a root profile with regulatory depth 1."),
    DLTStage(
        "S3", "Tokenised goods and services, agent payments, smart-contract execution (q_speace_economy)",
        Deployment("dlt-s3-economy", Function.EFFERENT, 1, frozenset({
            T.DLT_WRITE, T.SMART_CONTRACT_EXECUTION, T.CRYPTO_TRANSFER, T.STABLECOIN_PAYMENT, T.PAYMENT,
            T.AUTONOMOUS_AGENT_TRANSACTION, T.ITALY, T.EU_MARKET}), research_only=False),
        {"efferent": 1, "regulatory": 2}, ("D2", "D13", "D14"),
        "Every economic act has an identified accountable person (D14), keys apart from the root key, "
        "spending caps, travel rule and AML screening, and a regulated intermediary where the act is a "
        "crypto-asset service. Not reachable before S1 and S2."),
)


@dataclass(frozen=True)
class FounderDecision:
    decision_id: str
    text: str
    date: str

    def body(self) -> Dict[str, Any]:
        return {"decision_id": self.decision_id, "text": self.text, "date": self.date}

    def signing_body(self, system_id: str) -> Dict[str, Any]:
        return envelope("founder_decision", system_id, self.decision_id, self.body())


def verified_decisions(root: Any, system_id: str,
                       signed: Iterable[Tuple[FounderDecision, str]]) -> FrozenSet[str]:
    """Decision ids whose founder signature verifies. A signature binds one decision and one system."""
    return frozenset(d.decision_id for d, sig in signed if verify_root(root, d.signing_body(system_id), sig))


def stage_readiness(stage: DLTStage, profile: Any, decisions: FrozenSet[str] = frozenset(),
                    register: Sequence[Framework] = REGISTER,
                    controls: Mapping[str, Control] = CONTROLS) -> Dict[str, Any]:
    """Everything a DLT stage still needs. Advisory: the gate stays the only path (SIK-I1)."""
    blockers: List[str] = []
    for fn, depth in sorted(stage.needs_depth.items()):
        cap = profile.body_schema.get(fn, {"max_depth": -1}).get("max_depth", -1)
        if cap < depth:
            blockers.append(f"profile {profile.profile_id}: {fn} capped at d{cap}, stage needs d{depth}")
    for d in stage.decisions:
        if d not in decisions:
            blockers.append(f"founder decision {d} not recorded")
    a = assess(stage.deployment, register, controls, profile)
    blockers += [f"{b['control']} ({b['status']}): {', '.join(b['required_by'])}" for b in a["blocking"]]
    return {"stage": stage.stage_id, "title": stage.title, "band": a["deployment"]["effective_band"],
            "ready": not blockers, "blockers": blockers, "assessment_sha256": a["assessment_sha256"]}


def with_control_status(controls: Mapping[str, Control], **status: ControlStatus) -> Dict[str, Control]:
    """Copy of a control table with some statuses changed (for planning and tests)."""
    out = dict(controls)
    for cid, s in status.items():
        key = cid.replace("_", "-")
        out[key] = replace(out[key], status=s)
    return out
