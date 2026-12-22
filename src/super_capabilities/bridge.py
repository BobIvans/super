"""Offline Miniature -> SUPER worker bridge with optional Studious proof.

This is a fixture/local adapter, not a scheduler or remote dispatcher. It
accepts one bounded TaskSpec, verifies an already-exported Studious context
capsule by hash and exact repository SHA, runs one allowlisted read-only
capability, and emits sealed artifact/usage receipts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from .contracts import ConfigurationError, RunConfig
from .runner import CapabilityRunner
from .operator_signal import build_operator_signal

TASK_SCHEMA = "krypton.task-spec.v1"
RESULT_SCHEMA = "krypton.super-worker-result.v1"
CONTEXT_SCHEMA = "studious.universal-data-plane.v1.context-pack"
ALLOWED_CAPABILITIES = {"C001", "C002", "C003", "C004", "C005", "C006", "C007", "C008", "C009"}
MAX_TASK_BYTES = 256 * 1024
MAX_CAPSULE_BYTES = 64 * 1024 * 1024
_SHA1 = re.compile(r"^[a-f0-9]{40}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class BridgeError(ValueError):
    """A fail-closed TaskSpec, context proof or worker refusal."""


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_safe_relative_path(value: str) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = PurePosixPath(value)
    windows_path = PureWindowsPath(value)
    return (
        not path.is_absolute()
        and not windows_path.is_absolute()
        and not windows_path.drive
        and ".." not in path.parts
    )


def validate_task_spec(raw: Any) -> dict[str, Any]:
    """Validate the proposed v1 contract; unknown fields fail closed."""
    if not isinstance(raw, dict):
        raise BridgeError("TaskSpec must be a JSON object")
    allowed = {
        "schema", "task_id", "goal_id", "coordinator", "worker_repo",
        "capability_id", "target_path", "symbol", "limits", "context_capsule",
    }
    required = {
        "schema", "task_id", "goal_id", "coordinator", "worker_repo",
        "capability_id", "target_path", "symbol", "limits",
    }
    unknown, missing = set(raw) - allowed, required - set(raw)
    if unknown:
        raise BridgeError(f"unknown TaskSpec fields: {sorted(unknown)}")
    if missing:
        raise BridgeError(f"missing TaskSpec fields: {sorted(missing)}")
    if raw["schema"] != TASK_SCHEMA:
        raise BridgeError(f"unsupported TaskSpec schema: {raw['schema']!r}")
    for field in ("task_id", "goal_id"):
        if not isinstance(raw[field], str) or not _ID.fullmatch(raw[field]):
            raise BridgeError(f"{field} must be a stable non-empty identifier")
    if raw["coordinator"] != "MINIATURE_INFERENCE":
        raise BridgeError("Miniature Inference must remain the sole coordinator")
    if raw["worker_repo"] != "BobIvans/super":
        raise BridgeError("worker_repo must identify the SUPER worker")
    capability = raw["capability_id"]
    if not isinstance(capability, str) or capability not in ALLOWED_CAPABILITIES:
        raise BridgeError(
            f"unsupported capability {capability!r}; only offline read-only "
            f"capabilities are enabled: {sorted(ALLOWED_CAPABILITIES)}"
        )
    target = raw["target_path"]
    if not isinstance(target, str) or not _is_safe_relative_path(target):
        raise BridgeError("target_path must be a safe workspace-relative path")
    symbol = raw["symbol"]
    if capability in {"C004", "C005"}:
        if not isinstance(symbol, str) or not symbol.isidentifier():
            raise BridgeError("C004 or C005 requires a valid identifier in symbol")
    elif symbol is not None:
        raise BridgeError("symbol is only valid for C004/C005")

    limits = raw["limits"]
    if not isinstance(limits, dict) or set(limits) != {"max_files", "max_file_bytes"}:
        raise BridgeError("limits must contain exactly max_files and max_file_bytes")
    if type(limits["max_files"]) is not int or not 1 <= limits["max_files"] <= 5_000:
        raise BridgeError("limits.max_files must be an integer from 1 to 5000")
    if (
        type(limits["max_file_bytes"]) is not int
        or not 1 <= limits["max_file_bytes"] <= 5_000_000
    ):
        raise BridgeError("limits.max_file_bytes must be an integer from 1 to 5000000")

    context = raw.get("context_capsule")
    if context is not None:
        if not isinstance(context, dict) or set(context) != {
            "provider", "repo_full_name", "repo_sha", "pack_sha256", "schema"
        }:
            raise BridgeError("context_capsule has an invalid shape")
        if context["provider"] != "STUDIOUS_PANCAKE":
            raise BridgeError("context provider must be STUDIOUS_PANCAKE")
        if context["repo_full_name"] != "BobIvans/studious-pancake":
            raise BridgeError("context source must be the canonical Studious repository")
        if not isinstance(context["repo_sha"], str) or not _SHA1.fullmatch(context["repo_sha"]):
            raise BridgeError("context_capsule.repo_sha must be a 40-character Git SHA")
        if not isinstance(context["pack_sha256"], str) or not _SHA256.fullmatch(context["pack_sha256"]):
            raise BridgeError("context_capsule.pack_sha256 must be a SHA-256 digest")
        if context["schema"] != CONTEXT_SCHEMA:
            raise BridgeError("unsupported Studious context capsule schema")

    return raw


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise BridgeError(f"duplicate JSON key in context capsule: {key}")
        result[key] = value
    return result


def verify_studious_capsule(path: Path, expected: dict[str, Any]) -> dict[str, Any]:
    """Verify an existing capsule; never build, refresh, fetch or execute source."""
    try:
        supplied = path.expanduser()
        if supplied.is_symlink():
            raise BridgeError("context capsule symlinks are not accepted")
        resolved = supplied.resolve(strict=True)
        if not resolved.is_file():
            raise BridgeError("context capsule must be a regular file")
        with resolved.open("rb") as handle:
            raw = handle.read(MAX_CAPSULE_BYTES + 1)
        if len(raw) > MAX_CAPSULE_BYTES:
            raise BridgeError("context capsule exceeds the size limit")
        bundle = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BridgeError(f"cannot read context capsule: {exc}") from exc
    if not isinstance(bundle, dict):
        raise BridgeError("context capsule root must be an object")

    declared = bundle.get("pack_sha256")
    if not isinstance(declared, str) or not _SHA256.fullmatch(declared):
        raise BridgeError("context capsule has no valid pack_sha256")
    unsigned = {key: value for key, value in bundle.items() if key != "pack_sha256"}
    actual = _sha256(json.dumps(unsigned, sort_keys=True, indent=1).encode("utf-8"))
    if actual != declared or declared != expected["pack_sha256"]:
        raise BridgeError("context capsule checksum differs from TaskSpec or file content")

    if bundle.get("schema") != CONTEXT_SCHEMA:
        raise BridgeError("unexpected context capsule schema")
    envelope = bundle.get("envelope")
    contents = bundle.get("contents")
    if not isinstance(envelope, dict) or not isinstance(contents, dict):
        raise BridgeError("context capsule envelope/contents are missing")
    if envelope.get("repo_sha") != expected["repo_sha"]:
        raise BridgeError("context capsule repo SHA differs from TaskSpec")
    freshness = envelope.get("freshness")
    if not isinstance(freshness, dict) or freshness.get("status") != "FRESH":
        raise BridgeError("context capsule is stale or lacks a FRESH proof")
    if envelope.get("status") not in {"FRESH", "BUDGET_LIMITED"}:
        raise BridgeError("context capsule status is not exportable")
    for source_path, source_text in contents.items():
        if not isinstance(source_path, str) or not _is_safe_relative_path(source_path):
            raise BridgeError("context capsule contains an unsafe source path")
        if not isinstance(source_text, str):
            raise BridgeError("context capsule source entries must be text")

    return {
        "status": "VERIFIED",
        "provider": "STUDIOUS_PANCAKE",
        "repo_full_name": expected["repo_full_name"],
        "repo_sha": expected["repo_sha"],
        "pack_sha256": declared,
        "source_refs": len(contents),
        "freshness": "FRESH",
        "auto_refresh": False,
    }


def describe_worker_capability() -> dict[str, Any]:
    """Return a stable descriptor for Miniature's capability registry adapter."""
    return {
        "schema": "krypton.worker-capability.v1",
        "worker_id": "SUPER_LOCAL_READ_ONLY",
        "worker_repo": "BobIvans/super",
        "coordinator": "MINIATURE_INFERENCE",
        "capabilities": sorted(ALLOWED_CAPABILITIES),
        "execution_modes": ["LOCAL_FIXTURE", "LOCAL_READ_ONLY"],
        "network_access": "DENY_BY_DEFAULT",
        "shell_execution": "NOT_GRANTED",
        "gpu_execution": "DISABLED",
        "workspace_mutation": "NOT_SUPPORTED",
        "external_side_effects": "NOT_SUPPORTED",
        "limitations": [
            "No coding-agent dispatch or patch application is implemented.",
            "Miniature remains the only task scheduler and approval authority.",
            "Studious context is verified and referenced, but not injected into a model prompt.",
            "Studious context must be pre-exported and is verified locally by SHA.",
        ],
    }


def execute_task_spec(
    raw_spec: Any,
    *,
    workspace: Path,
    capsule_path: Path | None = None,
) -> dict[str, Any]:
    """Execute one approved read-only local capability and return sealed receipts."""
    spec = validate_task_spec(raw_spec)
    expected_context = spec.get("context_capsule")
    if expected_context is not None:
        if capsule_path is None:
            raise BridgeError("TaskSpec requires --capsule with the pre-exported Studious pack")
        context_proof = verify_studious_capsule(capsule_path, expected_context)
    else:
        if capsule_path is not None:
            raise BridgeError("--capsule was supplied but TaskSpec has no context_capsule reference")
        context_proof = {"status": "NOT_PROVIDED"}

    try:
        config = RunConfig(
            capability_id=spec["capability_id"],
            workspace=workspace,
            target_path=spec["target_path"],
            symbol=spec["symbol"],
            max_files=spec["limits"]["max_files"],
            max_file_bytes=spec["limits"]["max_file_bytes"],
        )
        receipt = CapabilityRunner().run(config)
    except (ConfigurationError, OSError, ValueError) as exc:
        raise BridgeError(f"local worker refused TaskSpec: {exc}") from exc

    run = receipt.to_dict()
    artifact = run["artifact"]
    started = datetime.fromisoformat(receipt.started_at)
    finished = datetime.fromisoformat(receipt.finished_at)
    duration_ms = max(0, round((finished - started).total_seconds() * 1000))
    usage = {
        "schema": "krypton.usage-receipt.v1",
        "task_id": spec["task_id"],
        "run_id": receipt.run_id,
        "duration_ms": duration_ms,
        "capability_id": receipt.capability_id,
        "network_calls": 0,
        "gpu_seconds": 0,
        "provider_spend_usd": 0,
        "workspace_mutations": 0,
        "status": receipt.status.value,
        "measurement_note": "Offline adapter counters; no network, GPU, provider or workspace-write code path exists.",
    }
    payload: dict[str, Any] = {
        "schema": RESULT_SCHEMA,
        "task_id": spec["task_id"],
        "goal_id": spec["goal_id"],
        "coordinator": "MINIATURE_INFERENCE",
        "worker": describe_worker_capability(),
        "status": receipt.status.value,
        "context_proof": context_proof,
        "run_receipt": run,
        "artifact_receipt": {
            "schema": "krypton.artifact-receipt.v1",
            **artifact,
        },
        "usage_receipt": usage,
        "output": receipt.output,
    }
    payload["operator_signal"] = build_operator_signal(
        task_id=spec["task_id"],
        goal_id=spec["goal_id"],
        run_id=receipt.run_id,
        capability_id=receipt.capability_id,
        status=receipt.status.value,
        artifact_id=artifact["artifact_id"],
        artifact_sha256=artifact["sha256"],
        context_proof=context_proof,
    )
    payload["receipt_sha256"] = _sha256(_canonical(payload))
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-spec", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--capsule", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.task_spec.is_symlink():
            raise BridgeError("TaskSpec symlinks are not accepted")
        with args.task_spec.open("rb") as handle:
            task_bytes = handle.read(MAX_TASK_BYTES + 1)
        if len(task_bytes) > MAX_TASK_BYTES:
            raise BridgeError("TaskSpec exceeds the size limit")
        raw = json.loads(task_bytes.decode("utf-8"), object_pairs_hook=_unique_object)
        result = execute_task_spec(raw, workspace=args.workspace, capsule_path=args.capsule)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, BridgeError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
