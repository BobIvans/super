from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, RunConfig, RunStatus
from super_capabilities.bridge import execute_task_spec


class DuplicateImplementationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        (self.root/"src").mkdir()
        (self.root/"src"/"one.py").write_text(
            "def calculate(value):\n    return value * 2\n",
            encoding="utf-8",
        )
        (self.root/"src"/"two.py").write_text(
            "def transform(value):\n    return value * 2\n",
            encoding="utf-8",
        )
        (self.root/"src"/"three.py").write_text(
            "def calculate(value):\n    return value + 2\n",
            encoding="utf-8",
        )
        self.runner=CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_c008_finds_exact_ast_duplicate_across_different_names(self):
        receipt=self.runner.run(RunConfig("C008",self.root,target_path="src"))
        self.assertEqual(receipt.status,RunStatus.PASS)
        self.assertEqual(receipt.output["summary"]["exact_duplicate_groups"],1)
        group=receipt.output["duplicate_groups"][0]
        self.assertEqual({x["symbol"] for x in group["definitions"]},{"calculate","transform"})
        self.assertEqual(receipt.resources["workspace_writes"],0)

    def test_c008_reports_same_name_different_body_separately(self):
        output=self.runner.run(RunConfig("C008",self.root,target_path="src")).output
        collision=next(x for x in output["name_collisions"] if x["symbol"]=="calculate")
        self.assertEqual(len(collision["definitions"]),2)
        self.assertFalse(output["scan"]["auto_canonical_owner"])

    def test_c008_invalid_python_marks_scan_incomplete(self):
        (self.root/"src"/"broken.py").write_text("def broken(:\n",encoding="utf-8")
        receipt=self.runner.run(RunConfig("C008",self.root,target_path="src"))
        self.assertEqual(receipt.status,RunStatus.NEEDS_REVIEW)
        self.assertTrue(receipt.output["scan"]["skipped"])

    def test_c008_is_exposed_as_read_only_bridge_capability(self):
        spec={
            "schema":"krypton.task-spec.v1","task_id":"task_c008_001","goal_id":"goal_c008_001",
            "coordinator":"MINIATURE_INFERENCE","worker_repo":"BobIvans/super",
            "capability_id":"C008","target_path":"src","symbol":None,
            "limits":{"max_files":100,"max_file_bytes":100000},
        }
        result=execute_task_spec(spec,workspace=self.root)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["usage_receipt"]["workspace_mutations"],0)


if __name__=="__main__":
    unittest.main()
