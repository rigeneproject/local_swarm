import json
import unittest
from dataclasses import asdict, replace
from pathlib import Path

from sik.canonical import sha256_canonical
from sik.crypto import HAVE_ED25519, Ed25519Root, ed25519_keypair, ed25519_sign
from sik.profile import SPEACE_CELL_V0_4
from sik.regulatory_register import REGISTER_VERSION
from spece_macro import Epigenome, GenomeManifest
from spece_macro.phase1 import (
    LoadedBindings, Revocations, SignedEpigenome, SignedGenomeManifest,
    load_objective_json, load_signed_epigenome_json, load_signed_manifest_json,
    verify_signed_epigenome, verify_signed_manifest,
)

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(HAVE_ED25519, "cryptography not installed")
class Phase1Tests(unittest.TestCase):
    def setUp(self):
        self.private, public = ed25519_keypair()
        self.root = Ed25519Root(public)
        self.profile = SPEACE_CELL_V0_4
        self.self_record = self.profile.self_record()
        self.bindings = LoadedBindings.from_loaded(
            charter_path=ROOT / "docs/charter.md", self_record=self.self_record,
            profile=self.profile, objective_library_version="0.1.0")
        self.manifest = GenomeManifest(
            manifest_id="genome-1", version="0.1.0",
            charter_sha256=self.bindings.charter_sha256,
            self_sha256=self.bindings.self_sha256,
            policy_sha256=self.bindings.policy_sha256,
            root_profile=self.profile.profile_id,
            regulatory_register_version=REGISTER_VERSION,
            objective_library_version="0.1.0", issued_at=100, expires_at=200,
            signer_id="founder-key-1", signature_ref="ed25519")
        unsigned = SignedGenomeManifest(self.manifest, "founder-key-1", "")
        self.signed_manifest = replace(
            unsigned, signature=ed25519_sign(self.private, unsigned.signing_body()))

    def test_signed_manifest_verifies_bindings_but_never_authorises(self):
        result = verify_signed_manifest(
            self.signed_manifest, root=self.root, expected_key_id="founder-key-1",
            bindings=self.bindings, now=150)
        self.assertTrue(result.ok, result.issues)
        self.assertFalse(result.authorises_execution)

    def test_manifest_mismatch_revocation_expiry_and_tamper_fail_closed(self):
        bad_bindings = replace(self.bindings, policy_sha256="a" * 64)
        self.assertFalse(verify_signed_manifest(
            self.signed_manifest, root=self.root, expected_key_id="founder-key-1",
            bindings=bad_bindings, now=150).ok)
        self.assertFalse(verify_signed_manifest(
            self.signed_manifest, root=self.root, expected_key_id="founder-key-1",
            bindings=self.bindings, now=150,
            revocations=Revocations(manifest_ids=("genome-1",))).ok)
        self.assertFalse(verify_signed_manifest(
            self.signed_manifest, root=self.root, expected_key_id="founder-key-1",
            bindings=self.bindings, now=200).ok)
        tampered = replace(self.signed_manifest,
                           manifest=replace(self.manifest, version="0.1.1"))
        self.assertFalse(verify_signed_manifest(
            tampered, root=self.root, expected_key_id="founder-key-1",
            bindings=self.bindings, now=150).ok)

    def test_signed_epigenome_budget_caps_and_revocation(self):
        epi = Epigenome(
            epigenome_id="epi-1", manifest_digest=self.manifest.digest(),
            jurisdiction="IT", domain="iot",
            restrictions=("catalogue_only", "proposal_only"),
            budgets={"max_proposals_per_day": 20}, issued_at=100, expires_at=180,
            approver_id="founder-key-1", signature_ref="ed25519")
        unsigned = SignedEpigenome(epi, "founder-key-1", "")
        signed = replace(unsigned, signature=ed25519_sign(self.private, unsigned.signing_body()))
        self.assertTrue(verify_signed_epigenome(
            signed, self.manifest, root=self.root,
            expected_key_id="founder-key-1", now=150).ok)
        over = replace(epi, budgets={"max_proposals_per_day": 21})
        unsigned_over = SignedEpigenome(over, "founder-key-1", "")
        signed_over = replace(
            unsigned_over, signature=ed25519_sign(self.private, unsigned_over.signing_body()))
        self.assertFalse(verify_signed_epigenome(
            signed_over, self.manifest, root=self.root,
            expected_key_id="founder-key-1", now=150).ok)
        self.assertFalse(verify_signed_epigenome(
            signed, self.manifest, root=self.root, expected_key_id="founder-key-1",
            now=150, revocations=Revocations(epigenome_ids=("epi-1",))).ok)

class LoaderTests(unittest.TestCase):
    def test_strict_json_loaders(self):
        manifest = GenomeManifest("genome-1","0.1.0","a"*64,"b"*64,"c"*64,"speace-cell-v0.4",REGISTER_VERSION,"0.1.0",100,200,"founder-key-1","ed25519")
        signed_manifest = SignedGenomeManifest(manifest,"founder-key-1","00")
        manifest_json = json.dumps({
            "manifest": asdict(manifest), "key_id": "founder-key-1",
            "signature": signed_manifest.signature})
        self.assertEqual(load_signed_manifest_json(manifest_json), signed_manifest)
        with self.assertRaises(ValueError):
            load_signed_manifest_json('{"manifest":{},"key_id":"x","signature":"y","extra":1}')
        objective = {
            "objective_id": "obj-1", "source": "Agenda 2030", "source_version": "2015",
            "sdg": 11, "target": "11.6", "problem": "air quality",
            "affected_parties": ["residents"], "lawful_basis": "open catalogue",
            "baseline_value": 42, "baseline_unit": "ug/m3", "indicator": "PM2.5",
            "uncertainty": "calibration", "trade_offs": ["coverage"],
            "accountable_person": "founder", "review_date": "2027-01-01",
            "evidence_refs": ["catalogue:fixture"]}
        self.assertEqual(load_objective_json(json.dumps(objective)).objective_id, "obj-1")
        epi = Epigenome("epi-1", manifest.digest(), "IT", "iot",
                        ("proposal_only",), {}, 100, 180, "founder-key-1", "ed25519")
        epi_dict = {name: getattr(epi, name) for name in epi.__dataclass_fields__}
        epi_dict["restrictions"] = ["proposal_only"]; epi_dict["budgets"] = {}
        loaded = load_signed_epigenome_json(json.dumps(
            {"epigenome": epi_dict, "key_id": "founder-key-1", "signature": "00"}))
        self.assertEqual(loaded.epigenome.restrictions, ("proposal_only",))


if __name__ == "__main__":
    unittest.main()
