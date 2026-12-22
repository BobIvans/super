from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, RunConfig, RunStatus
from super_capabilities.bridge import execute_task_spec


class DependencyMapTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.src=self.root/"src"
        self.src.mkdir()
        (self.src/"__init__.py").write_text("",encoding="utf-8")
        (self.src/"a.py").write_text("from src import b\nimport json\ndef a(): return b.b()\n",encoding="utf-8")
        (self.src/"b.py").write_text("from src import a\ndef b(): return 1\n",encoding="utf-8")
        self.runner=CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_c009_builds_internal_edges_and_reports_cycles(self):
        receipt=self.runner.run(RunConfig("C009",self.root,target_path="src"))
        self.assertEqual(receipt.status,RunStatus.PASS)
        self.assertGreaterEqual(receipt.output["summary"]["internal_edges"], 2)
        edges = {
            (edge["from"], edge["to"])
            for edge in receipt.output["edges"]
        }
        self.assertIn(("src/a.py", "src/b.py"), edges)
        self.assertIn(("src/b.py", "src/a.py"), edges)
        self.assertTrue(
            any(set(cycle) == {"src/a.py", "src/b.py"} for cycle in receipt.output["cycles"])
        )
        self.assertIn("json",{x["module"] for x in receipt.output["external_imports"]})
        self.assertEqual(receipt.resources["network_calls"],0)

    def test_c009_syntax_error_marks_scan_incomplete(self):
        (self.src/"broken.py").write_text("def broken(:\n",encoding="utf-8")
        receipt=self.runner.run(RunConfig("C009",self.root,target_path="src"))
        self.assertEqual(receipt.status,RunStatus.NEEDS_REVIEW)
        self.assertTrue(receipt.output["scan"]["skipped"])

    def test_c009_accepts_one_file_scope(self):
        receipt=self.runner.run(RunConfig("C009",self.root,target_path="src/a.py"))
        self.assertEqual(receipt.status,RunStatus.PASS)
        self.assertEqual(receipt.output["summary"]["python_modules"],1)

    def test_c009_is_exposed_through_read_only_task_bridge(self):
        spec={
            "schema":"krypton.task-spec.v1","task_id":"task_c009_001","goal_id":"goal_c009_001",
            "coordinator":"MINIATURE_INFERENCE","worker_repo":"BobIvans/super",
            "capability_id":"C009","target_path":"src","symbol":None,
            "limits":{"max_files":100,"max_file_bytes":100000},
        }
        result=execute_task_spec(spec,workspace=self.root)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["usage_receipt"]["network_calls"],0)
        self.assertEqual(result["usage_receipt"]["workspace_mutations"],0)


if __name__=="__main__":
    unittest.main()
