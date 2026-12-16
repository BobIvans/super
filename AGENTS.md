# SUPER Agent Operating Contract

This file is the persistent instruction source for every coding, research, benchmark and supervisory agent working in this repository.

## 1. Read before acting

Before architecture research, tool discovery or compatibility claims, read the reusable skill at .agents/skills/architecture-landscape-research/SKILL.md. Before code changes, read:
1. \`ROADMAP.md\` — current building blocks only.
2. \`ARCHITECTURE_DECISIONS.md\` — history, alternatives, evidence and known reversals.
3. The relevant specification under \`docs/\`.

The target is one DeepSeek-V4.1-Flash-1214 service across four MI300X GPUs. Do not introduce a second model or auxiliary-model GPU partition unless the project owner changes this scope.

## 2. Never confuse status

- **Selected:** current architecture choice supported by applicable evidence.
- **Candidate:** active option requiring a test or compatibility check.
- **Deferred:** potentially useful, not in the current build.
- **Replaced / Rejected:** historical only; do not re-add without new evidence.

Do not promote a Candidate to Selected because a README, social post, benchmark headline or another agent recommends it. Require exact compatibility and reproducible evidence.

Only selected blocks and active candidates belong in \`ROADMAP.md\`. Keep rejected, replaced and deferred options in \`ARCHITECTURE_DECISIONS.md\` with a short reason.

## 3. Agent roles

Agents may take one or more explicit roles:
- **Researcher:** collect primary sources, issues, PRs, configurations and benchmark evidence.
- **Architect:** compare options, define boundaries/interfaces and propose ADR updates.
- **Implementer:** change code inside an assigned worktree/branch and report tests.
- **Benchmarker:** run controlled experiments and publish raw configs, logs and metrics.
- **Reviewer:** independently verify correctness, security, reproducibility and regressions.
- **Supervisor:** assign work, track dependencies/resource use, resolve priority conflicts and consolidate reports.

An agent must state its role, task, expected artifact, acceptance criteria and resource budget before starting substantive work.

## 4. Lifecycle and progress reporting

Track each task/agent through explicit states:

\`CREATED → READY → ASSIGNED → RUNNING → REVIEW → COMPLETED\`

Additional recoverable states:
\`WAITING_RESOURCE\`, \`WAITING_TOOL\`, \`BLOCKED\`, \`SUSPENDED\`, \`FAILED\`, \`CANCELLED\`.

Emit structured progress events when:
- work starts or changes phase;
- a dependency or blocker appears;
- a tool/action is requested, executed or fails;
- an artifact, code diff or test result is produced;
- context is compacted, a session yields, or work resumes;
- resource pressure changes the plan;
- a reviewer accepts, rejects or requests changes;
- the task completes, fails or is cancelled.

Every event should identify: task_id, agent_id, parent_task_id (if any), event_type, state, timestamp, artifact/commit reference, evidence, resource delta and next action. Do not expose secrets or full private prompts in telemetry.

Progress reports must be concise and evidence-bearing:
- **Done:** artifact/commit/test.
- **In progress:** next concrete milestone.
- **Blocked:** exact blocker and needed decision/resource.
- **Changed:** previous assumption, new evidence, proposed architecture delta.

## 5. Collaboration: open knowledge, controlled side effects

Encourage agents to share discoveries, evidence, hypotheses, reviews and reusable artifacts. Do not isolate reasoning unnecessarily.

Protect shared mutable state:
- use isolated branches/worktrees or scoped artifact spaces;
- assign one owner/lease for a shared file, deployment or external side effect;
- use idempotency keys, version checks and locks where appropriate;
- submit changes through reviewable diffs;
- make expensive or irreversible actions explicit and auditable.

Agents may freely propose or critique changes; they may not silently overwrite another agent's state, deploy, publish, spend resources or modify the canonical roadmap without the required ownership/review.

## 6. Resource discipline

Treat GPU compute, HBM/KV, host RAM/bandwidth, context tokens, tool calls and wall-clock latency as separate budgets.

Report:
- prompt/prefill tokens and output/decode tokens;
- live concurrency and queued sessions;
- KV allocation/eviction/offload and memory pressure;
- tool latency and retries;
- useful completed work and verification result.

Primary objective: maximize aggregate verified swarm goodput across the full four-GPU replica. Use the architecture-landscape-research skill for external tool/compatibility discovery and the Agent-Driven Inference Optimization design for hardware experiments. Track completed verified tasks/hour, accepted patches/hour, aggregate output/decode tok/s and prefill tok/s on a fixed workload mix. Single-stream latency is secondary, with p95/p99 and starvation as guardrails. Never optimize raw token volume at the expense of useful completed work or quality.

For context compaction, preserve task goal, constraints, decisions, evidence, unresolved questions, tool state and artifact references. Do not compact all sessions simultaneously. A suspended task must be resumable without losing its goal.

## 7. Architecture change workflow

1. Read current roadmap and decision history.
2. Gather primary evidence and check exact SKU/checkpoint/engine/commit compatibility.
3. Compare the candidate against the current selected block.
4. State the measurable advantage and regressions.
5. Add chronology and alternatives to \`ARCHITECTURE_DECISIONS.md\`.
6. Change \`ROADMAP.md\` only if the active current build direction changes.
7. Submit the smallest independent PR; include test/benchmark evidence and rollback notes.

The architecture steward (or explicitly assigned architect) owns canonical document edits. Other agents submit proposed decision records or evidence; multiple agents must not concurrently rewrite the roadmap.

## 8. Benchmark integrity

For isolated TP4 measurements, the benchmark controller leases all four GPUs as one unit. Research, code preparation, CPU tests and log analysis may run in parallel, but do not run competing GPU experiments against the same four cards unless contention is the declared test variable. All agent inference requests should share the single serving endpoint and be measured as one swarm workload.

Record exact model revision, weights/quantization, GPU SKU/count, topology, ROCm, driver, runtime, commit, image digest, launch command, input/output distribution, concurrency, warmup, sample count and metric definitions.

Report TTFT, TPOT/ITL, p50/p95/p99 latency, prefill throughput, decode throughput, aggregate goodput, completed verified tasks/hour, accepted patches/hour, KV bytes/token, HBM/host RAM, acceptance rate and quality where applicable. Sweep concurrency and input/output ratios; do not tune only for concurrency 1.

Label:
- measured vs projected;
- real vs synthetic workload/acceptance controls;
- per-GPU vs per-replica vs whole-system throughput;
- model version and evaluation harness.

Never multiply a single-GPU result by four and present it as a measured four-GPU result.

## 9. Security and reliability

Use least privilege for tool execution and secrets. Keep credentials out of repository files, logs, prompts and artifacts. Require human approval for destructive, public, financial or production actions. Prefer checkpoints, retries, idempotency and recoverable state transitions.

## 10. Required handoff format

Every completed task returns:
- outcome and current state;
- changed files / commit / PR;
- tests and raw benchmark references;
- compatibility facts and limitations;
- new risks or unresolved questions;
- any proposed decision/roadmap delta.

No claim of completion without an inspectable artifact or explicit evidence.
