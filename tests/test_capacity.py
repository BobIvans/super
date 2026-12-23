from __future__ import annotations
import unittest

from super_capabilities.capacity import (
    CapacityError, CapacityProfile, EffectClass, WorkItem,
    homogeneous_target_capacity, plan_capacity,
)


class CapacityPlannerTests(unittest.TestCase):
    def profile(self, **overrides):
        values = dict(cpu_millicores=8000, ram_total_mb=16_384, ram_reserved_mb=2_048,
                      gpu_units=4, max_concurrency=16, budget_usd_micros=0)
        values.update(overrides)
        return CapacityProfile(**values)

    def test_simulates_one_thousand_read_only_tasks_without_dispatch(self):
        items = [WorkItem(f"task-{i}", "RESEARCH", 10_000, 100, 128, 0) for i in range(1000)]
        result = plan_capacity(items, self.profile(), window_ms=3_600_000)
        self.assertEqual(result.requested_items, 1000)
        self.assertEqual(result.admitted_items, 1000)
        self.assertTrue(result.feasible_within_window)
        self.assertTrue(result.simulation_only)
        self.assertFalse(result.dispatch_enabled)
        self.assertEqual(result.scheduler_owner, "MINIATURE_INFERENCE")
        self.assertLessEqual(result.max_observed_concurrency, 16)

    def test_four_gpu_profile_is_a_capacity_input_not_a_gpu_launch(self):
        result = homogeneous_target_capacity(
            self.profile(), duration_ms=60_000, cpu_millicores=1000,
            ram_mb=2048, gpu_units=1, window_ms=3_600_000
        )
        self.assertEqual(result["estimated_parallel_slots"], 4)
        self.assertTrue(result["feasible"])

    def test_ram_reserve_limits_admission(self):
        profile = self.profile(cpu_millicores=4000, ram_total_mb=4096,
                               ram_reserved_mb=3072, gpu_units=0, max_concurrency=8)
        items = [WorkItem(f"task-{i}", "CODE", 1000, 1000, 768) for i in range(3)]
        result = plan_capacity(items, profile)
        self.assertLessEqual(result.max_observed_concurrency, 1)
        self.assertTrue(result.feasible_within_window)

    def test_provider_rate_limit_is_enforced_per_minute_bucket(self):
        profile = self.profile(provider_rate_limit_per_minute=2, max_concurrency=16)
        items = [WorkItem(f"request-{i}", "INFERENCE", 1000, provider="gemini") for i in range(5)]
        result = plan_capacity(items, profile, window_ms=180_000)
        starts = [item.start_ms for item in result.items if item.status == "PLANNED"]
        self.assertEqual(starts, [0, 0, 60_000, 60_000, 120_000])

    def test_different_providers_have_independent_rate_buckets(self):
        profile = self.profile(provider_rate_limit_per_minute=1, max_concurrency=16)
        items = [WorkItem("a", "INFERENCE", 1000, provider="provider-a"),
                 WorkItem("b", "INFERENCE", 1000, provider="provider-b")]
        result = plan_capacity(items, profile)
        self.assertEqual([x.start_ms for x in result.items], [0, 0])

    def test_paid_work_stays_blocked_when_budget_is_zero(self):
        item = WorkItem("paid", "INFERENCE", 1000, estimated_cost_usd_micros=1)
        result = plan_capacity([item], self.profile())
        self.assertEqual(result.items[0].reason, "BUDGET_EXCEEDED")
        self.assertEqual(result.estimated_total_cost_usd_micros, 0)

    def test_budget_blocked_item_does_not_consume_provider_rate_slot(self):
        profile = self.profile(provider_rate_limit_per_minute=1, max_concurrency=16)
        items = [
            WorkItem("paid", "INFERENCE", 1000, estimated_cost_usd_micros=1, provider="gemini"),
            WorkItem("free", "INFERENCE", 1000, estimated_cost_usd_micros=0, provider="gemini"),
        ]
        result = plan_capacity(items, profile)
        self.assertEqual(result.items[0].status, "BLOCKED")
        self.assertEqual(result.items[0].reason, "BUDGET_EXCEEDED")
        self.assertEqual(result.items[1].status, "PLANNED")
        self.assertEqual(result.items[1].start_ms, 0)
        self.assertEqual(result.estimated_total_cost_usd_micros, 0)

    def test_publish_ads_and_web3_send_require_external_authority(self):
        for effect in (EffectClass.PUBLISH, EffectClass.AD_SPEND,
                       EffectClass.WALLET_SIGN, EffectClass.TRANSACTION_SEND):
            result = plan_capacity(
                [WorkItem(effect.value, "EFFECT", 1000, effect=effect)],
                self.profile(budget_usd_micros=1_000_000)
            )
            self.assertEqual(result.items[0].status, "BLOCKED")
            self.assertIn("EFFECT_REQUIRES_SEPARATE_AUTHORITY", result.items[0].reason)

    def test_single_work_item_larger_than_ram_cpu_or_gpu_is_blocked(self):
        cases = [
            WorkItem("ram", "CODE", 1000, ram_mb=20_000),
            WorkItem("cpu", "CODE", 1000, cpu_millicores=9000),
            WorkItem("gpu", "MEDIA", 1000, gpu_units=5),
        ]
        for item in cases:
            result = plan_capacity([item], self.profile())
            self.assertEqual(result.items[0].status, "BLOCKED")

    def test_duplicate_ids_and_invalid_capacity_rejected(self):
        with self.assertRaises(CapacityError):
            plan_capacity([WorkItem("same", "CODE", 1000), WorkItem("same", "CODE", 1000)], self.profile())
        with self.assertRaises(CapacityError):
            self.profile(ram_reserved_mb=20_000)

    def test_repository_write_requires_approval_flag(self):
        result = plan_capacity(
            [WorkItem("patch", "CODE", 1000, effect=EffectClass.REPOSITORY_WRITE)],
            self.profile()
        )
        self.assertTrue(result.items[0].approval_required)
        self.assertFalse(result.dispatch_enabled)

    def test_one_hour_estimate_does_not_claim_one_thousand_agents_are_running(self):
        result = homogeneous_target_capacity(
            self.profile(), duration_ms=120_000, cpu_millicores=1000,
            ram_mb=2048, gpu_units=0, window_ms=3_600_000
        )
        # 14,336 MiB usable RAM / 2,048 MiB per task = 7 slots.
        self.assertEqual(result["estimated_parallel_slots"], 7)
        self.assertEqual(result["max_items_in_window"], 7 * 30)
        self.assertEqual(result["max_items_in_window"], 210)

    def test_window_must_be_positive(self):
        with self.assertRaises(CapacityError):
            plan_capacity([], self.profile(), window_ms=0)


if __name__ == "__main__":
    unittest.main()
