from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from super_capabilities.bridge import (
    BridgeError,
    CONTEXT_SCHEMA,
    RESULT_SCHEMA,
    execute_task_spec,
    validate_task_spec,
    ALLOWED_CAPABILITIES,
)


def _capsule(path: Path, repo_sha: str) -> str:
    unsigned = {
        "schema": CONTEXT_SCHEMA,
        "envelope": {
            "status": "FRESH",
            "repo_sha": repo_sha,
            "freshness": {"status": "FRESH"},
            "included_refs": [{"path": "src/example.py"}],
        },
        "contents": {"src/example.py": "def example():\n    return 1\n"},
    }
    pack_sha = hashlib.sha256(
        json.dumps(unsigned, sort_keys=True, indent=1).encode("utf-8")
    ).hexdigest()
    bundle = {**unsigned, "pack_sha256": pack_sha}
    path.write_text(json.dumps(bundle, sort_keys=True, indent=1), encoding="utf-8")
    return pack_sha


class IntegrationBridgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        (self.workspace / "src").mkdir()
        (self.workspace / "src" / "example.py").write_text(
            "def example():\n    return 1\n", encoding="utf-8"
        )
        self.repo_sha = "a" * 40
        self.capsule_path = self.root / "studious-context.json"
        pack_sha = _capsule(self.capsule_path, self.repo_sha)
        self.spec = {
            "schema": "krypton.task-spec.v1",
            "task_id": "task_bridge_001",
            "goal_id": "goal_krypton_001",
            "coordinator": "MINIATURE_INFERENCE",
            "worker_repo": "BobIvans/super",
            "capability_id": "C001",
            "target_path": ".",
            "symbol": None,
            "limits": {"max_files": 100, "max_file_bytes": 100_000},
            "context_capsule": {
                "provider": "STUDIOUS_PANCAKE",
                "repo_full_name": "BobIvans/studious-pancake",
                "repo_sha": self.repo_sha,
                "pack_sha256": pack_sha,
                "schema": CONTEXT_SCHEMA,
            },
        }

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_valid_task_verifies_context_and_returns_receipts(self) -> None:
        result = execute_task_spec(
            self.spec, workspace=self.workspace, capsule_path=self.capsule_path
        )
        self.assertEqual(result["schema"], RESULT_SCHEMA)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["context_proof"]["status"], "VERIFIED")
        self.assertEqual(result["context_proof"]["repo_sha"], self.repo_sha)
        self.assertEqual(result["usage_receipt"]["network_calls"], 0)
        self.assertEqual(result["usage_receipt"]["gpu_seconds"], 0)
        self.assertEqual(result["usage_receipt"]["provider_spend_usd"], 0)
        self.assertEqual(result["usage_receipt"]["workspace_mutations"], 0)
        self.assertEqual(result["artifact_receipt"]["sha256"], result["run_receipt"]["artifact"]["sha256"])
        self.assertIn("counts", result["output"])

        signal = result["operator_signal"]
        self.assertEqual(signal["task_id"], result["task_id"])
        self.assertEqual(signal["goal_id"], result["goal_id"])
        self.assertEqual(signal["run_id"], result["run_receipt"]["run_id"])
        self.assertEqual(
            signal["evidence"]["artifact_sha256"],
            result["artifact_receipt"]["sha256"],
        )
        self.assertFalse(signal["voice_candidate"])
        self.assertEqual(signal["recommended_surface"], "WORKBENCH")
        signal_unsigned = {
            key: value for key, value in signal.items() if key != "signal_sha256"
        }
        expected_signal_hash = hashlib.sha256(
            json.dumps(
                signal_unsigned, sort_keys=True, separators=(",", ":"),
                ensure_ascii=True, allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(signal["signal_sha256"], expected_signal_hash)

        receipt_hash = result["receipt_sha256"]
        unsigned = {key: value for key, value in result.items() if key != "receipt_sha256"}
        expected = hashlib.sha256(
            json.dumps(
                unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(receipt_hash, expected)

    def test_c005_task_spec_runs_read_only_symbol_impact(self) -> None:
        candidate = dict(self.spec)
        candidate["capability_id"] = "C005"
        candidate["symbol"] = "example"
        result = execute_task_spec(
            candidate, workspace=self.workspace, capsule_path=self.capsule_path
        )
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["output"]["symbol"], "example")
        self.assertTrue(result["output"]["scan"]["read_only"])
        self.assertEqual(result["usage_receipt"]["network_calls"], 0)
        self.assertEqual(result["usage_receipt"]["gpu_seconds"], 0)
        self.assertEqual(result["usage_receipt"]["provider_spend_usd"], 0)
        self.assertEqual(result["usage_receipt"]["workspace_mutations"], 0)
        self.assertEqual(
            result["output"]["source_files"][0]["sha256"],
            hashlib.sha256((self.workspace / "src" / "example.py").read_bytes()).hexdigest(),
        )

    def test_bridge_docs_match_admitted_read_only_capabilities(self) -> None:
        self.assertEqual(
            sorted(ALLOWED_CAPABILITIES), ["C001", "C002", "C004", "C005"]
        )
        bridge_doc = (
            Path(__file__).resolve().parents[1]
            / "docs"
            / "integrations"
            / "KRYPTON_THREE_REPO_WORKER_BRIDGE.md"
        ).read_text(encoding="utf-8")
        self.assertIn("`C005` bounded symbol-impact/test discovery", bridge_doc)
        self.assertIn(
            "Only `C001`, `C002`, `C004` and `C005` are admitted", bridge_doc
        )
        self.assertIn(
            "not a language-aware call graph or coverage proof", bridge_doc
        )
        authority_doc = (
            Path(__file__).resolve().parents[1]
            / "docs"
            / "integrations"
            / "KRYPTON_AUTHORITY_HANDOFF.md"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "**Current admitted SUPER capabilities:** C001 / C002 / C004 / C005, local and read-only.",
            authority_doc,
        )
        self.assertIn(
            "accepts only C001/C002/C004/C005 as local read-only capabilities",
            authority_doc,
        )
        self.assertIn(
            "must not accept `PATCH_PROPOSE` or `WORKTREE_WRITE`",
            authority_doc,
        )

    def test_tampered_context_capsule_is_rejected(self) -> None:
        bundle = json.loads(self.capsule_path.read_text(encoding="utf-8"))
        bundle["contents"]["src/example.py"] += "# tampered\n"
        self.capsule_path.write_text(
            json.dumps(bundle, sort_keys=True, indent=1), encoding="utf-8"
        )
        with self.assertRaisesRegex(BridgeError, "checksum"):
            execute_task_spec(
                self.spec, workspace=self.workspace, capsule_path=self.capsule_path
            )

    def test_capsule_from_another_repository_sha_is_rejected(self) -> None:
        pack_sha = _capsule(self.capsule_path, "b" * 40)
        candidate = dict(self.spec)
        candidate["context_capsule"] = dict(self.spec["context_capsule"])
        candidate["context_capsule"]["pack_sha256"] = pack_sha
        with self.assertRaisesRegex(BridgeError, "repo SHA"):
            execute_task_spec(
                candidate, workspace=self.workspace, capsule_path=self.capsule_path
            )

    def test_missing_capsule_for_referenced_context_is_rejected(self) -> None:
        with self.assertRaisesRegex(BridgeError, "requires --capsule"):
            execute_task_spec(self.spec, workspace=self.workspace)

    def test_mutating_or_model_capabilities_are_not_admitted(self) -> None:
        candidate = dict(self.spec)
        candidate["capability_id"] = "GENERATE_CODE"
        candidate["symbol"] = None
        with self.assertRaisesRegex(BridgeError, "unsupported capability"):
            validate_task_spec(candidate)

    def test_target_path_traversal_is_rejected(self) -> None:
        candidate = dict(self.spec)
        candidate["target_path"] = "../outside"
        with self.assertRaisesRegex(BridgeError, "workspace-relative"):
            validate_task_spec(candidate)

    def test_c004_requires_a_symbol_and_c001_does_not_accept_one(self) -> None:
        candidate = dict(self.spec)
        candidate["capability_id"] = "C004"
        with self.assertRaisesRegex(BridgeError, "requires a valid identifier"):
            validate_task_spec(candidate)
        candidate["capability_id"] = "C001"
        candidate["symbol"] = "example"
        with self.assertRaisesRegex(BridgeError, "only valid for C004"):
            validate_task_spec(candidate)

    def test_stale_context_is_rejected_even_with_matching_hash(self) -> None:
        unsigned = {
            "schema": CONTEXT_SCHEMA,
            "envelope": {
                "status": "FRESH",
                "repo_sha": self.repo_sha,
                "freshness": {"status": "STALE"},
            },
            "contents": {},
        }
        pack_sha = hashlib.sha256(
            json.dumps(unsigned, sort_keys=True, indent=1).encode("utf-8")
        ).hexdigest()
        self.capsule_path.write_text(
            json.dumps({**unsigned, "pack_sha256": pack_sha}, sort_keys=True, indent=1),
            encoding="utf-8",
        )
        candidate = dict(self.spec)
        candidate["context_capsule"] = dict(self.spec["context_capsule"])
        candidate["context_capsule"]["pack_sha256"] = pack_sha
        with self.assertRaisesRegex(BridgeError, "stale"):
            execute_task_spec(
                candidate, workspace=self.workspace, capsule_path=self.capsule_path
            )


if __name__ == "__main__":
    unittest.main()
