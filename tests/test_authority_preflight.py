from __future__ import annotations

import copy
import unittest
from datetime import datetime

from super_capabilities.authority_preflight import (
    AuthorityPreflightError,
    preflight_authority_binding,
)


class AuthorityPreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.intent_sha = "b" * 64
        self.trusted_now = datetime.fromisoformat("2026-12-22T16:02:00+00:00")
        self.intent = {
            "schema": "krypton.change-intent.v1",
            "intent_id": "intent_001",
            "revision": 1,
            "task_id": "task_001",
            "goal_id": "goal_001",
            "source_refs": [
                {"kind": "ISSUE", "ref": "https://github.com/BobIvans/super/issues/2", "content_sha256": "c" * 64}
            ],
            "objective": "Prepare a bounded worker patch.",
            "repository": {
                "full_name": "BobIvans/super",
                "base_sha": "a" * 40,
            },
            "permitted_paths": ["src/super_capabilities/example.py"],
            "requested_operations": ["REPO_READ", "PATCH_PROPOSE"],
            "acceptance_criteria": ["Produce a reviewable patch artifact."],
            "required_tests": ["python -m unittest discover -s tests -v"],
            "exclusions": ["No dispatch, spend, GPU, merge or publication."],
            "risk_class": "LOW",
            "approval": {
                "state": "APPROVED",
                "approval_event_ref": "event_001",
                "approved_at": "2026-12-22T16:00:00Z",
                "approved_by": "owner",
            },
            "created_at": "2026-12-22T15:59:00Z",
        }
        self.grant = {
            "schema": "krypton.task-grant.v1",
            "grant_id": "grant_001",
            "task_id": "task_001",
            "goal_id": "goal_001",
            "issuer": "MINIATURE_INFERENCE",
            "audience": "SUPER_WORKER",
            "worker_repo": "BobIvans/super",
            "change_intent_sha256": self.intent_sha,
            "repository": {
                "full_name": "BobIvans/super",
                "base_sha": "a" * 40,
            },
            "scopes": ["REPO_READ"],
            "allowed_paths": ["src/super_capabilities/example.py"],
            "limits": {
                "max_files": 2,
                "max_diff_lines": 100,
                "max_runtime_seconds": 120,
                "max_model_tokens": 0,
                "max_provider_spend_usd": 0,
                "max_gpu_seconds": 0,
            },
            "issued_at": "2026-12-22T16:00:00Z",
            "expires_at": "2026-12-22T16:05:00Z",
            "nonce": "d" * 64,
            "revocation_epoch": 0,
            "signature": {
                "algorithm": "Ed25519",
                "key_id": "miniature-key-2026-01",
                "value": "A" * 88,
            },
        }

    def _preflight(self, intent=None, grant=None, *, trusted_now=None):
        return preflight_authority_binding(
            self.intent if intent is None else intent,
            self.grant if grant is None else grant,
            expected_change_intent_sha256=self.intent_sha,
            trusted_now=self.trusted_now if trusted_now is None else trusted_now,
        )

    def test_valid_pair_is_bound_but_never_authorized(self) -> None:
        result = self._preflight()
        self.assertEqual(result["status"], "STRUCTURALLY_BOUND_UNAUTHENTICATED")
        self.assertFalse(result["authorization"])
        self.assertFalse(result["signature_verified"])
        self.assertFalse(result["nonce_replay_checked"])
        self.assertFalse(result["revocation_checked"])
        self.assertFalse(result["dispatch_allowed"])
        self.assertEqual(result["provider_spend_usd"], 0)
        self.assertEqual(result["gpu_seconds"], 0)

    def test_task_goal_and_digest_mismatches_fail_closed(self) -> None:
        changed = copy.deepcopy(self.grant)
        changed["task_id"] = "task_other"
        with self.assertRaisesRegex(AuthorityPreflightError, "task_id mismatch"):
            self._preflight(grant=changed)

        changed = copy.deepcopy(self.grant)
        changed["goal_id"] = "goal_other"
        with self.assertRaisesRegex(AuthorityPreflightError, "goal_id mismatch"):
            self._preflight(grant=changed)

        changed = copy.deepcopy(self.grant)
        changed["change_intent_sha256"] = "e" * 64
        with self.assertRaisesRegex(AuthorityPreflightError, "digest mismatch"):
            self._preflight(grant=changed)

    def test_repository_and_base_sha_must_match_exactly(self) -> None:
        changed = copy.deepcopy(self.grant)
        changed["repository"]["base_sha"] = "f" * 40
        with self.assertRaisesRegex(AuthorityPreflightError, "base SHA mismatch"):
            self._preflight(grant=changed)

    def test_grant_cannot_expand_paths_or_operations(self) -> None:
        changed = copy.deepcopy(self.grant)
        changed["allowed_paths"].append("src/other.py")
        with self.assertRaisesRegex(AuthorityPreflightError, "paths exceed"):
            self._preflight(grant=changed)

        changed = copy.deepcopy(self.grant)
        changed["scopes"].append("WORKTREE_WRITE")
        with self.assertRaisesRegex(AuthorityPreflightError, "scopes exceed"):
            self._preflight(grant=changed)

    def test_unapproved_intent_and_unsafe_paths_are_rejected(self) -> None:
        changed_intent = copy.deepcopy(self.intent)
        changed_intent["approval"]["state"] = "PENDING"
        with self.assertRaisesRegex(AuthorityPreflightError, "not marked APPROVED"):
            self._preflight(intent=changed_intent)

        changed_intent = copy.deepcopy(self.intent)
        changed_intent["permitted_paths"] = ["../outside.py"]
        changed_grant = copy.deepcopy(self.grant)
        changed_grant["allowed_paths"] = ["../outside.py"]
        with self.assertRaisesRegex(AuthorityPreflightError, "safe relative path"):
            self._preflight(intent=changed_intent, grant=changed_grant)

        changed_intent = copy.deepcopy(self.intent)
        changed_intent["permitted_paths"] = ["src/./example.py"]
        changed_grant = copy.deepcopy(self.grant)
        changed_grant["allowed_paths"] = ["src/./example.py"]
        with self.assertRaisesRegex(AuthorityPreflightError, "safe relative path"):
            self._preflight(intent=changed_intent, grant=changed_grant)

    def test_provider_spend_and_gpu_limits_remain_zero(self) -> None:
        changed = copy.deepcopy(self.grant)
        changed["limits"]["max_provider_spend_usd"] = 0.01
        with self.assertRaisesRegex(AuthorityPreflightError, "provider spend must remain zero"):
            self._preflight(grant=changed)

        changed = copy.deepcopy(self.grant)
        changed["limits"]["max_gpu_seconds"] = 1
        with self.assertRaisesRegex(AuthorityPreflightError, "max_gpu_seconds"):
            self._preflight(grant=changed)

    def test_invalid_time_window_is_rejected(self) -> None:
        changed = copy.deepcopy(self.grant)
        changed["expires_at"] = changed["issued_at"]
        with self.assertRaisesRegex(AuthorityPreflightError, "later than issued_at"):
            self._preflight(grant=changed)

    def test_expired_grant_is_rejected_against_trusted_clock(self) -> None:
        for value in (
            "2026-12-22T16:05:00+00:00",
            "2026-12-22T16:05:01+00:00",
        ):
            with self.subTest(trusted_now=value):
                with self.assertRaisesRegex(AuthorityPreflightError, "expired at trusted_now"):
                    self._preflight(trusted_now=datetime.fromisoformat(value))

    def test_future_issued_grant_is_rejected(self) -> None:
        now = datetime.fromisoformat("2026-12-22T15:59:59+00:00")
        with self.assertRaisesRegex(AuthorityPreflightError, "issued_at is in the future"):
            self._preflight(trusted_now=now)

    def test_trusted_clock_must_be_timezone_aware(self) -> None:
        with self.assertRaisesRegex(
            AuthorityPreflightError, "timezone-aware datetime"
        ):
            self._preflight(trusted_now=datetime(2026, 12, 22, 16, 2))

    def test_signature_shape_does_not_claim_cryptographic_verification(self) -> None:
        changed = copy.deepcopy(self.grant)
        changed["signature"]["value"] = "Z" * 88
        result = self._preflight(grant=changed)
        self.assertFalse(result["signature_verified"])
        self.assertFalse(result["authorization"])
        self.assertFalse(result["dispatch_allowed"])


if __name__ == "__main__":
    unittest.main()
