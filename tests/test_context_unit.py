from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from super_capabilities.context_unit import (
    ActionKind,
    ActionRequest,
    AssetKind,
    ContextUnitError,
    SourceKind,
    UniversalContextUnit,
)


class UniversalContextUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.unit = UniversalContextUnit()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_selected_thought_can_receive_annotation_and_be_researched(self) -> None:
        card = self.unit.capture_text("A thought to develop", source_uri="https://example.com/note?secret=1")
        proposal = self.unit.prepare_action(
            card,
            ActionRequest(card.card_id, ActionKind.RESEARCH, annotation="Compare alternatives in Russian", target_agent="research"),
        )
        self.assertEqual(proposal.coordinator, "MINIATURE_INFERENCE")
        self.assertEqual(proposal.action, "RESEARCH")
        self.assertEqual(proposal.annotation, "Compare alternatives in Russian")
        self.assertEqual(card.source_uri, "https://example.com/note")
        self.assertIn("retrieve primary evidence", proposal.pipeline)

    def test_video_to_video_creates_a_local_plan_and_does_not_dispatch(self) -> None:
        video = self.root / "ad.mp4"
        video.write_bytes(b"video-fixture")
        card = self.unit.capture_file(self.root, "ad.mp4")
        proposal = self.unit.prepare_action(card, ActionRequest(card.card_id, ActionKind.VIDEO_TO_VIDEO, annotation="Make a 9:16 RU/EN variant", target_agent="video-edit"))
        self.assertEqual(card.asset_kind, AssetKind.VIDEO)
        self.assertEqual(proposal.execution_owner, "SUPER_MEDIA_WORKER")
        self.assertEqual(proposal.execution_mode, "LOCAL_MEDIA_PLAN_ONLY")
        self.assertIn("GPU_OR_MODEL_RESOURCE_APPROVAL", proposal.required_approvals)
        self.assertEqual(proposal.policy["network_access"], "DENY_BY_DEFAULT")

    def test_explicit_app_export_becomes_process_export_not_live_capture(self) -> None:
        log = self.root / "diagnostic.jsonl"
        log.write_text('{"event":"crash"}\n', encoding="utf-8")
        card = self.unit.capture_file(self.root, "diagnostic.jsonl", source_kind=SourceKind.APP_EXPORT)
        self.assertEqual(card.asset_kind, AssetKind.PROCESS_EXPORT)
        proposal = self.unit.prepare_action(card, ActionRequest(card.card_id, ActionKind.RESEARCH))
        self.assertEqual(proposal.policy["process_memory_capture"], "NOT_SUPPORTED")

    def test_symlink_and_path_escape_are_rejected(self) -> None:
        outside = self.root.parent / "outside.mp4"
        outside.write_bytes(b"external")
        link = self.root / "link.mp4"
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest("symlink unavailable")
        with self.assertRaises(ContextUnitError):
            self.unit.capture_file(self.root, "link.mp4")
        with self.assertRaises(ContextUnitError):
            self.unit.capture_file(self.root, "../outside.mp4")
        outside.unlink(missing_ok=True)

    def test_explicit_folder_capture_is_bounded_and_skips_git_tree(self) -> None:
        folder = self.root / "project"
        folder.mkdir()
        (folder / "one.txt").write_text("one", encoding="utf-8")
        (folder / "two.mp4").write_bytes(b"video")
        (folder / ".git").mkdir()
        (folder / ".git" / "config").write_text("ignored", encoding="utf-8")
        cards, truncated = self.unit.capture_folder(self.root, "project", max_files=1)
        self.assertEqual(len(cards), 1)
        self.assertTrue(truncated)
        self.assertTrue(all(card.source_kind == SourceKind.FOLDER_PICKER for card in cards))

    def test_card_id_must_match_action(self) -> None:
        card = self.unit.capture_text("hello")
        with self.assertRaises(ContextUnitError):
            self.unit.prepare_action(card, ActionRequest("different", ActionKind.SUMMARIZE))

    def test_agent_output_can_continue_from_parent_card_and_run(self) -> None:
        parent = self.unit.capture_text("Original idea")
        agent_output = self.unit.capture_text(
            "First agent result", source_kind=SourceKind.AGENT_OUTPUT,
            parent_card_id=parent.card_id, parent_run_id="run_123",
        )
        proposal = self.unit.prepare_action(
            agent_output,
            ActionRequest(agent_output.card_id, ActionKind.CONTINUE, annotation="Add a second angle", target_agent="research"),
        )
        self.assertEqual(proposal.parent_card_id, parent.card_id)
        self.assertEqual(proposal.parent_run_id, "run_123")

    def test_invalid_agent_shell_string_is_rejected(self) -> None:
        with self.assertRaises(ContextUnitError):
            ActionRequest("ctx_1", ActionKind.CUSTOM, target_agent="video; rm -rf /")

    def test_custom_instruction_is_bounded(self) -> None:
        with self.assertRaises(ContextUnitError):
            ActionRequest("ctx_1", ActionKind.CUSTOM, custom_instruction="x" * 4001)

    def test_network_secrets_are_removed_from_source_url(self) -> None:
        card = self.unit.capture_text("hello", source_uri="https://user:pass@example.com/path?token=secret#part")
        self.assertEqual(card.source_uri, "https://example.com/path")


if __name__ == "__main__":
    unittest.main()
