"""Deterministic capacity estimation for bounded SUPER worker workloads.

This module simulates queue/resource use. It never launches agents, processes,
containers, GPUs, API calls, transactions or external side effects. Miniature
Inference remains the only production scheduler and dispatch authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Iterable, Sequence


class CapacityError(ValueError):
    """Invalid capacity profile or workload."""


class EffectClass(str, Enum):
    READ_ONLY = "READ_ONLY"
    LOCAL_SANDBOX = "LOCAL_SANDBOX"
    REPOSITORY_WRITE = "REPOSITORY_WRITE"
    PUBLISH = "PUBLISH"
    AD_SPEND = "AD_SPEND"
    WALLET_SIGN = "WALLET_SIGN"
    TRANSACTION_SEND = "TRANSACTION_SEND"


BLOCKED_EFFECTS = {
    EffectClass.PUBLISH,
    EffectClass.AD_SPEND,
    EffectClass.WALLET_SIGN,
    EffectClass.TRANSACTION_SEND,
}


@dataclass(frozen=True, slots=True)
class CapacityProfile:
    cpu_millicores: int
    ram_total_mb: int
    ram_reserved_mb: int = 0
    gpu_units: int = 0
    max_concurrency: int = 1
    budget_usd_micros: int = 0
    provider_rate_limit_per_minute: int | None = None

    def __post_init__(self) -> None:
        if type(self.cpu_millicores) is not int or self.cpu_millicores < 1:
            raise CapacityError("CPU_MILLICORES_INVALID")
        if type(self.ram_total_mb) is not int or self.ram_total_mb < 1:
            raise CapacityError("RAM_TOTAL_INVALID")
        if type(self.ram_reserved_mb) is not int or not 0 <= self.ram_reserved_mb < self.ram_total_mb:
            raise CapacityError("RAM_RESERVED_INVALID")
        for field in ("gpu_units", "max_concurrency", "budget_usd_micros"):
            value = getattr(self, field)
            if type(value) is not int or value < 0:
                raise CapacityError(f"{field.upper()}_INVALID")
        if self.max_concurrency < 1:
            raise CapacityError("MAX_CONCURRENCY_INVALID")
        if self.provider_rate_limit_per_minute is not None:
            if type(self.provider_rate_limit_per_minute) is not int or self.provider_rate_limit_per_minute < 1:
                raise CapacityError("RATE_LIMIT_INVALID")

    @property
    def available_ram_mb(self) -> int:
        return self.ram_total_mb - self.ram_reserved_mb


@dataclass(frozen=True, slots=True)
class WorkItem:
    item_id: str
    lane: str
    duration_ms: int
    cpu_millicores: int = 100
    ram_mb: int = 128
    gpu_units: int = 0
    estimated_cost_usd_micros: int = 0
    effect: EffectClass = EffectClass.READ_ONLY
    provider: str = "LOCAL"

    def __post_init__(self) -> None:
        if not self.item_id or len(self.item_id) > 128:
            raise CapacityError("ITEM_ID_INVALID")
        if not self.lane or len(self.lane) > 64:
            raise CapacityError("LANE_INVALID")
        for field in ("duration_ms", "cpu_millicores", "ram_mb", "gpu_units", "estimated_cost_usd_micros"):
            value = getattr(self, field)
            if type(value) is not int or value < 0:
                raise CapacityError(f"{field.upper()}_INVALID")
        if self.duration_ms < 1 or self.cpu_millicores < 1 or self.ram_mb < 1:
            raise CapacityError("WORK_ITEM_RESOURCE_OR_DURATION_INVALID")


@dataclass(frozen=True, slots=True)
class PlannedItem:
    item_id: str
    lane: str
    status: str
    start_ms: int | None
    finish_ms: int | None
    reason: str | None
    effect: str
    approval_required: bool
    estimated_cost_usd_micros: int


@dataclass(frozen=True, slots=True)
class CapacityReport:
    schema: str
    scheduler_owner: str
    simulation_only: bool
    dispatch_enabled: bool
    profile: dict[str, int | None]
    window_ms: int
    requested_items: int
    admitted_items: int
    blocked_items: int
    completed_within_window: int
    latest_finish_ms: int
    estimated_total_cost_usd_micros: int
    max_observed_concurrency: int
    feasible_within_window: bool
    items: tuple[PlannedItem, ...]

    def to_dict(self) -> dict:
        return {
            "schema": self.schema,
            "scheduler_owner": self.scheduler_owner,
            "simulation_only": self.simulation_only,
            "dispatch_enabled": self.dispatch_enabled,
            "profile": self.profile,
            "window_ms": self.window_ms,
            "requested_items": self.requested_items,
            "admitted_items": self.admitted_items,
            "blocked_items": self.blocked_items,
            "completed_within_window": self.completed_within_window,
            "latest_finish_ms": self.latest_finish_ms,
            "estimated_total_cost_usd_micros": self.estimated_total_cost_usd_micros,
            "max_observed_concurrency": self.max_observed_concurrency,
            "feasible_within_window": self.feasible_within_window,
            "items": [asdict(item) for item in self.items],
        }


def _earliest_start(
    item: WorkItem,
    active: list[tuple[int, WorkItem]],
    profile: CapacityProfile,
    current_ms: int,
) -> tuple[int | None, str | None]:
    if item.cpu_millicores > profile.cpu_millicores:
        return None, "CPU_REQUEST_EXCEEDS_PROFILE"
    if item.ram_mb > profile.available_ram_mb:
        return None, "RAM_REQUEST_EXCEEDS_PROFILE"
    if item.gpu_units > profile.gpu_units:
        return None, "GPU_REQUEST_EXCEEDS_PROFILE"
    if item.effect in BLOCKED_EFFECTS:
        return None, f"EFFECT_REQUIRES_SEPARATE_AUTHORITY:{item.effect.value}"

    candidate = current_ms
    while True:
        live = [(finish, other) for finish, other in active if finish > candidate]
        used_cpu = sum(other.cpu_millicores for _, other in live)
        used_ram = sum(other.ram_mb for _, other in live)
        used_gpu = sum(other.gpu_units for _, other in live)
        slots = len(live)
        fits = (
            slots < profile.max_concurrency
            and used_cpu + item.cpu_millicores <= profile.cpu_millicores
            and used_ram + item.ram_mb <= profile.available_ram_mb
            and used_gpu + item.gpu_units <= profile.gpu_units
        )
        if fits:
            return candidate, None
        next_finishes = [finish for finish, _ in live if finish > candidate]
        if not next_finishes:
            return None, "NO_RESOURCE_SLOT"
        candidate = min(next_finishes)


def plan_capacity(
    items: Sequence[WorkItem],
    profile: CapacityProfile,
    *,
    window_ms: int = 3_600_000,
) -> CapacityReport:
    """Greedy deterministic packing estimate. Does not perform dispatch or I/O."""
    if type(window_ms) is not int or window_ms < 1:
        raise CapacityError("WINDOW_MS_INVALID")
    if len(items) > 100_000:
        raise CapacityError("WORKLOAD_TOO_LARGE")
    ids = [item.item_id for item in items]
    if len(set(ids)) != len(ids):
        raise CapacityError("DUPLICATE_ITEM_ID")

    planned: list[PlannedItem] = []
    active: list[tuple[int, WorkItem]] = []
    provider_starts: dict[tuple[str, int], int] = {}
    total_cost = 0
    admitted = 0
    completed = 0
    max_active = 0
    latest_finish = 0

    # Place each task at the earliest resource slot from t=0. Existing work may
    # run concurrently; this is a deterministic packing estimate, not dispatch.
    for item in items:
        candidate_ms = 0
        start: int | None = None
        reason: str | None = None
        while True:
            start, reason = _earliest_start(item, active, profile, candidate_ms)
            if reason is not None or start is None:
                break
            # A budget-rejected item must not consume a provider rate-limit slot.
            if total_cost + item.estimated_cost_usd_micros > profile.budget_usd_micros:
                reason = "BUDGET_EXCEEDED"
                break
            if profile.provider_rate_limit_per_minute is None:
                break
            bucket = start // 60_000
            key = (item.provider, bucket)
            used = provider_starts.get(key, 0)
            if used < profile.provider_rate_limit_per_minute:
                provider_starts[key] = used + 1
                break
            candidate_ms = (bucket + 1) * 60_000
        if reason is not None or start is None:
            planned.append(PlannedItem(
                item.item_id, item.lane, "BLOCKED", None, None, reason,
                item.effect.value, item.effect is EffectClass.REPOSITORY_WRITE,
                item.estimated_cost_usd_micros
            ))
            continue

        finish = start + item.duration_ms
        total_cost += item.estimated_cost_usd_micros
        admitted += 1
        latest_finish = max(latest_finish, finish)
        active_at_start = [(end, other) for end, other in active if end > start]
        max_active = max(max_active, len(active_at_start) + 1)
        if finish <= window_ms:
            completed += 1
        planned.append(PlannedItem(
            item.item_id, item.lane, "PLANNED", start, finish, None,
            item.effect.value, item.effect is EffectClass.REPOSITORY_WRITE,
            item.estimated_cost_usd_micros
        ))
        active.append((finish, item))

    return CapacityReport(
        schema="super.capacity-plan.v1",
        scheduler_owner="MINIATURE_INFERENCE",
        simulation_only=True,
        dispatch_enabled=False,
        profile={
            "cpu_millicores": profile.cpu_millicores,
            "ram_total_mb": profile.ram_total_mb,
            "ram_reserved_mb": profile.ram_reserved_mb,
            "available_ram_mb": profile.available_ram_mb,
            "gpu_units": profile.gpu_units,
            "max_concurrency": profile.max_concurrency,
            "budget_usd_micros": profile.budget_usd_micros,
            "provider_rate_limit_per_minute": profile.provider_rate_limit_per_minute,
        },
        window_ms=window_ms,
        requested_items=len(items),
        admitted_items=admitted,
        blocked_items=len(items) - admitted,
        completed_within_window=completed,
        latest_finish_ms=latest_finish,
        estimated_total_cost_usd_micros=total_cost,
        max_observed_concurrency=max_active,
        feasible_within_window=admitted == len(items) and completed == len(items),
        items=tuple(planned),
    )


def homogeneous_target_capacity(
    profile: CapacityProfile,
    *,
    duration_ms: int,
    cpu_millicores: int,
    ram_mb: int,
    gpu_units: int,
    window_ms: int = 3_600_000,
) -> dict[str, int | bool]:
    """Upper-bound estimate for identical logical jobs; never a runtime promise."""
    if min(duration_ms, cpu_millicores, ram_mb) < 1 or min(gpu_units, window_ms) < 0:
        raise CapacityError("TARGET_DEMAND_INVALID")
    probe = WorkItem(
        item_id="capacity-probe",
        lane="SIMULATION",
        duration_ms=duration_ms,
        cpu_millicores=cpu_millicores,
        ram_mb=ram_mb,
        gpu_units=gpu_units,
    )
    _, reason = _earliest_start(probe, [], profile, 0)
    if reason:
        return {"estimated_parallel_slots": 0, "max_items_in_window": 0, "feasible": False}
    cpu_slots = profile.cpu_millicores // cpu_millicores
    ram_slots = profile.available_ram_mb // ram_mb
    gpu_slots = profile.max_concurrency if gpu_units == 0 else profile.gpu_units // gpu_units
    slots = min(profile.max_concurrency, cpu_slots, ram_slots, gpu_slots)
    jobs_per_slot = window_ms // duration_ms
    maximum = slots * jobs_per_slot
    return {
        "estimated_parallel_slots": slots,
        "max_items_in_window": maximum,
        "feasible": maximum >= 1,
    }
