"""Universal, local-first capture -> research -> action handoff primitives.

This module creates immutable metadata cards and task proposals. It does not
execute agents, read process memory, scrape credentials, publish media, invoke
shell commands, or contact remote services.
"""

from __future__ import annotations

import hashlib
import os
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit


class SourceKind(str, Enum):
    TEXT_SELECTION = "TEXT_SELECTION"
    CLIPBOARD_SELECTION = "CLIPBOARD_SELECTION"
    BROWSER_SELECTION = "BROWSER_SELECTION"
    FILE_PICKER = "FILE_PICKER"
    FOLDER_PICKER = "FOLDER_PICKER"
    SCREEN_SELECTION = "SCREEN_SELECTION"
    APP_EXPORT = "APP_EXPORT"
    AGENT_OUTPUT = "AGENT_OUTPUT"


class AssetKind(str, Enum):
    TEXT = "TEXT"
    CODE = "CODE"
    IMAGE = "IMAGE"
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"
    DOCUMENT = "DOCUMENT"
    PROCESS_EXPORT = "PROCESS_EXPORT"
    OTHER = "OTHER"


class ActionKind(str, Enum):
    RESEARCH = "RESEARCH"
    SUMMARIZE = "SUMMARIZE"
    CONTINUE = "CONTINUE"
    EXPLAIN = "EXPLAIN"
    EXTRACT = "EXTRACT"
    TRANSCRIBE = "TRANSCRIBE"
    TRANSLATE = "TRANSLATE"
    VIDEO_TO_VIDEO = "VIDEO_TO_VIDEO"
    VIDEO_TO_AUDIO = "VIDEO_TO_AUDIO"
    AUDIO_TO_VIDEO = "AUDIO_TO_VIDEO"
    GENERATE_CODE = "GENERATE_CODE"
    GENERATE_TESTS = "GENERATE_TESTS"
    DEBUG = "DEBUG"
    REVIEW = "REVIEW"
    CUSTOM = "CUSTOM"


class ContextUnitError(ValueError):
    """Invalid source, path, action or bounded input."""


_VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mpeg", ".mpg"}
_AUDIO = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aiff"}
_IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tiff"}
_DOCUMENT = {".pdf", ".docx", ".doc", ".odt", ".rtf", ".md", ".txt", ".html", ".htm", ".csv", ".json"}
_CODE = {
    ".py", ".pyi", ".rs", ".go", ".js", ".jsx", ".ts", ".tsx", ".java",
    ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".rb", ".php", ".swift",
    ".kt", ".kts", ".scala", ".sh", ".ps1", ".sql", ".toml", ".yaml", ".yml",
}
_AGENT_SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_uri(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > 4096:
        raise ContextUnitError("source_uri must be a URL no longer than 4096 characters")
    parsed = urlsplit(value)
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise ContextUnitError("source_uri must be an http(s) URL")
    # Never retain URL credentials, query strings, or fragments in a shareable card.
    host = parsed.hostname.lower()
    try:
        if parsed.port:
            host = f"{host}:{parsed.port}"
    except ValueError as exc:
        raise ContextUnitError("source_uri contains an invalid port") from exc
    return urlunsplit((parsed.scheme, host, parsed.path, "", ""))


def _classify(path: Path, source_kind: SourceKind) -> AssetKind:
    suffix = path.suffix.lower()
    if source_kind == SourceKind.APP_EXPORT and suffix in {".log", ".trace", ".jsonl", ".etl"}:
        return AssetKind.PROCESS_EXPORT
    if suffix in _VIDEO:
        return AssetKind.VIDEO
    if suffix in _AUDIO:
        return AssetKind.AUDIO
    if suffix in _IMAGE:
        return AssetKind.IMAGE
    if suffix in _CODE:
        return AssetKind.CODE
    if suffix in _DOCUMENT:
        return AssetKind.DOCUMENT
    return AssetKind.OTHER


@dataclass(frozen=True, slots=True)
class ContextCard:
    card_id: str
    asset_kind: AssetKind
    source_kind: SourceKind
    title: str
    captured_at: str
    content_sha256: str
    byte_length: int
    relative_path: str | None = None
    text_content: str | None = None
    source_uri: str | None = None
    source_label: str | None = None
    parent_card_id: str | None = None
    parent_run_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["asset_kind"] = self.asset_kind.value
        data["source_kind"] = self.source_kind.value
        return data


@dataclass(frozen=True, slots=True)
class ActionRequest:
    card_id: str
    action: ActionKind
    annotation: str = ""
    target_agent: str = "general"
    custom_instruction: str | None = None
    output_language: str | None = None
    prefer_local: bool = True

    def __post_init__(self) -> None:
        if not self.card_id or len(self.card_id) > 128:
            raise ContextUnitError("card_id is required and must be at most 128 characters")
        if not isinstance(self.action, ActionKind):
            raise ContextUnitError("action must be an ActionKind value")
        if not isinstance(self.annotation, str) or len(self.annotation) > 20_000:
            raise ContextUnitError("annotation must be text no longer than 20000 characters")
        if not isinstance(self.target_agent, str) or not _AGENT_SLUG.fullmatch(self.target_agent):
            raise ContextUnitError("target_agent must be a simple agent/profile slug, not a command")
        if self.custom_instruction is not None and (not isinstance(self.custom_instruction, str) or len(self.custom_instruction) > 4_000):
            raise ContextUnitError("custom_instruction must be at most 4000 characters")
        if self.action == ActionKind.CUSTOM and not (self.custom_instruction and self.custom_instruction.strip()):
            raise ContextUnitError("CUSTOM action requires a non-empty custom_instruction")
        if self.output_language is not None and (not isinstance(self.output_language, str) or len(self.output_language) > 32):
            raise ContextUnitError("output_language must be at most 32 characters")
        if type(self.prefer_local) is not bool:
            raise ContextUnitError("prefer_local must be boolean")


@dataclass(frozen=True, slots=True)
class TaskProposal:
    proposal_id: str
    created_at: str
    card_id: str
    action: str
    target_agent: str
    annotation: str
    custom_instruction: str | None
    output_language: str | None
    parent_card_id: str | None
    parent_run_id: str | None
    coordinator: str
    execution_owner: str
    execution_mode: str
    required_approvals: tuple[str, ...]
    pipeline: tuple[str, ...]
    policy: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class UniversalContextUnit:
    """Build local-first source cards and typed, reviewable agent handoffs."""

    def __init__(self, *, max_text_bytes: int = 256_000, max_asset_bytes: int = 2 * 1024**3) -> None:
        if not 1 <= max_text_bytes <= 2 * 1024**2:
            raise ContextUnitError("max_text_bytes must be between 1 byte and 2 MiB")
        if not 1 <= max_asset_bytes <= 20 * 1024**3:
            raise ContextUnitError("max_asset_bytes must be between 1 byte and 20 GiB")
        self.max_text_bytes = max_text_bytes
        self.max_asset_bytes = max_asset_bytes

    def capture_text(
        self,
        content: str,
        *,
        title: str = "Selected thought",
        source_kind: SourceKind = SourceKind.TEXT_SELECTION,
        source_uri: str | None = None,
        source_label: str | None = None,
        parent_card_id: str | None = None,
        parent_run_id: str | None = None,
    ) -> ContextCard:
        if not isinstance(content, str) or not content.strip():
            raise ContextUnitError("selected text cannot be empty")
        if not isinstance(source_kind, SourceKind):
            raise ContextUnitError("source_kind must be a SourceKind value")
        raw = content.encode("utf-8")
        if len(raw) > self.max_text_bytes:
            raise ContextUnitError("selected text exceeds max_text_bytes")
        if not isinstance(title, str) or not title.strip() or len(title) > 300:
            raise ContextUnitError("title must contain 1..300 characters")
        if parent_card_id is not None and (not isinstance(parent_card_id, str) or not re.fullmatch(r"ctx_[a-f0-9]{32}", parent_card_id)):
            raise ContextUnitError("parent_card_id must reference a ContextCard ID")
        if parent_run_id is not None and (not isinstance(parent_run_id, str) or not 1 <= len(parent_run_id) <= 128):
            raise ContextUnitError("parent_run_id must contain 1..128 characters")
        return ContextCard(
            card_id=f"ctx_{uuid.uuid4().hex}",
            asset_kind=AssetKind.TEXT,
            source_kind=source_kind,
            title=title.strip(),
            captured_at=_now(),
            content_sha256=hashlib.sha256(raw).hexdigest(),
            byte_length=len(raw),
            text_content=content,
            source_uri=_safe_uri(source_uri),
            source_label=source_label[:200] if isinstance(source_label, str) else None,
            parent_card_id=parent_card_id,
            parent_run_id=parent_run_id,
        )

    def capture_file(
        self,
        workspace: Path,
        relative_path: str,
        *,
        source_kind: SourceKind = SourceKind.FILE_PICKER,
        source_uri: str | None = None,
        parent_card_id: str | None = None,
        parent_run_id: str | None = None,
    ) -> ContextCard:
        if not isinstance(workspace, Path):
            workspace = Path(workspace)
        root = workspace.expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ContextUnitError("workspace must be an existing directory")
        if not isinstance(relative_path, str) or not relative_path:
            raise ContextUnitError("relative_path must stay inside the explicitly selected workspace")
        rel = Path(relative_path)
        if rel.is_absolute() or ".." in rel.parts:
            raise ContextUnitError("relative_path must stay inside the explicitly selected workspace")
        cursor = root
        for part in rel.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ContextUnitError("symlink inputs are not allowed")
        path = (root / rel).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ContextUnitError("input must be a regular file inside the selected workspace")
        size = path.stat().st_size
        if size > self.max_asset_bytes:
            raise ContextUnitError("asset exceeds max_asset_bytes")
        if parent_card_id is not None and (not isinstance(parent_card_id, str) or not re.fullmatch(r"ctx_[a-f0-9]{32}", parent_card_id)):
            raise ContextUnitError("parent_card_id must reference a ContextCard ID")
        if parent_run_id is not None and (not isinstance(parent_run_id, str) or not 1 <= len(parent_run_id) <= 128):
            raise ContextUnitError("parent_run_id must contain 1..128 characters")
        digest = _sha256_file(path)
        kind = _classify(path, source_kind)
        return ContextCard(
            card_id=f"ctx_{uuid.uuid4().hex}",
            asset_kind=kind,
            source_kind=source_kind,
            title=path.name,
            captured_at=_now(),
            content_sha256=digest,
            byte_length=size,
            relative_path=path.relative_to(root).as_posix(),
            source_uri=_safe_uri(source_uri),
            source_label=f"local:{path.name}",
            parent_card_id=parent_card_id,
            parent_run_id=parent_run_id,
        )

    def capture_folder(
        self,
        workspace: Path,
        relative_directory: str,
        *,
        max_files: int = 100,
    ) -> tuple[tuple[ContextCard, ...], bool]:
        """Capture a user-selected folder as bounded file cards, without crawling the PC."""
        if type(max_files) is not int or not 1 <= max_files <= 500:
            raise ContextUnitError("max_files must be between 1 and 500")
        root = Path(workspace).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ContextUnitError("workspace must be an existing directory")
        if not isinstance(relative_directory, str) or not relative_directory:
            raise ContextUnitError("relative_directory must stay inside the selected workspace")
        directory = Path(relative_directory)
        if directory.is_absolute() or ".." in directory.parts:
            raise ContextUnitError("relative_directory must stay inside the selected workspace")
        cursor = root
        for part in directory.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ContextUnitError("symlink folders are not allowed")
        selected = (root / directory).resolve(strict=True)
        if not selected.is_relative_to(root) or not selected.is_dir():
            raise ContextUnitError("selected folder must exist inside the workspace")
        ignored = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", "target"}
        cards: list[ContextCard] = []
        truncated = False
        for current, dirs, filenames in os.walk(selected, topdown=True, followlinks=False):
            current_path = Path(current)
            dirs[:] = sorted(d for d in dirs if d not in ignored and not (current_path / d).is_symlink())
            for filename in sorted(filenames):
                path = current_path / filename
                if path.is_symlink() or not path.is_file():
                    continue
                if len(cards) >= max_files:
                    truncated = True
                    return tuple(cards), truncated
                rel = path.relative_to(root).as_posix()
                try:
                    cards.append(self.capture_file(root, rel, source_kind=SourceKind.FOLDER_PICKER))
                except (OSError, ContextUnitError):
                    continue
        return tuple(cards), truncated

    def prepare_action(self, card: ContextCard, request: ActionRequest) -> TaskProposal:
        if card.card_id != request.card_id:
            raise ContextUnitError("action request card_id does not match the selected context card")
        owner, mode, approvals, pipeline = self._route(card.asset_kind, request.action, request.prefer_local)
        return TaskProposal(
            proposal_id=f"proposal_{uuid.uuid4().hex}",
            created_at=_now(),
            card_id=card.card_id,
            action=request.action.value,
            target_agent=request.target_agent,
            annotation=request.annotation,
            custom_instruction=request.custom_instruction,
            output_language=request.output_language,
            parent_card_id=card.parent_card_id,
            parent_run_id=card.parent_run_id,
            coordinator="MINIATURE_INFERENCE",
            execution_owner=owner,
            execution_mode=mode,
            required_approvals=approvals,
            pipeline=pipeline,
            policy={
                "local_first": request.prefer_local,
                "network_access": "DENY_BY_DEFAULT",
                "gpu_execution": "REQUIRES_MINIATURE_APPROVAL_AND_SUPER_GPU_LEASE",
                "shell_execution": "NOT_GRANTED",
                "process_memory_capture": "NOT_SUPPORTED",
                "silent_pc_monitoring": "NOT_SUPPORTED",
                "publishing_or_external_upload": "SEPARATE_EXPLICIT_APPROVAL",
                "source_content_is_untrusted": True,
            },
        )

    @staticmethod
    def _route(kind: AssetKind, action: ActionKind, prefer_local: bool) -> tuple[str, str, tuple[str, ...], tuple[str, ...]]:
        if action in {ActionKind.GENERATE_CODE, ActionKind.GENERATE_TESTS, ActionKind.DEBUG, ActionKind.REVIEW}:
            approvals = ("MINIATURE_TASK_APPROVAL",)
            if not prefer_local:
                approvals += ("EXPLICIT_REMOTE_PROVIDER_AND_COST_APPROVAL",)
            return (
                "SUPER_CODING_WORKER", "CPU_SANDBOX_PROPOSAL", approvals,
                ("ground source and repo revision", "build bounded TaskSpec", "run fixture tests", "independent review", "return patch and receipt"),
            )
        if kind == AssetKind.VIDEO or action in {ActionKind.TRANSCRIBE, ActionKind.VIDEO_TO_VIDEO, ActionKind.VIDEO_TO_AUDIO, ActionKind.AUDIO_TO_VIDEO}:
            pipeline = {
                ActionKind.TRANSCRIBE: ("probe media", "extract audio locally", "run approved ASR adapter", "align timestamps", "return transcript and provenance"),
                ActionKind.VIDEO_TO_AUDIO: ("probe media", "extract audio locally", "encode requested audio format", "verify duration and integrity", "return media receipt"),
                ActionKind.AUDIO_TO_VIDEO: ("probe audio", "prepare transcript or visual brief", "render with approved local visual adapter", "encode output video", "quality and rights review", "return video receipt"),
                ActionKind.VIDEO_TO_VIDEO: ("probe source video", "build scene and transcript timeline", "prepare transformation brief", "run approved local video model or editor adapter", "encode derived video", "quality and rights review", "return source-linked output receipt"),
            }.get(action, ("probe media", "extract transcript and scene timeline", "research source and context", "prepare a reviewable transformation plan"))
            approvals = ("MINIATURE_TASK_APPROVAL", "LOCAL_MEDIA_ADAPTER_SELECTION")
            if not prefer_local:
                approvals += ("EXPLICIT_REMOTE_PROVIDER_AND_COST_APPROVAL",)
            if action in {ActionKind.VIDEO_TO_VIDEO, ActionKind.AUDIO_TO_VIDEO}:
                approvals += ("GPU_OR_MODEL_RESOURCE_APPROVAL",)
            return "SUPER_MEDIA_WORKER", "LOCAL_MEDIA_PLAN_ONLY", approvals, pipeline
        if action == ActionKind.RESEARCH:
            approvals = ("MINIATURE_TASK_APPROVAL",)
            if not prefer_local:
                approvals += ("EXPLICIT_REMOTE_PROVIDER_AND_COST_APPROVAL",)
            return (
                "MINIATURE_RESEARCH_WORKFLOW", "RESEARCH_TASK_PROPOSAL", approvals,
                ("normalize source", "extract claims and entities", "retrieve primary evidence", "compare and mark uncertainty", "produce cited research brief"),
            )
        approvals = ("MINIATURE_TASK_APPROVAL",)
        if not prefer_local:
            approvals += ("EXPLICIT_REMOTE_PROVIDER_AND_COST_APPROVAL",)
        return (
            "SUPER_CONTEXT_WORKER", "LOCAL_CONTEXT_PLAN_ONLY", approvals,
            ("normalize context", "apply user annotation", "perform requested action", "verify output", "return continuation card"),
        )
