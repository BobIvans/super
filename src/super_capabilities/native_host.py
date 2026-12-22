"""Proposal-only Native Messaging host for the Krypton Chrome extension.

The host accepts one bounded selected-context message. It creates an existing
SUPER ContextCard and TaskProposal; it never runs shell commands, opens files,
launches programs, contacts providers, writes repositories or dispatches work.
Miniature Inference remains the sole authority.
"""
from __future__ import annotations

import json
import sys
from typing import Any, BinaryIO

from .context_unit import ActionKind, ActionRequest, SourceKind, UniversalContextUnit

HOST_MESSAGE = "CAPTURE_AND_PROPOSE"
MAX_FRAME_BYTES = 256 * 1024
MAX_CONTEXT_BYTES = 80_000
_ALLOWED_KEYS = {
    "type", "content", "title", "sourceUrl", "action", "annotation",
    "targetAgent", "outputLanguage", "captureMode",
}


class NativeHostError(ValueError):
    """Invalid or over-broad Chrome Native Messaging input."""


def handle_message(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise NativeHostError("message must be a JSON object")
    unknown = set(raw) - _ALLOWED_KEYS
    missing = _ALLOWED_KEYS - set(raw)
    if unknown:
        raise NativeHostError("unsupported message fields: " + ", ".join(sorted(unknown)))
    if missing:
        raise NativeHostError("missing message fields: " + ", ".join(sorted(missing)))
    if raw["type"] != HOST_MESSAGE:
        raise NativeHostError("unsupported message type")
    content = raw["content"]
    if not isinstance(content, str) or not content.strip():
        raise NativeHostError("selected content is required")
    if len(content.encode("utf-8")) > MAX_CONTEXT_BYTES:
        raise NativeHostError("selected content exceeds 80,000 UTF-8 bytes")
    title = raw["title"]
    if not isinstance(title, str) or not title.strip() or len(title) > 300:
        raise NativeHostError("title must contain 1..300 characters")
    source_url = raw["sourceUrl"]
    if not isinstance(source_url, str) or len(source_url) > 4096:
        raise NativeHostError("sourceUrl must be a bounded URL string")
    annotation = raw["annotation"]
    if not isinstance(annotation, str) or not annotation.strip() or len(annotation) > 20_000:
        raise NativeHostError("annotation must contain 1..20,000 characters")
    target_agent = raw["targetAgent"]
    output_language = raw["outputLanguage"]
    capture_mode = raw["captureMode"]
    if capture_mode not in {"selection", "visible"}:
        raise NativeHostError("captureMode must be selection or visible")
    if not isinstance(target_agent, str) or len(target_agent) > 64:
        raise NativeHostError("targetAgent must be a short agent profile name")
    if not isinstance(output_language, str) or len(output_language) > 32:
        raise NativeHostError("outputLanguage must be a short language label")
    try:
        action = ActionKind(raw["action"])
    except (ValueError, TypeError) as exc:
        raise NativeHostError("action is not in the existing SUPER ActionKind allowlist") from exc

    unit = UniversalContextUnit(max_text_bytes=MAX_CONTEXT_BYTES)
    card = unit.capture_text(
        content, title=title, source_kind=SourceKind.BROWSER_SELECTION,
        source_uri=source_url,
        source_label=(
            "Chrome active-tab user selection"
            if capture_mode == "selection"
            else "Chrome active-tab visible page text"
        ),
    )
    proposal = unit.prepare_action(
        card,
        ActionRequest(
            card_id=card.card_id, action=action, annotation=annotation,
            target_agent=target_agent, output_language=output_language, prefer_local=True,
        ),
    )
    card_summary = card.to_dict()
    card_summary.pop("text_content", None)
    return {
        "status": "PROPOSAL_ONLY",
        "contextCard": card_summary,
        "taskProposal": proposal.to_dict(),
        "executionAuthority": "NONE",
        "coordinator": "MINIATURE_INFERENCE",
        "workerDispatch": False,
        "shellExecution": False,
        "networkAccess": "DENY_BY_DEFAULT",
    }


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        part = stream.read(size - len(chunks))
        if not part:
            break
        chunks.extend(part)
    return bytes(chunks)


def read_frame(stream: BinaryIO) -> dict[str, Any] | None:
    header = _read_exact(stream, 4)
    if not header:
        return None
    if len(header) != 4:
        raise NativeHostError("truncated Native Messaging frame header")
    size = int.from_bytes(header, "little")
    if size < 2 or size > MAX_FRAME_BYTES:
        raise NativeHostError("Native Messaging frame length is outside the allowed bound")
    payload = _read_exact(stream, size)
    if len(payload) != size:
        raise NativeHostError("truncated Native Messaging payload")
    try:
        decoded = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise NativeHostError("Native Messaging payload must be valid UTF-8 JSON") from exc
    if not isinstance(decoded, dict):
        raise NativeHostError("Native Messaging payload must be an object")
    return decoded


def write_frame(stream: BinaryIO, payload: dict[str, Any]) -> None:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    if len(encoded) > MAX_FRAME_BYTES:
        raise NativeHostError("Native Messaging response exceeds frame limit")
    stream.write(len(encoded).to_bytes(4, "little"))
    stream.write(encoded)
    stream.flush()


def serve(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    incoming = stdin if stdin is not None else sys.stdin.buffer
    outgoing = stdout if stdout is not None else sys.stdout.buffer
    while True:
        try:
            request = read_frame(incoming)
        except NativeHostError as exc:
            write_frame(outgoing, {"status": "REJECTED", "error": str(exc), "executionAuthority": "NONE"})
            return 2
        if request is None:
            return 0
        try:
            response = handle_message(request)
        except (NativeHostError, ValueError, TypeError) as exc:
            response = {"status": "REJECTED", "error": str(exc), "executionAuthority": "NONE"}
        write_frame(outgoing, response)


def main() -> int:
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
