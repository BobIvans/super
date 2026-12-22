"""Operator-attention hints for Miniature; never a notification or scheduler.

SUPER emits a small, deterministic, evidence-linked signal alongside each worker
result. Miniature decides whether to speak it, show it in the workbench, or keep
it in PR/task history. This module has no queue, event store, voice output,
network client, or authorization behavior.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

_SIGNAL_SCHEMA = "krypton.operator-signal.v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_SHA1 = re.compile(r"^[a-f0-9]{40}$")
_STATUSES = {"PASS", "FAIL", "BLOCKED", "NEEDS_REVIEW"}


class OperatorSignalError(ValueError):
    """Raised when a worker result cannot form a safe operator signal."""


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def build_operator_signal(
    *,
    task_id: str,
    goal_id: str,
    run_id: str,
    capability_id: str,
    status: str,
    artifact_id: str,
    artifact_sha256: str,
    context_proof: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a bounded hint that Miniature may route under its own policy.

    Only stable identifiers, status and evidence hashes are included. No raw
    user thought, retrieved source text, model output or arbitrary worker prose
    is copied into the voice summary. SUPER never marks a normal review-ready
    result as a voice candidate: only Miniature can elevate an event to speech
    after applying owner-decision, urgency, milestone, quiet-hours and session
    policy.
    """
    for field, value in (
        ("task_id", task_id),
        ("goal_id", goal_id),
        ("run_id", run_id),
        ("artifact_id", artifact_id),
    ):
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise OperatorSignalError(f"{field} must be a stable identifier")
    if capability_id not in {"C001", "C002", "C003", "C004", "C005", "C006", "C007", "C008", "C009"}:
        raise OperatorSignalError("unsupported capability_id")
    if status not in _STATUSES:
        raise OperatorSignalError("unsupported worker status")
    if not isinstance(artifact_sha256, str) or not _SHA256.fullmatch(artifact_sha256):
        raise OperatorSignalError("artifact_sha256 must be a SHA-256 digest")

    proof = context_proof or {"status": "NOT_PROVIDED"}
    if not isinstance(proof, dict):
        raise OperatorSignalError("context_proof must be an object")
    context_sha = proof.get("repo_sha")
    pack_sha = proof.get("pack_sha256")
    if context_sha is not None and (
        not isinstance(context_sha, str) or not _SHA1.fullmatch(context_sha)
    ):
        raise OperatorSignalError("context_proof.repo_sha is invalid")
    if pack_sha is not None and (
        not isinstance(pack_sha, str) or not _SHA256.fullmatch(pack_sha)
    ):
        raise OperatorSignalError("context_proof.pack_sha256 is invalid")

    if status == "PASS":
        event_type = "WORKER_RESULT_READY"
        attention = "ROUTINE"
        priority = 0
        surface = "WORKBENCH"
        voice_candidate = False
        action = "OPEN_ARTIFACT"
        summary = f"SUPER completed task {task_id} successfully."
    elif status == "NEEDS_REVIEW":
        event_type = "WORKER_REVIEW_READY"
        attention = "IMPORTANT"
        priority = 2
        surface = "WORKBENCH"
        voice_candidate = False
        action = "REVIEW_ARTIFACT"
        summary = f"SUPER task {task_id} is ready for review."
    else:
        event_type = "WORKER_FAILED" if status == "FAIL" else "WORKER_BLOCKED"
        attention = "URGENT"
        priority = 3
        surface = "VOICE_CANDIDATE"
        voice_candidate = True
        action = "INSPECT_FAILURE"
        summary = f"SUPER task {task_id} needs attention: {status.lower()}."

    unsigned: dict[str, Any] = {
        "schema": _SIGNAL_SCHEMA,
        "signal_id": "signal_" + hashlib.sha256(
            f"{task_id}:{run_id}:{status}".encode("utf-8")
        ).hexdigest()[:24],
        "task_id": task_id,
        "goal_id": goal_id,
        "run_id": run_id,
        "worker_repo": "BobIvans/super",
        "event_type": event_type,
        "status": status,
        "attention_level": attention,
        "priority": priority,
        "recommended_surface": surface,
        "voice_candidate": voice_candidate,
        "recommended_action": action,
        "requires_owner_decision": False,
        "voice_summary": summary,
        "evidence": {
            "capability_id": capability_id,
            "artifact_id": artifact_id,
            "artifact_sha256": artifact_sha256,
            "context_status": proof.get("status", "NOT_PROVIDED"),
            "context_repo_sha": context_sha,
            "context_pack_sha256": pack_sha,
        },
        "routing_authority": "MINIATURE_POLICY_ONLY",
    }
    return {**unsigned, "signal_sha256": hashlib.sha256(_canonical(unsigned)).hexdigest()}
