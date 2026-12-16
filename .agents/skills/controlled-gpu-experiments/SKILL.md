---
name: controlled-gpu-experiments
description: Run reproducible inference and agent-swarm experiments through a central Experiment Registry, exclusive TP4 GPU Lease Controller and Benchmark Runner.
---

# Controlled GPU Experiments Skill

## Non-negotiable hardware rule

For the initial target, four MI300X cards are one TP4 lease. One controller owns all devices for one isolated GPU experiment. No worker agent may bypass the controller or launch an independent benchmark process.

Many agent requests may run concurrently through one endpoint as a declared swarm workload. That is not the same as several benchmark processes competing for the cards.

## Experiment Registry

The registry is the durable source of truth for experiment state. It stores metadata, state transitions and artifact references; raw logs, traces and large profiles live in immutable artifact storage.

Each experiment must include:
- stable experiment_id and parent hypothesis_id;
- objective, expected mechanism, primary metric and falsification rule;
- owner, priority, dependency list and current status;
- baseline runtime manifest and candidate manifest/diff;
- compatibility evidence and target scope;
- workload_trace_id/hash, test profile and concurrency;
- CPU/GPU resource request and time budget;
- static-test, correctness and quality gates;
- rollback reference and reviewer assignment;
- linked run IDs, raw artifact IDs and decision record.

### Lifecycle

`DISCOVERED → DESIGNED → PREPARING → STATIC_CHECKED → READY_FOR_GPU → GPU_QUEUED → LEASED → RUNNING → ANALYZING → REVIEW_PENDING → PROMOTION_READY → PROMOTED`

Terminal or holding states: `REJECTED`, `BLOCKED`, `CANCELLED`, `QUARANTINED`.

Every transition is an append-only event with actor, timestamp, prior state, new state, reason and artifact references. State updates use compare-and-swap/version checks. A failed run is retained and linked to its hypothesis; never overwrite it with a later attempt.

## GPU Lease Controller

The controller is the only service allowed to grant GPU execution.

### Lease requirements

- Acquire the full expected device set atomically; for this target, all four MI300X devices.
- Bind the lease to one experiment_id, run_id, candidate image/config and runtime manifest.
- Assign a monotonically increasing fencing token/lease epoch. The runner must present the current token before launch and before publishing results.
- Record device UUIDs, host ID, driver/runtime fingerprint, owner, acquired_at, heartbeat_at, expiry_at and state.
- Require heartbeat while a process is active. A lease timeout marks the owner suspect; it does not immediately free devices if a benchmark process may still be alive.
- Reconcile OS/GPU process state, terminate only under the run's declared abort policy, and release only after cleanup is verified.
- Keep a durable audit trail for acquisition, heartbeat, timeout, abort and release.
- Never grant a second isolated lease while the first is active, suspect or unreconciled.

Use one authoritative locking mechanism (for example a transactional database row/advisory lock). Redis may distribute work notifications, but must not become a second competing lock authority. The monotonically increasing fencing token prevents a stale worker from launching after a lease has moved on.

### Lease states

`FREE → REQUESTED → ACQUIRED → RUNNING → STOPPING → RELEASED`

Exception states: `HEARTBEAT_LOST`, `RECONCILING`, `QUARANTINED`. A timeout or controller restart moves through reconciliation; never assume the GPUs are free.

### Admission and fairness

Rank ready runs by P0-P4 priority, expected information gain per GPU-minute, dependency impact, queue age and repeatability. Reserve enough time for baseline verification and final confirmation. Do not let one candidate family monopolize the window. Reorder queued work only before it starts; preserve a run's measurement conditions once started.

## Benchmark Runner

The runner executes a fixed, declarative run manifest. It is not an autonomous shell with unrestricted repository, network or production permissions.

### Execution stages

1. **Validate:** verify current fencing token, device set, clean process state, image digest, model revision, trace hash and required artifacts.
2. **Stage:** load or mount the immutable candidate image, config, model and workload. Pre-stage large artifacts before the lease when possible.
3. **Fingerprint:** capture GPU UUID/SKU, clocks, topology, driver, ROCm, kernel, framework, host RAM/NUMA and environment.
4. **Preflight:** run health, memory-fit, tokenizer, tool-call and required correctness smoke checks.
5. **Warm up:** apply a declared warmup protocol; do not mix warmup samples with measured samples.
6. **Measure:** replay the fixed workload and concurrency profile; capture raw request events, prefill/decode, latency, throughput, memory, power/thermal and failures.
7. **Verify quality:** run task-level checks, patch tests, tool result assertions and independent quality evaluation.
8. **Finalize:** flush telemetry, save command lines/configs/logs/profiles, compute summary statistics and content hashes.
9. **Cleanup:** stop processes, verify device release, close the lease and mark the run complete or failed.
10. **Compare:** link the paired baseline and candidate, calculate deltas and uncertainty, then publish an analysis artifact.

The runner must fail closed if the lease is invalid, an artifact hash changes or the environment does not match the manifest.

## Measurement protocol

- Use the same model/checkpoint, runtime image, host, workload trace, input/output distribution, concurrency, warmup and metric definitions for each comparison.
- Change one primary variable at a time for initial attribution. Test pairwise interactions only after individual candidates pass.
- Run a short smoke/screen first. Repeat finalists at least three times; use more repetitions if variance or the promotion risk requires it.
- Randomize or pair the order of baseline/candidate measurements where practical. Re-run the baseline after driver, image, model, host or major temperature/environment changes.
- Separate synthetic microbenchmarks from real agent traces. Synthetic acceptance or tokens are not real task goodput.
- Report per-GPU, per-replica and per-workflow metrics separately.
- Keep prefill and decode throughput distinct; report total aggregate output tok/s and task-level goodput separately.
- Preserve p50/p95/p99, error/retry rate, starvation, HBM/KV, Engram/host RAM and bandwidth pressure.

At minimum, capture:
- TTFT and TPOT/ITL;
- prompt/prefill tok/s and output/decode tok/s;
- concurrent sequences and queue depth;
- completed requests and successful workflows/hour;
- verified tasks/hour and accepted patches/hour;
- quality/acceptance rate, invalid results and retries;
- HBM, KV bytes/tokens, fragmentation and cache hits;
- host RAM/bandwidth, offload traffic and storage I/O;
- GPU utilization, clocks, power/temperature and throttling where available.

## One-window operating mode

Before the GPU window, all agents prepare candidate builds, CPU tests, configurations, traces, acceptance tests and experiment cards in parallel. On hardware activation:
1. inventory/fingerprint the node;
2. run the immutable baseline and correctness suite;
3. perform short P0/P1 candidate smokes;
4. screen the ready queue by expected information gain per GPU-minute;
5. repeat only promising candidates;
6. test pairwise interactions among winners;
7. run the realistic multi-agent stress trace through the single endpoint;
8. confirm the best combination against the baseline;
9. produce the immutable serving manifest and rollback package.

While one GPU run executes, CPU/control-plane agents analyze its artifacts, prepare the next image, inspect logs, update tests and review the next candidate. They may not submit another GPU load. Keep the runner fed with pre-staged work to avoid idle gaps.

## Production boundary

The benchmark controller may operate a dedicated experimental runtime. It must not secretly patch or restart a live production runtime. When there is only one TP4 replica, switching a candidate requires an explicit maintenance window or an independently proven safe rollout strategy. No blue/green claim is valid without a second full replica. All promoted candidates retain the prior known-good manifest and a tested rollback path.


## Continuous co-evolution and causal-comparison rules

A running swarm workload should normally continue using the shared inference endpoint. Do not stop all agent traffic merely to run a benchmark if the objective is production co-evolution goodput. Record all active workload roles and task outcomes.

Distinguish:
- capacity profile measurements;
- whole-swarm co-evolution observations;
- causal candidate-vs-control comparisons.

A causal comparison requires a valid assignment design. Use request-level randomization only for safe hot-swappable profiles; use switchback blocks or controlled maintenance/drain for deployment-level changes. Tag each block as WARMUP, WASHOUT, MEASURED, DRAIN or INVALIDATED. Preserve all observations; exclude washout only from the predeclared primary estimator and retain it for diagnostics.

Use pre-treatment CUPED covariates only. Queue depth, active batch, KV occupancy and cache hit changes may be treatment mechanisms; do not regress them away automatically. For correlated requests, use block/cluster-aware uncertainty, HAC or block bootstrap. Never equate request count with independent sample size.

Sequential stopping must use a declared method, assumptions, alpha/error budget, minimum samples and load/context strata. A low-confidence or low-load non-win becomes NEEDS_MORE_DATA / NEEDS_HIGH_LOAD, not permanent rejection. Hard stop is reserved for safety/correctness invariants, not small early throughput noise.

Read [Continuous Co-Evolution Control](../../docs/architecture/CONTINUOUS_COEVOLUTION_CONTROL.md) for formulas, estimator assumptions and washout guidance.