from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from super_capabilities import CapabilityRunner, ConfigurationError, RunConfig, RunStatus
from super_capabilities.bridge import execute_task_spec


class FeatureHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.path=self.root/"history.json"
        self.payload={
            "schema":"super.feature-history-export.v1",
            "repo_full_name":"example/project",
            "feature_id":"feature-voice-workbench",
            "events":[
                {"event_id":"pr-2","kind":"pull_request","occurred_at":"2026-12-02T10:00:00Z","title":"Add worker bridge","references":["commit-1"]},
                {"event_id":"commit-1","kind":"commit","occurred_at":"2026-12-01T10:00:00Z","title":"Introduce bridge","source_sha":"a"*40},
            ],
        }
        self._write()
        self.runner=CapabilityRunner()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write(self):
        self.path.write_text(json.dumps(self.payload),encoding="utf-8")

    def test_c007_sorts_events_and_resolves_links(self):
        receipt=self.runner.run(RunConfig("C007",self.root,target_path="history.json"))
        self.assertEqual(receipt.status,RunStatus.PASS)
        self.assertEqual([x["event_id"] for x in receipt.output["timeline"]],["commit-1","pr-2"])
        self.assertEqual(receipt.output["unresolved_references"],[])
        self.assertEqual(receipt.output["scan"]["source_authentication"],"NOT_VERIFIED")
        self.assertEqual(receipt.resources["network_calls"],0)

    def test_c007_unresolved_reference_requires_review(self):
        self.payload["events"][0]["references"]=["missing-event"]
        self._write()
        receipt=self.runner.run(RunConfig("C007",self.root,target_path="history.json"))
        self.assertEqual(receipt.status,RunStatus.NEEDS_REVIEW)
        self.assertEqual(len(receipt.output["unresolved_references"]),1)

    def test_c007_duplicate_event_id_is_rejected(self):
        self.payload["events"].append(dict(self.payload["events"][0]))
        self._write()
        with self.assertRaises(ConfigurationError):
            self.runner.run(RunConfig("C007",self.root,target_path="history.json"))

    def test_c007_requires_timezone_aware_timestamp(self):
        self.payload["events"][0]["occurred_at"]="2026-12-02T10:00:00"
        self._write()
        with self.assertRaises(ConfigurationError):
            self.runner.run(RunConfig("C007",self.root,target_path="history.json"))

    def test_c007_is_available_through_read_only_bridge(self):
        spec={
            "schema":"krypton.task-spec.v1","task_id":"task_c007_001","goal_id":"goal_c007_001",
            "coordinator":"MINIATURE_INFERENCE","worker_repo":"BobIvans/super",
            "capability_id":"C007","target_path":"history.json","symbol":None,
            "limits":{"max_files":100,"max_file_bytes":100000},
        }
        result=execute_task_spec(spec,workspace=self.root)
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(result["usage_receipt"]["workspace_mutations"],0)


if __name__=="__main__":
    unittest.main()
