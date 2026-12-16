# Agent-Driven Inference Optimization

**Status:** Candidate operating design. This describes how SUPER should use an agent swarm after the first stable 4 × MI300X inference baseline exists. It is not permission for agents to self-modify production.

## Objective

Maximize aggregate verified work from one DeepSeek-V4.1-Flash-1214 serving system across four MI300X GPUs.

Primary metrics:
- verified tasks completed/hour on a fixed workload mix;
- independently accepted code patches/hour;
- successful agent/tool workflows/hour;
- aggregate decode and prefill throughput.

Guardrails:
- task correctness and model-quality regression;
- invalid/failed request rate and recovery;
- p95/p99 end-to-end latency;
- starvation/fairness;
- HBM/KV, Engram host memory, host bandwidth and storage pressure.

Raw tokens/second is a useful engine metric, not the final objective.

## Core constraint: four GPUs are one serving resource

The initial target needs TP4 across all four MI300X cards. Do not launch one model process per agent. All agent workers call one shared OpenAI-compatible endpoint; vLLM continuous batching schedules their requests together.

The four cards form one GPU lease for a TP4 serving/benchmark instance. Do not split them into 2+2 prefill/decode or several partial replicas unless a new model-fit and memory experiment proves that the model and required KV pool fit. The current MI300X recipe reports TP2 does not fit its tested memory budget.

Parallelize the work around the GPU aggressively; serialize or explicitly control experiments that contend for the same GPU:
- many research, coding, static-test, log-analysis and review agents can run concurrently on CPU/control-plane resources;
- the benchmark controller owns the four-GPU lease and executes one isolated GPU experiment at a time;
- concurrent requests within a single declared swarm workload are expected and should fill continuous batching;
- concurrent competing benchmark runs are not valid isolated measurements unless contention is the experimental variable.

## Operating phases

### Phase 0 — Define the experiment contract

Before rental, use the Architecture Landscape Research skill. Freeze:
- checkpoint and model files;
- GPU topology and host RAM/NUMA requirements;
- container digest, ROCm/driver, PyTorch, engine and kernel commits;
- fixed traces and workload classes;
- concurrency sweep and input/output distributions;
- metrics, quality tests, pass/fail guardrails and rollback image.

### Phase 1 — Bring up the immutable baseline

1. Install and inspect the GPU/host environment.
2. Launch the selected vLLM TP4 + ROCm + AITER baseline with explicit Engram host offload and the MI300X graph settings.
3. Verify model revision, tool calling, reasoning, long-context recall and host offload on every rank.
4. Save startup logs, resolved flags, container digest, memory breakdown and health metrics.
5. Run baseline sweeps at increasing concurrency and capture TTFT, TPOT/ITL, prefill/decode tokens/s, HBM/KV use, CPU RAM/bandwidth and failures.
6. Do not begin invasive optimization until the baseline is reproducible and recoverable.

### Phase 2 — Start the optimization swarm

Use specialized agents with isolated workspaces and a shared experiment registry.

| Role | Main work | GPU access |
|---|---|---|
| Research scouts | Read upstream docs, X/Reddit, PRs, papers and maintainer reports | None |
| Compatibility auditors | Check versions, flags, layouts, dependencies and failure reports | None |
| Experiment designers | Define hypotheses, workload, control, metric and acceptance criteria | None |
| Implementers | Prepare a small patch/config in an isolated branch | Only through benchmark lease |
| Static/unit-test agents | Build, lint, test CPU paths and validate launch config | Normally none |
| Benchmark controller | Owns GPU lock, launches the candidate and runs trace replay | Exclusive four-GPU lease |
| Trace/log analysts | Parse metrics, calculate variance, profile bottlenecks and compare runs | Read artifacts; no simultaneous GPU benchmark |
| Quality reviewers | Check exact output, coding tasks, tool calls and regression suite | Only scheduled evaluation lease |
| Architecture steward | Decides Selected/Candidate/Deferred/Replaced/Rejected and updates docs | None by default |

Agents may critique, reuse evidence and help each other. Shared mutable code, deployment and benchmark ownership still require explicit leases and versioned artifacts.

### Phase 3 — Run controlled optimization experiments

Use a funnel; do not combine every tool at once.

1. Establish baseline by concurrency and workload class.
2. Test one change at a time for attribution: DSpark settings, batch budgets, chunked/token-parallel prefill, supported kernels, prefix caching, offload, context compression and scheduling policies.
3. Retain only candidates that improve a primary metric without failing quality/reliability guardrails.
4. Test pairwise interactions among individually beneficial changes.
5. Run a small factorial/DOE sweep for promising interacting knobs, followed by a confirmation run.
6. Repeat winning candidates at least three times under the same trace and environment; preserve raw logs and config.
7. Test realistic mixed agent workflows, not only synthetic tokens or single-stream prompts.

A synthetic acceptance control may isolate a kernel, but it must never be used as evidence of real DSpark acceptance or end-to-end swarm goodput.

### Phase 4 — Generate the final serving shell

Once a tested combination wins:
- generate one immutable launch manifest with image digest, checkpoint revision, environment, flags and resource limits;
- generate health checks, readiness checks, restart/recovery steps and smoke tests;
- generate benchmark commands and expected metric ranges from measured results;
- pin code, model and dependencies;
- keep a known-good previous image/manifest for rollback.

Kernel or engine changes generally require a new build and server restart. On one four-GPU TP4 node, use a dedicated experiment/maintenance window; do not claim blue/green canary testing unless a second full replica exists.

### Phase 5 — Safe runtime adaptation

After the serving path is stable, the Adaptive Resource Governor may allocate measured slack to:
- live agent requests;
- queued/runnable work;
- low-priority evaluations and diagnostics;
- scheduled optimization experiments;
- checkpoint/compaction/offload operations.

When live inference load rises, pause or reduce background experiments first. When capacity is idle, increase the experiment/evaluation budget. Do not interrupt a measured run or mix background load into an isolated benchmark.

The governor must use hysteresis, admission control, rate limits and GPU leases. Do not broadcast compaction or test requests to every agent at once.

## Experiment registry contract

Every experiment records:
- experiment_id, parent hypothesis, owner and status;
- base commit/image/model revision;
- candidate patch/config and exact diff;
- GPU lease and host environment;
- workload trace/hash, prompt/output distribution and concurrency;
- commands, warmup, repetitions and raw artifacts;
- correctness/quality checks;
- TTFT, TPOT, prefill/decode/aggregate throughput and task goodput;
- HBM/KV/Engram/host RAM/bandwidth usage;
- conclusion, uncertainty, limitations and rollback reference.

Status path:
PROPOSED → STATIC_CHECKED → GPU_QUEUED → RUNNING → ANALYZED → REVIEWED → PROMOTED | REJECTED

A failed run is an artifact, not something to delete. Preserve negative results so agents do not repeat unproductive paths.

## Safe code-promotion policy

Agents may create patches, tests and candidate images. They may not silently change the live engine or merge their own performance change.

Promotion requires:
1. exact target hardware/model compatibility;
2. correctness and model-quality tests;
3. repeated aggregate-goodput improvement on the fixed workload;
4. tail-latency, failure, resource and starvation guardrails;
5. independent reviewer approval;
6. an immutable image/manifest and rollback plan;
7. a concise ADR update and Roadmap status change.

If a candidate loses, mark it Rejected/Replaced in the decision history, not as an active Roadmap dependency.

## Relationship to the Adaptive Resource Governor

ARG should manage two distinct budgets:
- **Serving budget:** live inference, KV, prefill/decode and urgent agent tasks.
- **Optimization budget:** experiments, evaluation and diagnostics.

The budget may move dynamically according to live pressure and expected marginal goodput. The benchmark controller still owns the entire four-GPU lease for an isolated TP4 experiment. Resource allocation does not mean slicing a TP4 model across per-agent GPU quotas.

## Success criterion

The optimization swarm succeeds when the same fixed trace produces more independently verified task completions per hour, with unchanged or acceptable quality, reliability and tail latency—not when it merely generates more tokens or runs more agent processes.
