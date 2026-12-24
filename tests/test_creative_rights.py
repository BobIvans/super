from __future__ import annotations

import unittest

from super_capabilities.creative_rights import CreativeRightsError, evaluate_asset_rights

CHECKED_AT = "2026-12-22T12:00:00Z"


def asset() -> dict:
    return {
        "schema": "krypton.asset-rights.v1",
        "asset_id": "asset_001",
        "asset_sha256": "a" * 64,
        "asset_kind": "MUSIC_MASTER",
        "rights_basis": "USER_DECLARED_OWNED",
        "permitted_operations": [
            "PREVIEW_PRIVATE", "GENERATE_DRAFT", "TRANSFORM_AUDIO", "REMIX_AUDIO",
            "EXPORT_PRIVATE", "DISTRIBUTE_PUBLIC", "MONETIZE",
        ],
        "permitted_territories": ["LV"],
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": None,
        "owner_declaration": {
            "status": "CONFIRMED",
            "declaration_ref": "owner-declaration-001",
            "declared_at": "2026-12-01T10:00:00Z",
        },
        "evidence": [],
        "contains_identifiable_voice": False,
        "performer_consents": [],
    }


def evidence() -> dict:
    return {
        "evidence_id": "license-001",
        "evidence_sha256": "b" * 64,
        "review_status": "VERIFIED",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2027-01-01T00:00:00Z",
        "permitted_operations": ["DISTRIBUTE_PUBLIC", "MONETIZE"],
        "permitted_territories": ["LV"],
    }


def voice_consent() -> dict:
    return {
        "consent_id": "consent-voice-001",
        "consent_sha256": "c" * 64,
        "status": "VERIFIED",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2027-01-01T00:00:00Z",
        "permitted_operations": ["TRANSFORM_AUDIO", "DISTRIBUTE_PUBLIC"],
        "permitted_territories": ["LV"],
    }


class CreativeRightsPreflightTests(unittest.TestCase):
    def evaluate(self, raw: dict, operation: str = "TRANSFORM_AUDIO"):
        return evaluate_asset_rights(raw, operation, territory="LV", checked_at=CHECKED_AT)

    def test_owner_declaration_allows_draft_only_not_dispatch(self) -> None:
        result = self.evaluate(asset())
        self.assertEqual(result["decision"], "DRAFT_ONLY")
        self.assertFalse(result["authorization"])
        self.assertFalse(result["dispatch_allowed"])
        self.assertFalse(result["legal_rights_verified"])

    def test_public_distribution_without_independent_evidence_requires_review(self) -> None:
        result = self.evaluate(asset(), "DISTRIBUTE_PUBLIC")
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertIn("PUBLIC_USE_REQUIRES_INDEPENDENT_RIGHTS_EVIDENCE", result["reason_codes"])

    def test_verified_evidence_is_scope_bound_but_not_authorization(self) -> None:
        raw = asset()
        raw["evidence"] = [evidence()]
        result = self.evaluate(raw, "DISTRIBUTE_PUBLIC")
        self.assertEqual(result["decision"], "EVIDENCE_PRESENT")
        self.assertEqual(result["evidence_refs"], ["license-001"])
        self.assertFalse(result["authorization"])
        self.assertTrue(result["miniature_review_required"])

    def test_license_basis_requires_matching_verified_evidence(self) -> None:
        raw = asset()
        raw["rights_basis"] = "LICENSED"
        self.assertEqual(self.evaluate(raw)["decision"], "BLOCKED")
        raw["evidence"] = [evidence()]
        self.assertEqual(self.evaluate(raw, "DISTRIBUTE_PUBLIC")["decision"], "EVIDENCE_PRESENT")

    def test_unlisted_operation_and_territory_are_blocked(self) -> None:
        self.assertEqual(self.evaluate(asset(), "ADVERTISE")["decision"], "BLOCKED")
        result = evaluate_asset_rights(asset(), "TRANSFORM_AUDIO", territory="EE", checked_at=CHECKED_AT)
        self.assertEqual(result["decision"], "BLOCKED")
        self.assertIn("TERRITORY_NOT_DECLARED", result["reason_codes"])

    def test_expired_asset_and_expired_evidence_are_blocked(self) -> None:
        raw = asset()
        raw["valid_until"] = "2026-01-02T00:00:00Z"
        self.assertIn("ASSET_RIGHTS_EXPIRED", self.evaluate(raw)["reason_codes"])
        raw = asset()
        raw["rights_basis"] = "LICENSED"
        expired = evidence()
        expired["valid_until"] = "2026-01-02T00:00:00Z"
        raw["evidence"] = [expired]
        self.assertEqual(self.evaluate(raw)["decision"], "BLOCKED")

    def test_identifiable_voice_requires_separate_scoped_consent(self) -> None:
        raw = asset()
        raw["asset_kind"] = "VOICE_RECORDING"
        raw["contains_identifiable_voice"] = True
        self.assertEqual(self.evaluate(raw)["decision"], "BLOCKED")
        raw["performer_consents"] = [voice_consent()]
        result = self.evaluate(raw)
        self.assertEqual(result["decision"], "DRAFT_ONLY")
        self.assertEqual(result["performer_consent_refs"], ["consent-voice-001"])

    def test_voice_consent_does_not_transfer_to_unlisted_operation(self) -> None:
        raw = asset()
        raw["contains_identifiable_voice"] = True
        raw["performer_consents"] = [voice_consent()]
        result = self.evaluate(raw, "MONETIZE")
        self.assertEqual(result["decision"], "BLOCKED")
        self.assertIn("PERFORMER_CONSENT_SCOPE_MISMATCH", result["reason_codes"])

    def test_revoked_owner_declaration_is_blocked(self) -> None:
        raw = asset()
        raw["owner_declaration"]["status"] = "REVOKED"
        self.assertEqual(self.evaluate(raw)["decision"], "BLOCKED")

    def test_unknown_fields_and_invalid_hashes_fail_closed(self) -> None:
        raw = asset()
        raw["unexpected"] = True
        with self.assertRaises(CreativeRightsError):
            self.evaluate(raw)
        raw = asset()
        raw["asset_sha256"] = "not-a-hash"
        with self.assertRaises(CreativeRightsError):
            self.evaluate(raw)

    def test_duplicate_and_unknown_operations_are_rejected(self) -> None:
        raw = asset()
        raw["permitted_operations"].append("TRANSFORM_AUDIO")
        with self.assertRaises(CreativeRightsError):
            self.evaluate(raw)
        raw = asset()
        raw["permitted_operations"].append("WALLET_SIGN")
        with self.assertRaises(CreativeRightsError):
            self.evaluate(raw)

    def test_naive_timestamps_are_rejected(self) -> None:
        raw = asset()
        raw["valid_from"] = "2026-01-01T00:00:00"
        with self.assertRaises(CreativeRightsError):
            self.evaluate(raw)


if __name__ == "__main__":
    unittest.main()
