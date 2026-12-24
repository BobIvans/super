"""Non-authorizing structural preflight for Miniature ChangeIntent/TaskGrant pairs.

This module deliberately does not verify Ed25519 signatures, query Miniature's
EventStore, check nonce replay/revocation state, or authorize dispatch. It only
checks that two supplied records are internally bound and remain within the
current zero-provider-spend / zero-GPU grant envelope. A successful result is
always STRUCTURALLY_BOUND_UNAUTHENTICATED and must never enable mutation.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any, Mapping


class AuthorityPreflightError(ValueError):
    """Raised when a ChangeIntent/TaskGrant pair is structurally inconsistent."""


_INTENT_SCHEMA = "krypton.change-intent.v1"
_GRANT_SCHEMA = "krypton.task-grant.v1"
_WORKER_REPO = "BobIvans/super"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_SHA1 = re.compile(r"^[a-f0-9]{40}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_SIGNATURE = re.compile(r"^[A-Za-z0-9_-]{80,100}$")
_OPERATIONS = {"REPO_READ", "PATCH_PROPOSE", "WORKTREE_WRITE", "TEST_RUN"}

_INTENT_REQUIRED = {
    "schema", "intent_id", "revision", "task_id", "goal_id", "source_refs",
    "objective", "repository", "permitted_paths", "requested_operations",
    "acceptance_criteria", "required_tests", "exclusions", "risk_class",
    "approval", "created_at",
}
_INTENT_OPTIONAL = {"previous_revision_sha256", "original_request"}
_GRANT_FIELDS = {
    "schema", "grant_id", "task_id", "goal_id", "issuer", "audience",
    "worker_repo", "change_intent_sha256", "repository", "scopes",
    "allowed_paths", "limits", "issued_at", "expires_at", "nonce",
    "revocation_epoch", "signature",
}
_LIMIT_FIELDS = {
    "max_files", "max_diff_lines", "max_runtime_seconds", "max_model_tokens",
    "max_provider_spend_usd", "max_gpu_seconds",
}


def _require_object(value: Any, label: str, expected: set[str]) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise AuthorityPreflightError(f"{label} must be an object")
    keys = set(value)
    missing = expected - keys
    unknown = keys - expected
    if missing or unknown:
        raise AuthorityPreflightError(
            f"{label} fields mismatch; missing={sorted(missing)}, unknown={sorted(unknown)}"
        )
    return value


def _require_fields(
    value: Any, label: str, required: set[str], optional: set[str] | None = None
) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise AuthorityPreflightError(f"{label} must be an object")
    optional = optional or set()
    keys = set(value)
    missing = required - keys
    unknown = keys - required - optional
    if missing or unknown:
        raise AuthorityPreflightError(
            f"{label} fields mismatch; missing={sorted(missing)}, unknown={sorted(unknown)}"
        )
    return value


def _identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise AuthorityPreflightError(f"{label} must be a stable identifier")
    return value


def _safe_path(value: Any, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or "\\" in value
        or any(ord(char) < 32 for char in value)
    ):
        raise AuthorityPreflightError(f"{label} must be a safe relative path")
    posix = PurePosixPath(value)
    windows = PureWindowsPath(value)
    segments = value.split("/")
    if (
        posix.is_absolute()
        or windows.is_absolute()
        or windows.drive
        or any(segment in {".", ".."} for segment in segments)
    ):
        raise AuthorityPreflightError(f"{label} must be a safe relative path")
    return value


def _timestamp(value: Any, label: str) -> datetime:
    if not isinstance(value, str):
        raise AuthorityPreflightError(f"{label} must be an RFC3339 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AuthorityPreflightError(f"{label} must be an RFC3339 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise AuthorityPreflightError(f"{label} must include a timezone")
    return parsed


def _unique_strings(value: Any, label: str, *, non_empty: bool = True) -> list[str]:
    if not isinstance(value, list) or (non_empty and not value):
        raise AuthorityPreflightError(f"{label} must be a {'non-empty ' if non_empty else ''}list")
    if any(not isinstance(item, str) or not item for item in value):
        raise AuthorityPreflightError(f"{label} must contain non-empty strings")
    if len(set(value)) != len(value):
        raise AuthorityPreflightError(f"{label} must not contain duplicates")
    return value


def preflight_authority_binding(
    change_intent: Any,
    task_grant: Any,
    *,
    expected_change_intent_sha256: str,
    trusted_now: datetime,
) -> dict[str, Any]:
    """Check record binding without authenticating or authorizing the grant.

    The expected digest must come from Miniature's canonical EventStore or
    artifact receipt. This function does not recalculate a JSON canonicalization
    hash and does not treat an approval string as proof. `trusted_now` must be
    supplied from Miniature's trusted clock, not the TaskGrant payload. This
    helper cannot establish clock trust or authorize execution.
    """
    if (
        not isinstance(trusted_now, datetime)
        or trusted_now.tzinfo is None
        or trusted_now.utcoffset() is None
    ):
        raise AuthorityPreflightError(
            "trusted_now must be a timezone-aware datetime"
        )

    if not isinstance(expected_change_intent_sha256, str) or not _SHA256.fullmatch(
        expected_change_intent_sha256
    ):
        raise AuthorityPreflightError("expected ChangeIntent SHA-256 is invalid")

    intent = _require_fields(
        change_intent, "ChangeIntent", _INTENT_REQUIRED, _INTENT_OPTIONAL
    )
    grant = _require_object(task_grant, "TaskGrant", _GRANT_FIELDS)

    if intent["schema"] != _INTENT_SCHEMA:
        raise AuthorityPreflightError("unsupported ChangeIntent schema")
    if grant["schema"] != _GRANT_SCHEMA:
        raise AuthorityPreflightError("unsupported TaskGrant schema")
    intent_id = _identifier(intent["intent_id"], "ChangeIntent intent_id")
    grant_id = _identifier(grant["grant_id"], "TaskGrant grant_id")

    if type(intent["revision"]) is not int or intent["revision"] < 1:
        raise AuthorityPreflightError("ChangeIntent revision must be a positive integer")
    for field in ("task_id", "goal_id"):
        intent_value = _identifier(intent[field], f"ChangeIntent {field}")
        grant_value = _identifier(grant[field], f"TaskGrant {field}")
        if intent_value != grant_value:
            raise AuthorityPreflightError(f"ChangeIntent/TaskGrant {field} mismatch")

    if grant["issuer"] != "MINIATURE_INFERENCE":
        raise AuthorityPreflightError("TaskGrant issuer must be Miniature Inference")
    if grant["audience"] != "SUPER_WORKER" or grant["worker_repo"] != _WORKER_REPO:
        raise AuthorityPreflightError("TaskGrant audience/worker repository mismatch")
    if grant["change_intent_sha256"] != expected_change_intent_sha256:
        raise AuthorityPreflightError("TaskGrant ChangeIntent digest mismatch")

    intent_repo = _require_object(
        intent["repository"], "ChangeIntent repository", {"full_name", "base_sha"}
    )
    grant_repo = _require_object(
        grant["repository"], "TaskGrant repository", {"full_name", "base_sha"}
    )
    if intent_repo != grant_repo:
        raise AuthorityPreflightError("ChangeIntent/TaskGrant repository or base SHA mismatch")
    if not isinstance(intent_repo["full_name"], str) or not re.fullmatch(
        r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", intent_repo["full_name"]
    ):
        raise AuthorityPreflightError("repository full_name is invalid")
    if not isinstance(intent_repo["base_sha"], str) or not _SHA1.fullmatch(
        intent_repo["base_sha"]
    ):
        raise AuthorityPreflightError("repository base_sha is invalid")

    approval = _require_fields(
        intent["approval"],
        "ChangeIntent approval",
        {"state", "approval_event_ref"},
        {"approved_at", "approved_by"},
    )
    if approval["state"] != "APPROVED":
        raise AuthorityPreflightError("ChangeIntent is not marked APPROVED")
    if not isinstance(approval["approval_event_ref"], str) or not approval[
        "approval_event_ref"
    ].strip():
        raise AuthorityPreflightError("ChangeIntent approval event reference is missing")

    permitted = _unique_strings(intent["permitted_paths"], "permitted_paths")
    allowed = _unique_strings(grant["allowed_paths"], "allowed_paths")
    permitted_paths = {_safe_path(path, "permitted path") for path in permitted}
    allowed_paths = {_safe_path(path, "allowed path") for path in allowed}
    if not allowed_paths.issubset(permitted_paths):
        raise AuthorityPreflightError("TaskGrant paths exceed ChangeIntent permitted paths")

    requested = _unique_strings(intent["requested_operations"], "requested_operations")
    scopes = _unique_strings(grant["scopes"], "scopes")
    if not set(requested).issubset(_OPERATIONS) or not set(scopes).issubset(_OPERATIONS):
        raise AuthorityPreflightError("requested_operations/scopes contain an unknown operation")
    if not set(scopes).issubset(set(requested)):
        raise AuthorityPreflightError("TaskGrant scopes exceed ChangeIntent requested operations")

    limits = _require_object(grant["limits"], "TaskGrant limits", _LIMIT_FIELDS)
    integer_ranges = {
        "max_files": (1, 100),
        "max_diff_lines": (1, 2000),
        "max_runtime_seconds": (1, 900),
        "max_model_tokens": (0, 2_000_000),
        "max_gpu_seconds": (0, 0),
    }
    for field, (minimum, maximum) in integer_ranges.items():
        value = limits[field]
        if type(value) is not int or not minimum <= value <= maximum:
            raise AuthorityPreflightError(f"TaskGrant {field} is outside the permitted range")
    spend = limits["max_provider_spend_usd"]
    if isinstance(spend, bool) or not isinstance(spend, (int, float)) or spend != 0:
        raise AuthorityPreflightError("TaskGrant provider spend must remain zero")

    issued_at = _timestamp(grant["issued_at"], "TaskGrant issued_at")
    expires_at = _timestamp(grant["expires_at"], "TaskGrant expires_at")
    if expires_at <= issued_at:
        raise AuthorityPreflightError("TaskGrant expires_at must be later than issued_at")
    if issued_at > trusted_now:
        raise AuthorityPreflightError("TaskGrant issued_at is in the future")
    if expires_at <= trusted_now:
        raise AuthorityPreflightError("TaskGrant is expired at trusted_now")
    nonce = grant["nonce"]
    if not isinstance(nonce, str) or not _SHA256.fullmatch(nonce):
        raise AuthorityPreflightError("TaskGrant nonce must be a 64-character hex value")
    if type(grant["revocation_epoch"]) is not int or grant["revocation_epoch"] < 0:
        raise AuthorityPreflightError("TaskGrant revocation_epoch must be a non-negative integer")

    signature = _require_object(
        grant["signature"], "TaskGrant signature", {"algorithm", "key_id", "value"}
    )
    if signature["algorithm"] != "Ed25519":
        raise AuthorityPreflightError("TaskGrant signature algorithm must be Ed25519")
    _identifier(signature["key_id"], "TaskGrant signature key_id")
    if not isinstance(signature["value"], str) or not _SIGNATURE.fullmatch(
        signature["value"]
    ):
        raise AuthorityPreflightError("TaskGrant signature value has an invalid shape")

    return {
        "status": "STRUCTURALLY_BOUND_UNAUTHENTICATED",
        "authorization": False,
        "signature_verified": False,
        "nonce_replay_checked": False,
        "revocation_checked": False,
        "dispatch_allowed": False,
        "intent_id": intent_id,
        "grant_id": grant_id,
        "task_id": intent["task_id"],
        "goal_id": intent["goal_id"],
        "repository": intent_repo["full_name"],
        "base_sha": intent_repo["base_sha"],
        "allowed_path_count": len(allowed_paths),
        "scope_count": len(scopes),
        "provider_spend_usd": 0,
        "gpu_seconds": 0,
    }
