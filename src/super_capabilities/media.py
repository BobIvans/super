"""Bounded local media conversions through a fixed FFmpeg argument allowlist.

AI-generated/re-imagined video is intentionally a separate model-adapter stage;
this module performs deterministic, local, CPU-oriented media operations only.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from .context_unit import ContextUnitError, _sha256_file


class MediaOperation(str, Enum):
    TRANSCODE_MP4 = "TRANSCODE_MP4"
    VERTICAL_9_16 = "VERTICAL_9_16"
    EXTRACT_AUDIO_WAV = "EXTRACT_AUDIO_WAV"
    TRIM = "TRIM"


class MediaAdapterError(RuntimeError):
    """The local media adapter could not complete a validated job."""


@dataclass(frozen=True, slots=True)
class MediaJob:
    workspace: Path
    input_path: str
    output_path: str
    operation: MediaOperation
    start_seconds: float | None = None
    end_seconds: float | None = None
    overwrite: bool = False
    timeout_seconds: int = 1800

    def __post_init__(self) -> None:
        if not isinstance(self.operation, MediaOperation):
            raise ContextUnitError("operation must be a MediaOperation value")
        for name, value in (("input_path", self.input_path), ("output_path", self.output_path)):
            if not isinstance(value, str) or not value or "\x00" in value:
                raise ContextUnitError(f"{name} must be a non-empty relative path")
            path = Path(value)
            if path.is_absolute() or ".." in path.parts:
                raise ContextUnitError(f"{name} must remain inside the selected workspace")
        if type(self.overwrite) is not bool:
            raise ContextUnitError("overwrite must be boolean")
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 3600:
            raise ContextUnitError("timeout_seconds must be between 1 and 3600")
        if self.operation == MediaOperation.TRIM:
            if self.start_seconds is None or self.end_seconds is None:
                raise ContextUnitError("TRIM requires start_seconds and end_seconds")
            if not (0 <= self.start_seconds < self.end_seconds <= 6 * 60 * 60):
                raise ContextUnitError("TRIM requires 0 <= start < end <= 6 hours")
        elif self.start_seconds is not None or self.end_seconds is not None:
            raise ContextUnitError("start/end are only valid for TRIM")


@dataclass(frozen=True, slots=True)
class MediaReceipt:
    receipt_id: str
    operation: str
    input_path: str
    output_path: str
    input_sha256: str
    output_sha256: str
    output_bytes: int
    ffmpeg_version: str
    started_at: str
    finished_at: str
    command_profile: str
    status: str
    external_upload: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


class FFmpegMediaAdapter:
    """Execute a small set of deterministic media tasks with no shell or network."""

    VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mpeg", ".mpg"}
    AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aiff"}
    MAX_INPUT_BYTES = 2 * 1024**3

    def __init__(self) -> None:
        self.ffmpeg = shutil.which("ffmpeg")
        self.ffprobe = shutil.which("ffprobe")
        if not self.ffmpeg or not self.ffprobe:
            raise MediaAdapterError("ffmpeg and ffprobe must be installed locally")

    @staticmethod
    def _resolve(root: Path, relative: str, *, must_exist: bool) -> Path:
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts:
            raise ContextUnitError("media paths must remain inside the selected workspace")
        cursor = root
        for part in path.parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ContextUnitError("symlink media paths are not allowed")
        try:
            resolved = (root / path).resolve(strict=must_exist)
        except OSError as exc:
            raise ContextUnitError(f"media path cannot be resolved: {relative}") from exc
        if not resolved.is_relative_to(root):
            raise ContextUnitError("media path escapes the selected workspace")
        return resolved

    def _probe(self, source: Path, timeout: int) -> dict[str, Any]:
        command = [
            self.ffprobe, "-protocol_whitelist", "file,pipe", "-v", "error", "-show_entries",
            "format=duration,size:stream=codec_type,width,height", "-of", "json", str(source),
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=min(timeout, 60), check=False)
        except subprocess.TimeoutExpired as exc:
            raise MediaAdapterError("ffprobe timed out") from exc
        if result.returncode != 0:
            raise MediaAdapterError("ffprobe rejected the selected media file")
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise MediaAdapterError("ffprobe returned malformed metadata") from exc

    def run(self, job: MediaJob) -> MediaReceipt:
        root = Path(job.workspace).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ContextUnitError("workspace must be an existing directory")
        source = self._resolve(root, job.input_path, must_exist=True)
        output = self._resolve(root, job.output_path, must_exist=False)
        if not source.is_file() or source.stat().st_size > self.MAX_INPUT_BYTES:
            raise ContextUnitError("input must be a regular file no larger than 2 GiB")
        if source == output:
            raise ContextUnitError("input and output paths must differ")
        if output.exists() and not job.overwrite:
            raise ContextUnitError("output already exists; choose a new path or explicitly set overwrite")
        if output.parent != root and not output.parent.is_dir():
            raise ContextUnitError("output directory must already exist inside the workspace")

        input_suffix = source.suffix.lower()
        if job.operation in {MediaOperation.TRANSCODE_MP4, MediaOperation.VERTICAL_9_16, MediaOperation.TRIM} and input_suffix not in self.VIDEO_SUFFIXES:
            raise ContextUnitError("selected operation requires a video input")
        if job.operation == MediaOperation.EXTRACT_AUDIO_WAV and input_suffix not in self.VIDEO_SUFFIXES | self.AUDIO_SUFFIXES:
            raise ContextUnitError("audio extraction requires an audio or video input")
        if job.operation == MediaOperation.EXTRACT_AUDIO_WAV and output.suffix.lower() != ".wav":
            raise ContextUnitError("EXTRACT_AUDIO_WAV output must use .wav")
        if job.operation in {MediaOperation.TRANSCODE_MP4, MediaOperation.VERTICAL_9_16, MediaOperation.TRIM} and output.suffix.lower() != ".mp4":
            raise ContextUnitError("video operations currently require .mp4 output")

        metadata = self._probe(source, job.timeout_seconds)
        streams = metadata.get("streams", [])
        try:
            duration = float(metadata.get("format", {}).get("duration", 0) or 0)
        except (TypeError, ValueError):
            duration = 0
        if duration > 6 * 60 * 60:
            raise ContextUnitError("media longer than six hours is outside this adapter's initial bound")
        has_audio = any(item.get("codec_type") == "audio" for item in streams)
        has_video = any(item.get("codec_type") == "video" for item in streams)
        if job.operation != MediaOperation.EXTRACT_AUDIO_WAV and not has_video:
            raise ContextUnitError("selected media has no video stream")
        if job.operation == MediaOperation.EXTRACT_AUDIO_WAV and not has_audio:
            raise ContextUnitError("selected media has no audio stream")

        command = [self.ffmpeg, "-hide_banner", "-nostdin", "-protocol_whitelist", "file,pipe", "-loglevel", "error", "-y" if job.overwrite else "-n"]
        if job.operation == MediaOperation.TRIM:
            command.extend(["-ss", str(job.start_seconds), "-to", str(job.end_seconds)])
        command.extend(["-i", str(source)])
        if job.operation == MediaOperation.EXTRACT_AUDIO_WAV:
            command.extend(["-map", "0:a:0", "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le"])
            profile = "local-audio-extract-wav"
        elif job.operation == MediaOperation.VERTICAL_9_16:
            command.extend([
                "-map", "0:v:0", "-map", "0:a?", "-vf",
                "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            ])
            profile = "local-video-vertical-9x16"
        else:
            command.extend([
                "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "22", "-c:a", "aac",
                "-b:a", "160k", "-movflags", "+faststart",
            ])
            profile = "local-video-transcode-mp4" if job.operation == MediaOperation.TRANSCODE_MP4 else "local-video-trim-mp4"
        command.extend(["-threads", "2", str(output)])

        started = _timestamp()
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=job.timeout_seconds, check=False)
        except subprocess.TimeoutExpired as exc:
            output.unlink(missing_ok=True)
            raise MediaAdapterError("ffmpeg timed out; partial output was removed") from exc
        if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0 or output.stat().st_size > self.MAX_INPUT_BYTES:
            output.unlink(missing_ok=True)
            detail = (result.stderr or "ffmpeg did not create an output file")[-2000:]
            raise MediaAdapterError(detail)
        version_run = subprocess.run([self.ffmpeg, "-version"], capture_output=True, text=True, timeout=10, check=False)
        version = (version_run.stdout.splitlines()[0] if version_run.stdout else "unknown")[:200]
        finished = _timestamp()
        return MediaReceipt(
            receipt_id=f"media_{uuid.uuid4().hex}",
            operation=job.operation.value,
            input_path=source.relative_to(root).as_posix(),
            output_path=output.relative_to(root).as_posix(),
            input_sha256=_sha256_file(source),
            output_sha256=_sha256_file(output),
            output_bytes=output.stat().st_size,
            ffmpeg_version=version,
            started_at=started,
            finished_at=finished,
            command_profile=profile,
            status="PASS",
        )
