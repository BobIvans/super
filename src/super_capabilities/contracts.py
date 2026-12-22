"""Typed, deliberately narrow contracts for the SUPER capability fixture runner."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Mapping


class RunStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class ConfigurationError(ValueError):
    """Raised when a run request is malformed or exceeds a declared bound."""


@dataclass(frozen=True, slots=True)
class RunConfig:
    capability_id: str
    workspace: Path
    target_path: str = "."
    symbol: str | None = None
    max_files: int = 1_000
    max_file_bytes: int = 1_000_000

    def __post_init__(self) -> None:
        if not isinstance(self.capability_id, str) or self.capability_id not in {"C001", "C002", "C003", "C004", "C005", "C006", "C007", "C008", "C009"}:
            raise ConfigurationError(f"unsupported capability: {self.capability_id!r}")
        if not isinstance(self.workspace, Path):
            try:
                object.__setattr__(self, "workspace", Path(self.workspace))
            except TypeError as exc:
                raise ConfigurationError("workspace must be a filesystem path") from exc
        if not isinstance(self.target_path, str) or not self.target_path or "\x00" in self.target_path:
            raise ConfigurationError("target_path must be a non-empty relative path")
        target = Path(self.target_path)
        if target.is_absolute() or ".." in target.parts:
            raise ConfigurationError("target_path must not be absolute or contain '..'")
        if type(self.max_files) is not int or not 1 <= self.max_files <= 5_000:
            raise ConfigurationError("max_files must be an integer between 1 and 5000")
        if type(self.max_file_bytes) is not int or not 1 <= self.max_file_bytes <= 5_000_000:
            raise ConfigurationError("max_file_bytes must be an integer between 1 and 5000000")
        if self.capability_id == "C003" and Path(self.target_path).suffix.lower() not in {".py", ".pyi"}:
            raise ConfigurationError("C003 target_path must identify a Python source file")
        if self.capability_id in {"C004", "C005"}:
            if not isinstance(self.symbol, str) or not self.symbol or not self.symbol.isidentifier():
                raise ConfigurationError("C004 requires a valid identifier in 'symbol'")
        elif self.symbol is not None:
            raise ConfigurationError("symbol is only valid for C004 and C005")

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "RunConfig":
        allowed = {
            "capability_id", "workspace", "target_path", "symbol",
            "max_files", "max_file_bytes",
        }
        unknown = set(value) - allowed
        missing = {"capability_id", "workspace"} - set(value)
        if unknown:
            raise ConfigurationError(f"unknown RunConfig fields: {sorted(unknown)}")
        if missing:
            raise ConfigurationError(f"missing RunConfig fields: {sorted(missing)}")
        try:
            return cls(**dict(value))
        except TypeError as exc:
            raise ConfigurationError(str(exc)) from exc


@dataclass(frozen=True, slots=True)
class ArtifactReceipt:
    artifact_id: str
    media_type: str
    sha256: str
    byte_length: int


@dataclass(frozen=True, slots=True)
class RunReceipt:
    run_id: str
    capability_id: str
    status: RunStatus
    started_at: str
    finished_at: str
    output: Mapping[str, Any]
    artifact: ArtifactReceipt
    resources: Mapping[str, int]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["status"] = self.status.value
        return result
