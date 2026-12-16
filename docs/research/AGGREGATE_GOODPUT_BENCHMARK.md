# Aggregate Swarm Goodput Benchmark Plan

**Goal:** maximize verified aggregate work completed by one DeepSeek-V4.1-Flash-1214 service across four MI300X GPUs. Single-stream latency is secondary.

The executable candidate queue is tracked in [MI300X Experiment Catalog](MI300X_EXPERIMENT_CATALOG.json). The catalog is a preparation backlog; entries are not measured results until a Benchmark Runner records a run and evidence.

## Primary metrics

1. **Verified task goodput:** independently verified tasks completed per hour on a fixed workload mix.
2. **Accepted patch goodput:** changes passing tests and independent review per hour.
3. **Aggregate serving throughput:** output/decode tok/s and prefill tok/s for the complete four-GPU replica.
4. **Request goodput:** successful completed requests per second, including retries and tool cycles.

Guardrails: task correctness, invalid/error rate, p95/p99 end-to-end latency, starvation, recovery rate, HBM/KV headroom and host-memory pressure. Report raw token volume but never use it alone as the success metric.

## Fixed workload classes

| Class | Load shape | What it reveals |
|---|---|---|
| Decode-heavy parallel coding | Many concurrent agents generating patches/reasoning | Aggregate decode capacity |
| Prefill-heavy exploration | Large codebase/context ingestion and repeated prompts | Prefill throughput and prefix reuse |
| Multi-turn tool agents | Repeated model → tool → model cycles | Scheduler utilization and context retention |
| Shared-prefix swarm | Same system/tool schemas and shared repo context | Prefix reuse and cache locality |
| Mixed realistic swarm | Research, coding, review, tests and tool waits | Actual task goodput |

Use captured real agent traces where possible. Record prompt/output distributions, tool wait time, context growth, shared-prefix identity and task outcomes.

## Staged experiment matrix

### Stage 0 — lock the baseline
- Four MI300X, TP4, pinned Engram host offload, AITER, exact immutable image/commit.
- Verify 1214 checkpoint, tool calls, long-context correctness and restart/recovery.
- Sweep concurrency: 1, 2, 4, 8, 16, 32, 64, 128 where the runner admits it.
- Record prefill and decode separately; don't normalize per-GPU figures into an unmeasured replica claim.

### Stage 1 — speculation
- No speculation vs DSpark five-token block verification.
- Fixed vs adaptive verification.
- Measure real acceptance by workload and context length; keep synthetic acceptance only for controlled kernel isolation.
- Compare aggregate throughput, task goodput, acceptance, HBM and p95/p99.

### Stage 2 — kernels and prefill
- AITER/native baseline vs one supported FlashInfer operation at a time.
- SGLang token-parallel prefill only after its repeated-prompt stall is resolved and branch dependencies/CI are clear.
- Keep prefill results separate from decode results.

### Stage 3 — KV residency
- HBM-only baseline vs CPU DRAM offload vs optional file/SSD tier.
- Compare retention: recency, reuse-frequency, session-aware, and BraidKV-style layerwise load deadlines.
- Measure migration bytes, cache hit/replay cost, prefill stalls, decode stalls, host bandwidth and aggregate goodput.
- Do not enable blanket prefetch without a measured overlap benefit.

### Stage 4 — swarm scheduling
- Compare fixed reservations against Adaptive Resource Governor admission and staged compaction.
- Sweep priority/fairness settings; measure completed tasks/hour, starvation and resource utilization.
- Test synchronized pressure events, context growth, suspend/resume and failures.

## Experimental discipline

- Change one variable at a time for attribution; then test pairwise interactions among individually beneficial options.
- Same model revision, workload trace, input/output lengths, concurrency, image digest and warmup protocol for each comparison.
- Minimum three repeated runs per arm; retain raw logs and machine-readable result files.
- Report median and p95/p99, not only peak throughput.
- Mark every result as measured, simulated, projected or synthetic.
- A candidate wins only if it improves aggregate goodput without unacceptable correctness, tail-latency or reliability regression.
- Keep configurations reproducible and reversible; no runtime flags are promoted from a social post alone.

## Current high-priority candidates

- DSpark five-token fixed vs adaptive verification.
- SGLang TP4 token-parallel prefill (only after stall fix).
- FlashInfer supported kernels vs AITER/native path.
- vLLM native OffloadingConnector vs LMCache CPU/FS KV offload and workload-aware placement.
- Copium/tool-output compression vs uncompressed prompts, with task-quality and CPU-overhead gates.
- ARG admission, compaction and fairness; agent-led patch/benchmark/review loop.


## Continuous swarm measurement and causal accounting

Every benchmark request and workflow must be linked to agent_id, task_id, trace_id, request_id, experiment_id, run_id, config_profile and runtime_manifest_id. Preserve raw values, adjusted descriptive estimates and causal treatment effects separately.

Add workflow DAG spans and dependency edges. Attribute queue, model, tool, sandbox and review durations on the actual critical path; parallel branches must not be summed as serial time. Track downstream blocker fan-out and KV eviction events with victim IDs and subsequent recomputation.

For live co-evolution, retain all agent traffic and report:
- aggregate output tok/s and new/uncached prefill tok/s;
- verified workflows/tasks and accepted patches per hour;
- resource pressure and estimated per-agent resource shares;
- queue/wait, p95/p99, starvation and fairness by task class;
- KV evictions, preemptions, recompute tokens and cache reuse.

For causal comparisons, predeclare block assignment, warmup/washout, load/context strata, covariates and stopping method. Use only justified pre-treatment covariates for CUPED; report post-treatment queue/batch/KV metrics as mechanisms rather than automatically regressing them away. Requests within one shared batch/agent workflow are correlated: use block-level or cluster-aware uncertainty, not raw request count as independent N.

The accepted test patterns and statistical assumptions are defined in [Continuous Co-Evolution Control](../architecture/CONTINUOUS_COEVOLUTION_CONTROL.md).