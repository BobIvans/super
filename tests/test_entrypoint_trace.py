from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, ConfigurationError, RunConfig, RunStatus
from super_capabilities.bridge import execute_task_spec


class EntrypointTraceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "app").mkdir()
        (self.root / "app" / "__init__.py").write_text("", encoding="utf-8")
        (self.root / "app" / "main.py").write_text(
            "from app.service import calculate\nimport subprocess\ndef main():\n    return calculate(3)\n\nmain()\n",
            encoding="utf-8",
        )
        (self.root / "app" / "service.py").write_text(
            "def calculate(value):\n    return value * 2\n",
            encoding="utf-8",
        )
        self.runner = CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_c003_traces_internal_import_and_calls_without_execution(self) -> None:
        receipt = self.runner.run(RunConfig("C003", self.root, target_path="app/main.py"))
        self.assertEqual(receipt.status, RunStatus.PASS)
        output = receipt.output
        paths = {item["path"] for item in output["modules"]}
        self.assertEqual(paths, {"app/main.py", "app/service.py"})
        entry = next(item for item in output["modules"] if item["path"] == "app/main.py")
        self.assertEqual(entry["sha256"], hashlib.sha256((self.root / "app/main.py").read_bytes()).hexdigest())
        self.assertTrue(any("calculate" in call["call"] for call in entry["calls"]))
        self.assertFalse(output["scan"]["executed_code"])

    def test_c003_detects_risky_runtime_calls(self) -> None:
        (self.root / "app" / "main.py").write_text(
            "import os\nimport subprocess\ndef main():\n    os.system('echo no')\n    subprocess.run(['echo', 'no'])\n",
            encoding="utf-8",
        )
        output = self.runner.run(RunConfig("C003", self.root, target_path="app/main.py")).output
        names = {item["call"] for item in output["runtime_boundaries"]}
        self.assertIn("os.system", names)
        self.assertIn("subprocess.run", names)

    def test_c003_non_python_entrypoint_is_rejected(self) -> None:
        with self.assertRaises(ConfigurationError):
            RunConfig("C003", self.root, target_path="app/main.txt")

    def test_c003_truncated_scan_requires_review(self) -> None:
        receipt = self.runner.run(
            RunConfig("C003", self.root, target_path="app/main.py", max_files=1)
        )
        self.assertEqual(receipt.status, RunStatus.NEEDS_REVIEW)
        self.assertTrue(receipt.output["scan"]["truncated"])

    def test_c003_is_allowlisted_and_read_only(self) -> None:
        receipt = self.runner.run(RunConfig("C003", self.root, target_path="app/main.py"))
        self.assertEqual(receipt.resources["network_calls"], 0)
        self.assertEqual(receipt.resources["subprocesses"], 0)
        self.assertEqual(receipt.resources["workspace_writes"], 0)
        self.assertEqual(receipt.resources["gpu_seconds"], 0)

    def test_c003_is_exposed_through_read_only_task_bridge(self) -> None:
        spec = {
            "schema": "krypton.task-spec.v1",
            "task_id": "task_c003_001",
            "goal_id": "goal_c003_001",
            "coordinator": "MINIATURE_INFERENCE",
            "worker_repo": "BobIvans/super",
            "capability_id": "C003",
            "target_path": "app/main.py",
            "symbol": None,
            "limits": {"max_files": 100, "max_file_bytes": 100_000},
        }
        result = execute_task_spec(spec, workspace=self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["usage_receipt"]["network_calls"], 0)
        self.assertEqual(result["usage_receipt"]["workspace_mutations"], 0)


if __name__ == "__main__":
    unittest.main()
