from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, ConfigurationError, RunConfig, RunStatus


class CapabilityRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "docs").mkdir()
        (self.root / "AGENTS.md").write_text("Root rules\n", encoding="utf-8")
        (self.root / "src" / "AGENTS.md").write_text("Source rules\n", encoding="utf-8")
        (self.root / "src" / "module.py").write_text(
            "def calculate(value):\n    return value\n\nresult = calculate(3)\n",
            encoding="utf-8",
        )
        (self.root / "tests" / "test_module.py").write_text(
            "from src.module import calculate\nassert calculate(1) == 1\n", encoding="utf-8"
        )
        (self.root / "docs" / "guide.md").write_text("Usage guide\n", encoding="utf-8")
        (self.root / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
        self.runner = CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_c001_maps_source_tests_docs_and_build_surface(self) -> None:
        receipt = self.runner.run(RunConfig("C001", self.root))
        self.assertEqual(receipt.status, RunStatus.PASS)
        output = receipt.output
        self.assertEqual(output["counts"]["source"], 1)
        self.assertEqual(output["counts"]["tests"], 1)
        self.assertGreaterEqual(output["counts"]["docs"], 1)
        self.assertIn("pyproject.toml", output["build_surfaces"])
        self.assertEqual(receipt.resources["workspace_writes"], 0)
        self.assertEqual(receipt.resources["network_calls"], 0)

    def test_c002_returns_applicable_instruction_files_root_to_leaf(self) -> None:
        receipt = self.runner.run(RunConfig("C002", self.root, target_path="src/module.py"))
        docs = receipt.output["documents"]
        self.assertEqual([item["path"] for item in docs], ["AGENTS.md", "src/AGENTS.md"])
        self.assertEqual([item["content"] for item in docs], ["Root rules\n", "Source rules\n"])
        self.assertTrue(all(len(item["sha256"]) == 64 for item in docs))

    def test_c002_rejects_target_path_traversal(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig("C002", self.root, target_path="../outside")

    def test_c004_returns_exact_identifier_provenance(self) -> None:
        receipt = self.runner.run(RunConfig("C004", self.root, symbol="calculate"))
        matches = receipt.output["matches"]
        self.assertEqual(receipt.output["match_count"], 4)
        self.assertEqual(matches[0]["kind"], "declaration")
        self.assertEqual(matches[0]["line"], 1)
        self.assertEqual(matches[1]["kind"], "possible_call")
        self.assertEqual(matches[2]["path"], "tests/test_module.py")
        self.assertIn("not a language-aware call graph", receipt.output["note"])

    def test_c004_requires_identifier(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig("C004", self.root, symbol="not a symbol")

    def test_truncated_repository_map_requires_review(self) -> None:
        receipt = self.runner.run(RunConfig("C001", self.root, max_files=1))
        self.assertTrue(receipt.output["truncated"])
        self.assertEqual(receipt.status, RunStatus.NEEDS_REVIEW)

    def test_boolean_is_not_accepted_as_numeric_limit(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig("C001", self.root, max_files=True)

    def test_unknown_capability_is_rejected(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig("C099", self.root)

    def test_unknown_config_fields_are_rejected(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig.from_mapping({"capability_id": "C001", "workspace": self.root, "shell": "rm -rf"})

    def test_symlink_files_are_not_followed(self) -> None:
        outside = self.root.parent / "outside-secret.txt"
        outside.write_text("do not read", encoding="utf-8")
        try:
            (self.root / "src" / "outside.txt").symlink_to(outside)
        except OSError:
            self.skipTest("symlinks are unavailable on this platform")
        result = self.runner.run(RunConfig("C001", self.root)).output
        paths = {entry["path"] for items in result["files"].values() for entry in items}
        self.assertNotIn("src/outside.txt", paths)
        outside.unlink(missing_ok=True)

    def test_large_files_are_hashed_as_null_and_not_read(self) -> None:
        large = self.root / "src" / "large.py"
        large.write_text("x" * 100, encoding="utf-8")
        result = self.runner.run(RunConfig("C001", self.root, max_file_bytes=20)).output
        entry = next(item for item in result["files"]["source"] if item["path"] == "src/large.py")
        self.assertIsNone(entry["sha256"])

    def test_receipt_artifact_hash_matches_canonical_output(self) -> None:
        receipt = self.runner.run(RunConfig("C001", self.root))
        canonical = json.dumps(receipt.output, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        self.assertEqual(receipt.artifact.sha256, hashlib.sha256(canonical).hexdigest())
        self.assertEqual(receipt.artifact.byte_length, len(canonical))


if __name__ == "__main__":
    unittest.main()
