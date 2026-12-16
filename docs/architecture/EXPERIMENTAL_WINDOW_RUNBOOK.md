# SUPER Experimental Window Runbook

**Purpose:** use one reserved 4 × MI300X window as efficiently as possible. Many agents prepare and analyze work in parallel; the GPU controller executes isolated TP4 measurements one at a time.

**Status:** executable operating plan for future hardware access. It is documentation only; the registry, lease controller and runner still need implementation.

## 1. The key design

Do not start the window by asking every agent to run its own benchmark. Start it by asking every agent to complete a different part of a shared, pre-ranked experiment queue.

- Research, archaeology, compatibility, candidate preparation, static tests, quality-set creation, instrumentation and documentation are parallel.
- GPU experiments are centrally queued and serialized for clean measurement.
- A realistic swarm stress test is one run in which many agents send concurrent requests through one serving endpoint. It uses continuous batching and measures the workload we actually care about.
- Candidate builds are staged before GPU lease acquisition wherever possible.

This is how the entire swarm remains busy while the GPU remains a single controlled measurement resource.

## 2. Before the window: parallel preparation

The supervisor creates one task per workstream and assigns isolated workspaces.

| Lane | Work to finish before hardware activation | Deliverable |
|---|---|---|
| A — Repository archaeology | Read all relevant docs/backlogs, source, tests, skipped/xfail/quarantined tests, old benchmarks, Git history, closed/reverted PRs and blockers | Capability and test inventory |
| B — External landscape | Inspect upstream projects, release notes, issues/PRs, papers, maintainer reports, X/Reddit leads and compatibility | Evidence-graded candidate matrix |
| C — Exact runtime prep | Pin model/checkpoint, ROCm/driver/framework/engine, image digest, launch flags, host/NUMA assumptions | Immutable baseline manifest |
| D — Candidate build prep | Build optional adapters and candidate images in isolated branches; install/compile and CPU-test them | GPU-ready candidate artifacts |
| E — Benchmark design | Prepare baseline trace, candidate experiment cards, concurrency sweep, warmup/repetition policy | Prioritized run queue |
| F — Telemetry | Implement/validate request tracing, GPU/system metrics, log capture and artifact writer | Instrumentation smoke report |
| G — Quality | Prepare golden coding/reasoning/tool-use tasks, patch tests, long-context and recovery checks | Versioned evaluation suite |
| H — Swarm control | Prepare task graph, tool broker, queue/fairness and shared-artifact stress scenarios | Swarm workload manifest |
| I — Independent review | Inspect candidate diffs, compatibility, licenses, security and rollback before GPU | Review verdicts |

The supervisor must require a machine-readable run manifest and a ready artifact for every queued GPU item. A research summary alone is not GPU-ready.

### Candidate readiness gate

A candidate may enter `READY_FOR_GPU` only if:
- exact package/repo/version and dependency lock are recorded;
- target support is classified as verified, partial or unknown;
- installation/build and CPU contract tests pass;
- launch command and expected resource requirements exist;
- correctness/quality tests and falsification criteria exist;
- baseline comparison and rollback configuration are linked;
- all required artifacts are staged or their download is accounted for.

Unknown compatibility is not a reason to block a cheap smoke test, but it must be labelled as unknown and isolated.

## 3. Hardware-on sequence

### Gate 0 — inventory and lease ownership

One designated controller:
1. discovers exactly which devices are present by UUID/SKU;
2. records host firmware, topology, NUMA, RAM, storage, network, driver and ROCm;
3. verifies no stale GPU processes or leases;
4. validates temperature, clocks, health and free memory;
5. writes the environment fingerprint and baseline runtime manifest;
6. acquires the complete TP4 lease.

Do not run benchmarks while the environment is still changing.

### Gate 1 — immutable baseline

Start the currently selected serving stack without candidate modifications.

Capture:
- startup and per-rank logs;
- model/checkpoint hashes and tokenizer;
- resolved runtime config/flags and image digest;
- Engram pinned-host offload confirmation on every rank;
- HBM/KV/graph/indexer memory breakdown;
- tool-call, long-context, simple reasoning and recovery smoke tests;
- baseline TTFT, TPOT/ITL, prefill/decode goodput and task-quality outcomes.

Then run the fixed workload baseline at representative concurrency points. Preserve the complete trace and raw result before any change.

If baseline correctness or reliability fails, keep the lease for P0 diagnosis. Do not start performance tuning on a broken base.

### Gate 2 — candidate smoke funnel

Execute short, isolated smokes in priority order. The controller changes only one main variable per experiment and restores the baseline after each candidate.

| Priority | Candidate family | First question | Typical initial test |
|---|---|---|---|
| P0 | Startup, memory fit, host offload, graphs, tool calls, recovery | Does the exact target start and remain correct? | Short smoke + correctness |
| P1 | AITER/native operations, DSpark(5), fixed/adaptive verification, batching, prefill/decode budgets | Does this exact operation/config improve throughput? | Microbenchmark then trace replay |
| P1 | Supported FlashInfer operations or alternate prefill path | Is the exact layout/dtype/operation supported and numerically correct? | Kernel smoke + end-to-end check |
| P2 | Native APC, native KV connector, LMCache/DRAM, workload-aware placement | Does cache/offload help at our working-set pressure? | Hit-rate and stress trace |
| P2 | Copium or another context/tool-output compiler | Does fewer prefill tokens improve end-to-end task goodput after CPU overhead? | Reversible context A/B |
| P3 | ARG admission/fairness, staged compaction, tool broker, shared task/artifact graph | Does orchestration increase completed work and reduce duplicate/conflicting actions? | Multi-agent replay |
| P4 | llm-d/Dynamo/Connex and multi-node routing/mobility | Is there now more than one full replica or a genuine multi-node need? | Do not consume initial TP4 window unless topology exists |

Do not combine all cache, compression, kernel and scheduler changes in one first run. That produces an uninterpretable outcome.

### Gate 3 — short-screen then confirm

Use two tiers:
- **Screen:** one short run or minimum correctness smoke to reject startup failures, incompatibility and clear regressions quickly.
- **Confirm:** repeat promising candidates at least three times under the same trace/config; compare against the paired baseline. Increase repeats when variance is high or the change is high risk.

Do not spend confirmation time on candidates that fail correctness or show a clear, repeatable loss. Preserve their artifacts and reason.

### Gate 4 — test interactions

Only combine candidates that passed individually. Test pairwise interactions first (for example DSpark + batch policy, or APC + context compression). If the pair is beneficial and stable, run a small targeted factorial sweep. Always include a same-window or nearby baseline confirmation to detect drift.

### Gate 5 — realistic swarm stress

Run multiple concurrent agent sessions through the one serving endpoint:
- research, coding, review and tool-wait profiles;
- repeated common system/tool prefixes;
- long and short contexts;
- mixed prompt/output sizes;
- tool calls, retries, checkpoints and resumptions;
- high concurrency and burst pressure.

Measure both raw aggregate tokens and verified successful workflows/tasks/accepted patches. Include starvation and fairness by task class. This is the intended high-parallelism inference test. Do not launch multiple independent TP4 servers.

### Gate 6 — final candidate and rollback

Produce:
- final immutable image and launch manifest;
- resolved dependency and runtime versions;
- exact model/checkpoint revisions;
- benchmark run IDs and workload hash;
- quality/reliability report;
- known limitations and thresholds;
- last known-good image/manifest and rollback command;
- reviewer and architecture-steward decision.

With one TP4 replica, do not claim a live canary/blue-green deployment. Candidate activation requires an explicit maintenance window unless a second full replica exists and has passed its own fit checks.

## 4. Keep the hardware busy safely

While a GPU experiment runs, the supervisor should keep other lanes productive:
- trace analysts process the current run's events;
- implementers prepare the next candidate image and config;
- static-test agents run CPU tests against the next candidate;
- quality agents validate prior outputs;
- researchers inspect failed logs and new upstream changes;
- reviewers check the next experiment card and candidate diff;
- the documentation steward records results and updates the queue.

No worker may launch background GPU stress, compilation that uses the target GPUs, an unregistered model process or a separate benchmark. The runner should pre-stage weights, images and traces and warm the next candidate's CPU-side artifacts before the current lease is released.

The controller may reserve final time for baseline recheck and a confirmation run. Do not fill the entire window with exploratory candidates and leave no time to validate the winner.

## 5. Initial experiment queue

The queue is adaptive, not a promise that every candidate will be tested regardless of failures. Recommended order:

1. Device/environment fingerprint and exact baseline startup.
2. Model correctness, tool calls, long context, recovery and per-rank Engram offload.
3. Baseline concurrency and mixed swarm trace.
4. DSpark five-token: fixed versus adaptive verification with real acceptance.
5. Batching/admission and prefill/decode scheduling knobs, one at a time.
6. Supported AITER/native/FlashInfer operations with layout and numerical checks.
7. Native APC hit-rate and shared-prefix baseline.
8. Native OffloadingConnector versus LMCache/CPU DRAM under pressure.
9. Context/tool-output compression A/B (Copium is a candidate, not an assumed dependency).
10. ARG scheduling, fairness, staged compaction and checkpoint/resume.
11. Pairwise interactions among individually winning candidates.
12. Final realistic swarm trace, quality verification and baseline confirmation.

Move any P0 failure to the front. Defer P4 work unless the target topology has changed.

## 6. End-of-window output

The window is not complete when the last process exits. It is complete when the following artifacts are stored and linked:

- environment/runtime manifest;
- baseline and candidate experiment records;
- exact commands and configs;
- raw logs, traces, profiles and hardware metrics;
- quality and task verification results;
- per-run summary plus paired baseline comparison;
- rejected/blocked candidates and failure reasons;
- promoted combination and rollback instructions;
- updated capability map, ADR, roadmap and next-run queue.

Every claim must be labelled measured, smoke-tested, simulated, projected, synthetic or unverified. Keep all failed runs. Future agents must be able to reproduce the result without asking the original worker what it did.
