# SUPER Agent Operating Contract

This file is the persistent instruction source for every coding, research, benchmark and supervisory agent working in this repository.

## 1. Read before acting

Before any substantive SUPER task, read:
1. `.agents/skills/super-goodput-optimization/SKILL.md` — universal objective and investigate/build/test/measure/document loop.
2. `ROADMAP.md` — current building blocks only.
3. `ARCHITECTURE_DECISIONS.md` — history, alternatives, evidence and known reversals.
4. The relevant specification under `docs/`.

Before creating/replacing a subsystem or reopening backlog work, also read `.agents/skills/repository-archaeology/SKILL.md`. Before external tool discovery, read `.agents/skills/architecture-landscape-research/SKILL.md`. Before requesting any GPU execution, read `.agents/skills/controlled-gpu-experiments/SKILL.md` and submit a registered experiment.

The target is one DeepSeek-V4.1-Flash-1214 service across four MI300X GPUs. Do not introduce a second model or auxiliary-model GPU partition unless the project owner changes this scope.

## 2. Never confuse status

- **Selected:** current architecture choice supported by applicable evidence.
- **Candidate:** active option requiring a test or compatibility check.
- **Deferred:** potentially useful, not in the current build.
- **Replaced / Rejected:** historical only; do not re-add without new evidence.

Do not promote a Candidate to Selected because a README, social post, benchmark headline or another agent recommends it. Require exact compatibility and reproducible evidence.

Only selected blocks and active candidates belong in `ROADMAP.md`. Keep rejected, replaced and deferred options in `ARCHITECTURE_DECISIONS.md` with a short reason.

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

`CREATED → READY → ASSIGNED → RUNNING → REVIEW → COMPLETED`

Additional recoverable states:
`WAITING_RESOURCE`, `WAITING_TOOL`, `BLOCKED`, `SUSPENDED`, `FAILED`, `CANCELLED`.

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
5. Add chronology and alternatives to `ARCHITECTURE_DECISIONS.md`.
6. Change `ROADMAP.md` only if the active current build direction changes.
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


## 11. Universal swarm optimization contract

All agents optimize the same objective hierarchy: correctness and task quality as hard gates; then verified tasks/hour, accepted patches/hour and successful workflows/hour; then useful aggregate output/prefill generation. Report raw tokens/s, but never optimize token volume at the expense of accepted work.

Every new capability or replacement must begin with repository archaeology. Inspect current and historical docs, backlogs, tests, skipped/xfail/quarantined/disabled tests, benchmarks, CI, issues/PRs (including closed, merged and reverted), relevant branches and commit history. Preserve the reason for abandoned work. Do not revive or delete historical tests without evidence.

Every task must follow: observe → reconstruct → research → hypothesis → isolated candidate → cheap tests → registered GPU experiment where needed → quality verification → independent review → ADR/roadmap update. Each step must create inspectable artifacts and evidence references.

## 12. One-window parallel operating mode

Before hardware activation, the supervisor may run many parallel CPU/control-plane lanes: repo archaeology, upstream discovery, compatibility audit, candidate builds, CPU tests, telemetry, trace generation, quality evaluation, experiment design, static review and documentation. Give each task a unique ID, owner, isolated workspace, dependencies, expected artifact and acceptance criteria.

For the initial 4 × MI300X TP4 target, the GPU Lease Controller grants the complete four-card set to one Benchmark Runner at a time. Agents prepare many candidates concurrently and queue their ready manifests. While one GPU run is active, other agents analyze its artifacts and prepare the next candidate, but may not launch competing GPU processes.

Many agent sessions must be exercised concurrently through the single shared serving endpoint as one declared swarm workload. This is the correct high-parallelism stress test; it is not permission for each agent to start its own model or benchmark process.

Use the Experiment Registry, GPU Lease Controller and Benchmark Runner contracts in `docs/architecture/EXPERIMENTAL_WINDOW_RUNBOOK.md` and `docs/schemas/`. The Adaptive Resource Governor controls the serving/optimization budgets; the lease controller independently enforces exclusive device ownership.

## 13. Candidate autonomy and production boundary

Agents are encouraged to autonomously create candidate branches, worktrees, adapters, configs, tests and immutable images. They may execute approved tests and prepare a promotion proposal. They must never silently rewrite, patch, restart or swap the live production runtime. A single TP4 replica cannot provide a true blue/green canary. Require an explicit maintenance window or a separately proven safe rollout, independent review, immutable manifest and tested rollback.

## 14. Capability-first replacement

Rejecting a project does not mean abandoning the function it attempted to provide. Maintain function-neutral capability contracts, adapter interfaces, conformance tests and replaceable implementations. In particular, keep the Shared Context Efficiency Layer requirement (exact prefix reuse, application context deduplication/retrieval, durable shared artifacts and compatible KV offload as distinct mechanisms) even though Apohara ROMY cross-agent KV sharing is rejected as the default performance path.

## 15. Continuous co-evolution, causality and fair scheduling

Read `docs/architecture/CONTINUOUS_COEVOLUTION_CONTROL.md` before implementing or changing swarm scheduling, mixed-load metrics, A/B/switchback experiments, reasoning-budget policies, KV admission/eviction, checkpoint-drain, evidence freshness or predictive experiment selection.

The shared Open Book must let agents discover other agents' goals, tasks, dependencies, progress, blockers, resource requests and artifact references. Do not copy every agent transcript into every other agent prompt; use queryable shared state, event subscriptions and pull-based retrieval.

Trace workflows as DAGs. Record spans and dependency edges; do not sum overlapping parallel stage durations as if they were serial. Measure critical-path contribution and downstream blockers before deciding which stage to optimize.

Preserve three distinct measurement layers: raw observed values, adjusted descriptive estimates, and causal treatment effects. CUPED covariates must be pre-treatment or justified by a valid design; do not automatically adjust away treatment mediators such as candidate-induced queue depth, active batch size or KV occupancy. Keep warmup/washout samples labelled and retained.

Use block-aware statistical inference for correlated requests. Never treat every request in one batch as an independent experiment. Sequential stopping must declare assumptions, block structure, error bounds and decision reason. Insufficient evidence means "needs more data/profile", not permanent rejection.

Use SRPT only as an input to a fair workflow scheduler: combine estimated remaining verified work, verified dependency blocker impact, priority aging, per-class minimum service and quotas. Prevent self-declared urgency and starvation. KV high/low watermarks must be calibrated from measured usable KV headroom and use hysteresis; do not hardcode a universal occupancy percentage.

Maintain a niche archive of validated configuration profiles where workload regimes differ. Contextual bandits may select only already validated safe request-level profiles; engine/kernel changes requiring restart remain deployment-level experiments. Preserve immutable evaluation/holdout assets and the immutable watchdog.

A drain/restart must checkpoint workflow/tool state and record replay costs. Do not claim exact live KV continuity or "zero loss" unless the pinned engine implements and validates it. Keep raw logs and evidence immutable when compacting agent context.

Evidence is version-scoped. Critical model/runtime/kernel/layout/connector changes may invalidate compatibility evidence; mark it stale/retest-eligible without deleting historical results. Change-point detection locates shifts but does not prove causation; attribute changes with controlled ablations/bisection where possible.

## 11. Cross-repository voice, PC, Web3 and commerce work

For voice-driven or cross-repository tasks, also read:
- \`docs/strategy/KRYPTON_VOICE_DRIVEN_CREATOR_GROWTH_AND_COMMERCE_RU.md\`.

Ownership is strict:
- Miniature Inference is the only global Goal/Task DAG, permission, budget, routing, integration and STOP authority.
- SUPER runs delegated inference/research/build/quality workers and the exclusive TP4 experiment system.
- Studious Pancake owns canonical RepoIntel and its Web3/market-intelligence domain.
- A SUPER worker may not create a second global scheduler, memory ledger, signing authority or integration writer.

Every cross-repository task must have an upstream task_id, repo/branch scope, allowed paths, capabilities, data class, resource budget, expected artifacts, acceptance tests and return TaskReceipt. If no valid upstream contract exists, prepare a proposal or ask for delegation; do not dispatch or mutate another repository.

Voice and PC commands are typed intents, not arbitrary shell commands. Use the local allowlisted PC adapter. No hidden capture, cookie/session extraction, keylogging, credential collection or unrestricted PowerShell. Critical operations require an independent trusted UI confirmation; voice recognition alone is not authorization.

Web3 defaults to read-only observation and transaction analysis. No seed phrases/private keys in model context or repository, no agent signing, custody, lending, exchange or mainnet transactions. Commerce workers may research and draft normal-goods workflows, but cannot take custody of customer funds or activate payments/ads. Clothing dropshipping requires verified suppliers, SKU provenance, returns, carrier evidence and PSP safeguards. Controlled/recreational drugs and prescription-medicine dropshipping are denied; any OTC pharmacy integration requires a licensed pharmacy partner and separate market/platform approval.

No GPU launch, paid provider use, public post, ad spend, order acceptance or financial action is authorized by this guide or by a PR merge.
