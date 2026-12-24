from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "docs" / "schemas"


class AuthorityContractSchemaTests(unittest.TestCase):
    def _load(self, name: str) -> dict:
        return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))

    def test_change_intent_is_immutable_source_linked_and_not_authority(self) -> None:
        schema = self._load("krypton-change-intent.schema.json")
        self.assertEqual(schema["properties"]["schema"]["const"], "krypton.change-intent.v1")
        self.assertFalse(schema["additionalProperties"])
        required = set(schema["required"])
        self.assertTrue({
            "intent_id", "revision", "task_id", "goal_id", "source_refs",
            "objective", "repository", "permitted_paths", "acceptance_criteria",
            "required_tests", "exclusions", "approval",
        }.issubset(required))
        self.assertEqual(
            schema["properties"]["approval"]["properties"]["state"]["enum"],
            ["PENDING", "APPROVED", "REJECTED", "REVOKED"],
        )

    def test_task_grant_is_miniature_issued_and_bound_to_intent_and_base_sha(self) -> None:
        schema = self._load("krypton-task-grant.schema.json")
        self.assertEqual(schema["properties"]["schema"]["const"], "krypton.task-grant.v1")
        self.assertEqual(schema["properties"]["issuer"]["const"], "MINIATURE_INFERENCE")
        self.assertEqual(schema["properties"]["audience"]["const"], "SUPER_WORKER")
        self.assertFalse(schema["additionalProperties"])
        required = set(schema["required"])
        self.assertTrue({
            "task_id", "goal_id", "change_intent_sha256", "repository", "scopes",
            "allowed_paths", "limits", "issued_at", "expires_at", "nonce",
            "revocation_epoch", "signature",
        }.issubset(required))
        self.assertEqual(
            schema["properties"]["signature"]["properties"]["algorithm"]["const"],
            "Ed25519",
        )

    def test_current_grant_contract_cannot_authorize_spend_or_gpu(self) -> None:
        schema = self._load("krypton-task-grant.schema.json")
        limits = schema["properties"]["limits"]["properties"]
        self.assertEqual(limits["max_provider_spend_usd"]["maximum"], 0)
        self.assertEqual(limits["max_gpu_seconds"]["maximum"], 0)

    def test_grant_scope_does_not_include_unrestricted_execution_or_finance(self) -> None:
        schema = self._load("krypton-task-grant.schema.json")
        scopes = schema["properties"]["scopes"]["items"]["enum"]
        self.assertEqual(
            scopes,
            ["REPO_READ", "PATCH_PROPOSE", "WORKTREE_WRITE", "TEST_RUN"],
        )
        self.assertNotIn("SHELL", scopes)
        self.assertNotIn("MERGE", scopes)
        self.assertNotIn("WALLET_SIGN", scopes)
        self.assertNotIn("TRANSACTION_SEND", scopes)

    def test_both_contracts_parse_as_json_schema_documents(self) -> None:
        for name in (
            "krypton-change-intent.schema.json",
            "krypton-task-grant.schema.json",
        ):
            with self.subTest(name=name):
                self.assertEqual(self._load(name)["$schema"], "https://json-schema.org/draft/2020-12/schema")


if __name__ == "__main__":
    unittest.main()
