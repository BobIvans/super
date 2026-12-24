from __future__ import annotations

import hashlib
import json
import unittest

from super_capabilities.operator_signal import (
    OperatorSignalError,
    build_operator_signal,
)


class OperatorSignalTests(unittest.TestCase):
    def _build(self, status: str = "PASS"):
        return build_operator_signal(
            task_id="task_voice_policy_001",
            goal_id="goal_krypton_001",
            run_id="run_001",
            capability_id="C001",
            status=status,
            artifact_id="artifact_001",
            artifact_sha256="a" * 64,
            context_proof={
                "status": "VERIFIED",
                "repo_sha": "b" * 40,
                "pack_sha256": "c" * 64,
            },
        )

    def test_pass_is_quiet_workbench_signal(self) -> None:
        signal = self._build("PASS")
        self.assertEqual(signal["attention_level"], "ROUTINE")
        self.assertEqual(signal["recommended_surface"], "WORKBENCH")
        self.assertFalse(signal["voice_candidate"])
        self.assertEqual(signal["recommended_action"], "OPEN_ARTIFACT")

    def test_review_ready_is_important_but_not_a_voice_candidate(self) -> None:
        signal = self._build("NEEDS_REVIEW")
        self.assertEqual(signal["attention_level"], "IMPORTANT")
        self.assertEqual(signal["recommended_surface"], "WORKBENCH")
        self.assertFalse(signal["voice_candidate"])
        self.assertFalse(signal["requires_owner_decision"])
        self.assertEqual(signal["recommended_action"], "REVIEW_ARTIFACT")
        self.assertEqual(signal["routing_authority"], "MINIATURE_POLICY_ONLY")

    def test_blocker_is_priority_three_voice_candidate(self) -> None:
        signal = self._build("BLOCKED")
        self.assertEqual(signal["priority"], 3)
        self.assertEqual(signal["attention_level"], "URGENT")
        self.assertTrue(signal["voice_candidate"])
        self.assertIn("needs attention", signal["voice_summary"])

    def test_failure_is_separate_from_blocked_status(self) -> None:
        signal = self._build("FAIL")
        self.assertEqual(signal["event_type"], "WORKER_FAILED")
        self.assertEqual(signal["status"], "FAIL")
        self.assertEqual(signal["recommended_surface"], "VOICE_CANDIDATE")

    def test_signal_digest_is_verifiable_and_deterministic(self) -> None:
        one = self._build("PASS")
        two = self._build("PASS")
        self.assertEqual(one, two)
        unsigned = {k: v for k, v in one.items() if k != "signal_sha256"}
        expected = hashlib.sha256(
            json.dumps(
                unsigned, sort_keys=True, separators=(",", ":"),
                ensure_ascii=True, allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(one["signal_sha256"], expected)

    def test_untrusted_raw_worker_text_is_not_accepted_as_voice_summary(self) -> None:
        signal = self._build("PASS")
        self.assertEqual(
            signal["voice_summary"],
            "SUPER completed task task_voice_policy_001 successfully.",
        )
        self.assertNotIn("output", signal["evidence"])

    def test_invalid_identity_and_digest_fail_closed(self) -> None:
        with self.assertRaises(OperatorSignalError):
            build_operator_signal(
                task_id="../bad", goal_id="goal_1", run_id="run_1",
                capability_id="C001", status="PASS",
                artifact_id="artifact_1", artifact_sha256="a" * 64,
            )
        with self.assertRaises(OperatorSignalError):
            build_operator_signal(
                task_id="task_1", goal_id="goal_1", run_id="run_1",
                capability_id="C001", status="PASS",
                artifact_id="artifact_1", artifact_sha256="bad",
            )


if __name__ == "__main__":
    unittest.main()
