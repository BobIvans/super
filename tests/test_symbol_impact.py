from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, ConfigurationError, RunConfig, RunStatus


class SymbolImpactTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "src" / "service.py").write_text(
            "def calculate(value):\n    return value * 2\n\nresult = calculate(2)\n",
            encoding="utf-8",
        )
        (self.root / "tests" / "test_service.py").write_text(
            "def test_service_contract():\n    assert True\n",
            encoding="utf-8",
        )
        (self.root / "tests" / "test_calculate.py").write_text(
            "from src.service import calculate\n\ndef test_calculate():\n    assert calculate(2) == 4\n",
            encoding="utf-8",
        )
        self.runner = CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_c005_reports_source_hash_and_direct_test_reference(self) -> None:
        receipt = self.runner.run(RunConfig("C005", self.root, symbol="calculate"))
        self.assertEqual(receipt.status, RunStatus.PASS)
        output = receipt.output
        self.assertEqual(output["summary"]["impacted_source_files"], 1)
        self.assertEqual(output["summary"]["direct_test_files"], 1)
        source = output["source_files"][0]
        self.assertEqual(source["path"], "src/service.py")
        self.assertEqual(source["sha256"], hashlib.sha256((self.root / "src" / "service.py").read_bytes()).hexdigest())
        self.assertEqual(output["direct_test_files"][0]["path"], "tests/test_calculate.py")
        self.assertIn("direct_symbol_reference", output["related_test_candidates"][0]["reasons"])
        self.assertTrue(output["scan"]["complete"])
        self.assertEqual(receipt.resources["workspace_writes"], 0)
        self.assertEqual(receipt.resources["network_calls"], 0)
        self.assertEqual(receipt.resources["subprocesses"], 0)
        self.assertEqual(receipt.resources["gpu_seconds"], 0)

    def test_c005_adds_filename_based_test_candidates_separately(self) -> None:
        receipt = self.runner.run(RunConfig("C005", self.root, symbol="calculate"))
        related = {item["path"]: item for item in receipt.output["related_test_candidates"]}
        self.assertIn("tests/test_service.py", related)
        self.assertIn("filename_matches_impacted_module", related["tests/test_service.py"]["reasons"])
        self.assertNotIn("direct_symbol_reference", related["tests/test_service.py"]["reasons"])

    def test_c005_large_or_unreadable_file_requires_review(self) -> None:
        (self.root / "src" / "large.py").write_text("calculate " * 100, encoding="utf-8")
        receipt = self.runner.run(RunConfig("C005", self.root, symbol="calculate", max_file_bytes=32))
        self.assertEqual(receipt.status, RunStatus.NEEDS_REVIEW)
        self.assertGreater(receipt.output["scan"]["skipped_file_count"], 0)
        self.assertFalse(receipt.output["scan"]["complete"])

    def test_c005_truncated_file_scan_requires_review(self) -> None:
        receipt = self.runner.run(RunConfig("C005", self.root, symbol="calculate", max_files=1))
        self.assertEqual(receipt.status, RunStatus.NEEDS_REVIEW)
        self.assertTrue(receipt.output["scan"]["truncated"])

    def test_c005_requires_valid_identifier(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig("C005", self.root, symbol="not a symbol")
        with self.assertRaises(ConfigurationError):
            RunConfig("C005", self.root)

    def test_c005_is_registered_but_other_capabilities_remain_strict(self) -> None:
        from super_capabilities.runner import HANDLERS
        self.assertIn("C005", HANDLERS)
        with self.assertRaises(ConfigurationError):
            RunConfig("C099", self.root)


if __name__ == "__main__":
    unittest.main()
