from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from super_capabilities.native_host import (
    MAX_FRAME_BYTES, NativeHostError, handle_message, read_frame, serve, write_frame,
)


def valid_message() -> dict[str, object]:
    return {
        "type": "CAPTURE_AND_PROPOSE",
        "content": "Create a bounded code-review task from this selected text.",
        "title": "Selected code review brief",
        "sourceUrl": "https://example.com/docs/page?session=secret#fragment",
        "captureMode": "selection",
        "action": "REVIEW",
        "annotation": "Summarize risks and propose tests.",
        "targetAgent": "research",
        "outputLanguage": "en",
    }


class ChromeNativeHostTests(unittest.TestCase):
    def test_selected_context_produces_a_proposal_without_dispatch(self) -> None:
        result = handle_message(valid_message())
        self.assertEqual(result["status"], "PROPOSAL_ONLY")
        self.assertEqual(result["coordinator"], "MINIATURE_INFERENCE")
        self.assertFalse(result["workerDispatch"])
        self.assertFalse(result["shellExecution"])
        self.assertEqual(result["executionAuthority"], "NONE")
        self.assertNotIn("text_content", result["contextCard"])
        self.assertEqual(result["taskProposal"]["action"], "REVIEW")

    def test_url_credentials_query_and_fragment_are_not_retained(self) -> None:
        result = handle_message(valid_message())
        self.assertEqual(result["contextCard"]["source_uri"], "https://example.com/docs/page")

    def test_visible_page_capture_is_distinct_from_text_selection(self) -> None:
        selection = handle_message(valid_message())
        visible_message = valid_message()
        visible_message["captureMode"] = "visible"
        visible = handle_message(visible_message)

        # The canonical SourceKind remains BROWSER_SELECTION for both browser
        # capture modes; the typed ContextCard source_label preserves whether
        # the user selected text or explicitly captured visible page text.
        self.assertEqual(selection["contextCard"]["source_kind"], "BROWSER_SELECTION")
        self.assertEqual(visible["contextCard"]["source_kind"], "BROWSER_SELECTION")
        self.assertEqual(
            selection["contextCard"]["source_label"],
            "Chrome active-tab user selection",
        )
        self.assertEqual(
            visible["contextCard"]["source_label"],
            "Chrome active-tab visible page text",
        )
        self.assertNotEqual(
            selection["contextCard"]["source_label"],
            visible["contextCard"]["source_label"],
        )

    def test_shell_commands_and_unknown_fields_are_rejected(self) -> None:
        message = valid_message()
        message["shellCommand"] = "whoami"
        with self.assertRaisesRegex(NativeHostError, "unsupported message fields"):
            handle_message(message)
        message = valid_message()
        result = handle_message(message)
        self.assertEqual(result["taskProposal"]["policy"]["shell_execution"], "NOT_GRANTED")

    def test_unlisted_action_and_oversized_context_are_rejected(self) -> None:
        message = valid_message()
        message["action"] = "EXECUTE_SHELL"
        with self.assertRaisesRegex(NativeHostError, "ActionKind allowlist"):
            handle_message(message)
        message = valid_message()
        message["content"] = "x" * 80_001
        with self.assertRaisesRegex(NativeHostError, "80,000"):
            handle_message(message)

    def test_proposal_uses_edited_preview_and_persists_its_digest(self) -> None:
        root = Path(__file__).resolve().parents[1]
        script = (root / "integrations/chrome/krypton-mv3/sidepanel.js").read_text(
            encoding="utf-8"
        )
        start = script.index("async function prepareProposal()")
        end = script.index("async function recordDecision", start)
        proposal = script[start:end]

        self.assertIn('const content = el("source-text").value;', proposal)
        self.assertIn("contentSha256: await sha256(content)", proposal)
        self.assertIn("    content,", proposal)
        self.assertNotIn("content: currentRecord.text", proposal)
        self.assertLess(
            proposal.index("await updateCurrentRecord("),
            proposal.index("chrome.runtime.sendNativeMessage"),
        )
        capture_start = script.index("async function activeTabCapture")
        capture_end = script.index("async function saveOutbox", capture_start)
        capture = script[capture_start:capture_end]
        self.assertNotIn("await saveOutbox(currentRecord)", capture)
        self.assertIn('localStatus: "PREVIEW_ONLY_NOT_PERSISTED"', capture)
        self.assertIn("preview only · not saved until you prepare a proposal or export", script)

    def test_export_uses_edited_preview_and_persists_its_digest_before_download(self) -> None:
        root = Path(__file__).resolve().parents[1]
        script = (root / "integrations/chrome/krypton-mv3/sidepanel.js").read_text(
            encoding="utf-8"
        )
        start = script.index("async function exportContext()")
        end = script.index("async function clearOutbox", start)
        export = script[start:end]

        self.assertIn('const content = el("source-text").value;', export)
        self.assertIn("text: content", export)
        self.assertIn("contentSha256: await sha256(content)", export)
        self.assertIn("contentEdited: content !== currentRecord.text", export)
        self.assertIn("new TextEncoder().encode(content).length > 80_000", export)
        self.assertLess(
            export.index("await updateCurrentRecord("),
            export.index("const blob = new Blob("),
        )

    def test_native_messaging_frame_round_trip(self) -> None:
        payload = valid_message()
        stream = io.BytesIO()
        write_frame(stream, payload)
        stream.seek(0)
        self.assertEqual(read_frame(stream), payload)
        self.assertIsNone(read_frame(stream))

    def test_oversized_native_messaging_frame_is_rejected(self) -> None:
        stream = io.BytesIO((MAX_FRAME_BYTES + 1).to_bytes(4, "little"))
        with self.assertRaisesRegex(NativeHostError, "frame length"):
            read_frame(stream)

    def test_serve_returns_a_framed_proposal(self) -> None:
        request = json.dumps(valid_message()).encode("utf-8")
        source = io.BytesIO(len(request).to_bytes(4, "little") + request)
        output = io.BytesIO()
        self.assertEqual(serve(source, output), 0)
        output.seek(0)
        response = read_frame(output)
        self.assertEqual(response["status"], "PROPOSAL_ONLY")
        self.assertFalse(response["workerDispatch"])


if __name__ == "__main__":
    unittest.main()
