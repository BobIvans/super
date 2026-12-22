from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, ConfigurationError, RunConfig, RunStatus
from super_capabilities.bridge import execute_task_spec


def _snapshot(path: Path, commit: str, files: dict[str, list[dict[str, str | None]]], truncated: bool = False) -> None:
    payload = {
        "schema": "super.repo-inventory-snapshot.v1",
        "repo_full_name": "example/project",
        "commit_sha": commit,
        "inventory": {"files": files, "truncated": truncated},
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


class RepositorySnapshotDiffTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.diff_dir = self.root / "diff"
        self.diff_dir.mkdir()
        self.base_sha = "a" * 40
        self.head_sha = "b" * 40
        self.runner = CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write_pair(self, base_files, head_files, base_truncated=False, head_truncated=False):
        _snapshot(self.diff_dir / "base.json", self.base_sha, base_files, base_truncated)
        _snapshot(self.diff_dir / "head.json", self.head_sha, head_files, head_truncated)

    def test_c006_classifies_added_removed_modified_and_unchanged(self) -> None:
        self._write_pair(
            {"source":[{"path":"src/a.py","sha256":"1"*64},{"path":"src/b.py","sha256":"2"*64},{"path":"src/c.py","sha256":"3"*64}]},
            {"source":[{"path":"src/a.py","sha256":"1"*64},{"path":"src/b.py","sha256":"4"*64},{"path":"src/d.py","sha256":"5"*64}]},
        )
        receipt = self.runner.run(RunConfig("C006", self.root, target_path="diff"))
        self.assertEqual(receipt.status, RunStatus.PASS)
        summary = receipt.output["summary"]
        self.assertEqual((summary["added"],summary["removed"],summary["modified"],summary["unchanged"]),(1,1,1,1))
        self.assertEqual(receipt.resources["network_calls"],0)
        self.assertEqual(receipt.resources["workspace_writes"],0)

    def test_c006_rejects_mismatched_repository(self) -> None:
        self._write_pair({"source":[]},{"source":[]})
        head = json.loads((self.diff_dir/"head.json").read_text())
        head["repo_full_name"]="other/repo"
        (self.diff_dir/"head.json").write_text(json.dumps(head))
        with self.assertRaises(ConfigurationError):
            self.runner.run(RunConfig("C006", self.root, target_path="diff"))

    def test_c006_truncated_or_unknown_hash_snapshot_requires_review(self) -> None:
        self._write_pair(
            {"source":[{"path":"src/a.py","sha256":None}]},
            {"source":[{"path":"src/a.py","sha256":"1"*64}]},
            base_truncated=True,
        )
        receipt=self.runner.run(RunConfig("C006", self.root, target_path="diff"))
        self.assertEqual(receipt.status,RunStatus.NEEDS_REVIEW)
        self.assertFalse(receipt.output["scan"]["complete"])

    def test_c006_rejects_duplicate_or_traversing_paths(self) -> None:
        self._write_pair({"source":[{"path":"../outside.py","sha256":"1"*64}]},{"source":[]})
        with self.assertRaises(ConfigurationError):
            self.runner.run(RunConfig("C006", self.root, target_path="diff"))

    def test_c006_runs_through_local_task_bridge(self) -> None:
        self._write_pair({"source":[]},{"source":[{"path":"src/a.py","sha256":"1"*64}]})
        spec = {
            "schema":"krypton.task-spec.v1","task_id":"task_c006_001","goal_id":"goal_c006_001",
            "coordinator":"MINIATURE_INFERENCE","worker_repo":"BobIvans/super",
            "capability_id":"C006","target_path":"diff","symbol":None,
            "limits":{"max_files":100,"max_file_bytes":100000},
        }
        result=execute_task_spec(spec,workspace=self.root)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["output"]["summary"]["added"],1)
        self.assertEqual(result["usage_receipt"]["network_calls"],0)


if __name__ == "__main__":
    unittest.main()
