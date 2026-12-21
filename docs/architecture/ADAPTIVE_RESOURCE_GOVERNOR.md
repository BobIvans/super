# Adaptive Resource Governor (ARG) — Provisional Design

**Status:** Candidate; architecture concept only, not a selected library or implemented scheduler.

## Goal

Maximize verified task progress across many agent sessions while keeping the four MI300X GPUs focused on one DeepSeek-V4.1-Flash-1214 serving system. Dynamically share live context/KV and compute instead of reserving maximum context for every session.

## Separate the resource domains

Do not treat these as one number:

- **Agent population:** all registered agent/task sessions, including sleeping and blocked sessions.
- **Runnable set:** sessions eligible for inference now.
- **Live decode concurrency:** sequences actively decoding.
- **KV residency:** token states currently occupying HBM.
- **Durable context:** task checkpoints, summaries and artifacts outside the active KV pool.
- **Compute budget:** prefill/decode service time and queue capacity.
- **Host tier:** Engram tables, optional KV offload and durable state compete for host RAM/bandwidth differently.

A theoretical KV token budget does not imply the same number of admitted sessions or productive concurrent agents.

## Per-session contract

Each session declares:
- \`min_context\`: minimum viable working context.
- \`soft_target\`: preferred context size.
- \`hard_limit\`: maximum context accepted by policy/model.
- \`priority\`: task importance.
- \`deadline/urgency\`: time sensitivity.
- \`dependency_criticality\`: impact on blocked downstream work.
- \`marginal_value\`: expected task progress from more context/compute.
- \`checkpoint_ref\`: durable recovery point.
- \`state\`: runnable, waiting, suspended, blocked or terminal.

These values are estimates and must be updated from task outcomes; they are not model confidence claims.

## Allocation policy

1. Reserve a minimum viable budget for admitted runnable tasks.
2. Allocate additional KV and compute from a shared burst pool.
3. Rank incremental requests by expected marginal progress per incremental resource cost, adjusted for urgency, downstream dependency impact and queue age. Optimize aggregate completed work; latency is a guardrail, not the primary objective.
4. Apply weighted fairness and aging so low-priority work cannot wait forever.
5. Keep per-project or per-class minimum service where needed; cap monopolization by any one task.
6. Admit work only when it can make progress within the latency and memory budget; otherwise queue it as a resumable session.

A provisional score for an incremental allocation is:

\`score_i = (expected_marginal_progress_i × urgency_i × dependency_impact_i × aging_i) / incremental_resource_cost_i\`

The score is a policy sketch, not a fixed mathematical truth. Calibrate weights using completed-task quality, latency and resource telemetry.

## Pressure control

Use measured pressure signals, not hardcoded assumptions:
- free KV blocks and allocator fragmentation;
- HBM headroom and graph/indexer workspace;
- prefill/decode queue depth and tail latency;
- cache hit/reuse value;
- host RAM and memory-bandwidth pressure;
- session progress and time since last useful progress.

Suggested modes:

| Mode | Trigger | Action |
|---|---|---|
| Green | Healthy HBM/KV and queue latency | Admit normally; retain useful hot prefixes |
| Amber | KV headroom or latency approaches measured guardrail | Stop speculative over-admission; identify cold/idle/low-marginal-value sessions; request staged checkpoint/compaction or offload |
| Red | Admission/latency safety limit breached | Backpressure new work; suspend only checkpointed sessions; resume by priority plus aging when capacity returns |

Thresholds must be learned from the hardware benchmark; do not invent percentages before measuring.

## Compaction and eviction are different operations

- **Context compaction:** convert long conversational history into a verified task state (goal, constraints, decisions, evidence, open questions, tool state and artifact references), then rebuild a shorter model prompt.
- **KV eviction:** release cached token states; may require recomputation if the session returns.
- **KV offload:** move cache tensors to a slower tier; measure transfer and access costs.
- **Prefix reuse:** retain/reuse shared prefix computations where the serving engine and model layout support it.

Do not claim that summarization directly frees HBM until the old KV blocks are actually released. Do not claim eviction preserves exact continuation without recompute.

## Workload-aware KV tier placement

Do not hardcode one policy for all cache blocks.

- Shared reusable prefixes (system prompts, tool schemas, common codebase context): test reuse-frequency/LFU retention.
- Session-local growing context: use session identity, active/idle state and explicit session-completion signals; recency alone can retain dead sessions.
- Tier placement under active prefill: test a BraidKV-style load-deadline policy. Keep a block in HBM only when a lower-tier fetch cannot finish before the consuming layer needs it.
- Chat-like recency-heavy sessions may prefer LRU; agent/document traces may prefer frequency. Classify by measured workload, not agent labels alone.
- Keep SSD for cold/inactive states and checkpoints; do not assume SSD-resident KV improves live decode throughput.
- Prefetch only when measured overlap hides transfer cost. Simulator evidence found blanket prefetch bandwidth was not justified.

The tiering literature's large concurrent-session gains are capacity effects, not automatic throughput gains. At batch-one decode, placement can leave throughput nearly unchanged while changing TTFT and migration traffic. Measure aggregate goodput at target concurrency before promoting tiering.

Relevant research: [Where Should the KV Cache Live?](https://arxiv.org/abs/2609.16215), [BraidKV](https://arxiv.org/abs/2612.16196). BraidKV is a research candidate only; code and exact MI300X/1214 compatibility are not established.

## Avoid synchronized compression waves

- Select a small batch of sessions per control interval.
- Rate-limit compaction and checkpoint operations with a token bucket.
- Add jitter to non-urgent maintenance.
- Use hysteresis: do not oscillate rapidly between green/amber/red.
- Protect sessions in critical sections or with active tool transactions.
- Require a checkpoint before suspension.
- Never broadcast "everyone compress now" to the full swarm.

## Collaboration and fairness

Keep knowledge sharing permissive: agents may read shared evidence, request help, challenge assumptions and reuse immutable artifacts. Keep shared writes/tool side effects coordinated via the tool broker.

Use task ownership and specialization rather than equal token budgets. Allow dynamic peer assistance when it has positive expected value, but avoid duplicated parallel work through task claims, artifact references and dependency tracking. Retain independent review capacity for high-risk changes.

## Optimization budget and GPU lease

ARG should distinguish the **serving budget** from the **optimization budget**.

- Serving budget: live agent requests, prefill/decode, live KV and urgent tasks.
- Optimization budget: diagnostics, correctness evaluations and controlled performance experiments.
- The governor may increase the optimization budget when live demand is low and reduce it first when live serving pressure rises.
- A TP4 benchmark owns the complete four-GPU lease. Do not split the cards among per-agent experiments; the target model needs all four cards as one serving resource.
- Research, patch preparation, static tests and result analysis can run in parallel on CPU/control-plane resources.
- GPU experiments are serialized for clean attribution. Concurrent GPU loads are allowed only as a declared multi-tenant/contended workload, not as isolated optimization measurements.
- During normal serving, many agents share one inference endpoint and are dynamically batched by the engine. Do not start a separate model instance per agent.
- Kernel/runtime code changes require a versioned candidate image and a scheduled full-node experiment/restart. Never mutate the live engine in place.

See [Agent-Driven Inference Optimization](AGENT_DRIVEN_OPTIMIZATION.md) for the lifecycle, roles, experiment registry and promotion gates.

## Required metrics

Aggregate goodput is the optimization target: verified tasks/hour and accepted patches/hour on a fixed swarm trace. Aggregate output/decode and prefill tok/s are supporting serving metrics; single-stream latency is secondary.

- accepted tasks / verified patches per GPU-hour;
- completion rate and recovery rate;
- useful tokens per successful task;
- TTFT, TPOT/ITL and p95/p99 end-to-end latency;
- active / queued / suspended session counts;
- KV tokens/bytes, fragmentation, eviction and replay costs;
- HBM and host-memory pressure;
- compaction frequency, quality loss and time-to-resume;
- tool conflict, retry and duplicate-action rates;
- starvation time and fairness by task class.

## Open implementation questions

- Which serving-engine APIs expose admission, sequence pause/resume and KV telemetry?
- Can the current MI300X vLLM runner safely suspend/resume individual sequences, or must ARG operate above the API boundary?
- Which cache tiers are supported for this V4.1 layout on ROCm?
- What checkpoint format preserves exact tool/task state?
- How should priority and marginal value be calibrated without allowing agents to game the scheduler?

No specific framework is selected until these questions are answered with exact MI300X/1214 tests.


## Registry and lease-controller boundary

ARG is the policy plane, not the GPU lock implementation.

- ARG determines how much budget may be assigned to live serving versus optimization, using measured serving pressure, deadlines and expected marginal goodput.
- The Experiment Registry records the durable queue, hypothesis, candidate, run, evidence and lifecycle.
- The GPU Lease Controller atomically owns the complete TP4 device set and fences stale workers.
- The Benchmark Runner executes one authorized immutable run and releases the lease only after process cleanup is verified.

Do not let ARG grant GPU access directly or use separate scheduler locks as a second source of truth. It submits eligible optimization work to the registry; the lease controller authorizes execution.

## One-window utilization policy

During a reserved hardware window, the owner may set a high optimization budget. Keep CPU/control-plane lanes fully parallel: repository archaeology, external discovery, building candidate images, CPU tests, telemetry analysis, quality verification, trace preparation and review. Feed the GPU runner from pre-staged artifacts and rank ready runs by P0-P4 priority, expected information gain per GPU-minute, dependency impact and queue age.

The runner still executes one isolated GPU test at a time. Many agent requests inside a single workload trace can execute concurrently through one vLLM endpoint to measure real aggregate swarm goodput. This distinction allows high swarm concurrency without making isolated A/B results uninterpretable.

See [Swarm Operating System](SWARM_OPERATING_SYSTEM.md), [Experimental Window Runbook](EXPERIMENTAL_WINDOW_RUNBOOK.md) and [Controlled GPU Experiments skill](../../.agents/skills/controlled-gpu-experiments/SKILL.md).

## Co-evolution scheduling refinements

ARG should optimize the live swarm rather than blindly pausing all agents whenever an experiment is running. It should use the shared Open Book to inspect task DAGs, blocker dependencies, queue age, predicted remaining verified work, resource demand and task quality requirements.

Candidate scheduler policies combine:
- estimated remaining verified service time (SRPT-style signal);
- bounded boost for tasks blocking many dependent workflows;
- monotonic priority aging and per-class minimum service;
- verified metadata and anti-gaming quotas;
- KV reservations with calibrated high/low watermarks and hysteresis.

Do not hardcode a universal KV occupancy watermark. Derive thresholds from actual allocator headroom, fragmentation, model context/output reservations and graph/workspace memory on the pinned deployment.

ARG should maintain request/task-level raw observations and separate estimated resource attribution from causal performance effects. Read [Continuous Co-Evolution Control](CONTINUOUS_COEVOLUTION_CONTROL.md) before implementing these policies.
