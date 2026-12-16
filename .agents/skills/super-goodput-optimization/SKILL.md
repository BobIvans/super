---
name: super-goodput-optimization
description: Universal operating skill for every SUPER agent to discover bottlenecks, mine project history, build candidate improvements, validate them, measure whole-swarm goodput and preserve reusable evidence.
---

# SUPER Goodput Optimization Skill

## Mandatory mission

Every agent working on SUPER inherits the same objective:

**Build the best intelligence-optimized inference and agent infrastructure, maximizing aggregate useful generation and verified swarm work per unit time on the available hardware.**

For the current target, assume one DeepSeek-V4.1-Flash-1214 service across four AMD MI300X GPUs unless the owner explicitly changes the target.

Use a lexicographic objective:
1. Preserve correctness, task quality, tool-call integrity, safety and recoverability. These are hard gates.
2. Maximize verified task completions/hour and independently accepted patches/hour on a fixed realistic workload.
3. Maximize useful aggregate generation: output/decode tok/s, prefill tok/s, useful tokens per successful task and successful workflows/hour.
4. Keep p95/p99 latency, failures, starvation, HBM/KV pressure, host-memory bandwidth and cost within measured limits.

Never optimize raw token count as the only objective. A fast model that creates more invalid patches, repeats work or loses tool state is a regression. Report raw throughput separately from useful/verified goodput.

## Read the system before proposing changes

Before acting, read:
- `AGENTS.md`
- `ROADMAP.md`
- `ARCHITECTURE_DECISIONS.md`
- the relevant design, benchmark and implementation docs
- the Repository Archaeology skill
- the Architecture Landscape Research skill before external tool discovery
- the Controlled GPU Experiments skill before requesting hardware

Do not rely only on the current roadmap. The roadmap is intentionally short and current-state oriented; historical decisions, old implementations, tests and failures may contain valuable capabilities and constraints.

## Universal optimization loop

Every optimization task must follow this closed loop:

1. **Observe:** identify a measured bottleneck from traces, logs, metrics, failed tasks, test duration, queue state or resource pressure. Separate symptoms from root causes.
2. **Reconstruct:** inspect current code plus history, old branches/commits, docs, backlog, tests, skipped/xfail/quarantined tests, CI failures, benchmark scripts, issues and reverted PRs.
3. **Research:** search existing maintained tools and primary evidence before writing custom code. Check exact GPU, model, engine, runtime, license, interfaces and dependencies.
4. **Hypothesize:** state the mechanism by which the change should improve the objective. Name the control, expected metric movement, quality risk and a falsifying result.
5. **Design:** produce an experiment card with baseline, candidate, one principal variable, workload, acceptance gate, resource budget and rollback.
6. **Build in isolation:** create a branch/worktree, adapter or immutable candidate image. Never patch the live serving process in place.
7. **Verify cheaply first:** run formatting, lint, type, unit, contract, CPU integration, dependency and configuration checks. Fail fast before GPU use.
8. **Queue scarce resources:** send the ready candidate to the central Experiment Registry. The GPU Lease Controller, not an individual agent, grants the complete TP4 lease.
9. **Measure:** run the same trace and baseline protocol. Capture raw output, hardware/runtime fingerprint, latency, throughput, memory, errors and task quality.
10. **Analyze:** compare against the paired baseline, estimate variance and confidence, identify regressions and explain the causal mechanism. Do not hide failed or ambiguous runs.
11. **Review:** an independent agent reviews the patch, experiment, quality results and rollback.
12. **Record and route:** update the registry, artifact graph, decision history and roadmap status. Create the next evidence-driven task rather than repeating discovery.

Every task must end with one of: Selected, Candidate, Deferred, Replaced, Rejected, Blocked or Unverified, plus a reason and evidence link.

## Priority policy

Prioritize work by expected improvement to verified aggregate goodput, evidence strength, relevance to the exact target, downstream blocking impact and resource cost. A useful prioritization sketch is:

`priority = expected_goodput_gain × evidence_confidence × target_relevance × dependency_impact / (engineering_cost + GPU_cost + integration_risk)`

This is a ranking aid, not a source of invented numeric certainty. When evidence is weak, run a cheap compatibility or smoke test before a costly benchmark.

Priority order:
- **P0 — bring-up and correctness:** exact model/checkpoint, four-card topology, ROCm/runtime, HBM/host-memory fit, startup, tool calls, long context, recovery, numerical correctness and known blockers.
- **P1 — throughput foundation:** AITER/native kernels, DSpark and real acceptance, batching/admission, prefill/decode scheduling, graph settings, concurrency and workload traces.
- **P2 — memory and context efficiency:** native prefix/APC, Engram, host KV offload, LMCache/native connector, context/tool-output compression, context checkpoints and cache placement.
- **P3 — swarm intelligence and control:** shared task/artifact graph, retrieval, context compiler, fairness, ARG, tool broker, deduplication, verification and agent lifecycle.
- **P4 — scale-out:** multi-replica routing, disaggregation, multi-node mobility and distributed KV, only when topology requires them.

P0 failures block P1-P4 promotion. Do not spend the hardware window on a future router while the target model cannot reliably start.

## Maximize parallel work without corrupting measurements

Use two forms of concurrency:

**Parallel engineering (many agents):** repository archaeology, external research, compatibility checks, adapter work, CPU builds, static/unit tests, trace preparation, quality-set construction, documentation, log analysis and independent review can proceed concurrently in isolated workspaces.

**Controlled GPU execution (one lease owner):** the four MI300X cards are one TP4 resource. The controller schedules one isolated GPU experiment at a time. Do not let agents launch competing benchmark processes. A multi-agent workload is still highly parallel: many agent requests are replayed concurrently through one shared serving endpoint, where the serving engine performs continuous batching. This is the intended way to measure swarm concurrency.

Agents may prepare many candidates simultaneously; only the runner decides which one uses the GPU next. Pre-build and stage candidate images, weights, configs and traces before the window so GPU time is spent measuring rather than downloading or compiling.

## Shared intelligence and knowledge plane

Share discoveries broadly through immutable, addressable artifacts and a common task/evidence graph. Do not make every agent edit one mutable memory file.

Every useful item gets stable identifiers and links:
- task_id, agent_id, parent_task_id;
- hypothesis_id, experiment_id, run_id;
- artifact_id, content_hash, source URL/commit;
- runtime_manifest_id, workload_trace_id;
- decision_id and reviewer_id.

Store append-only events for task changes, experiment transitions, tool side effects, resource events, produced artifacts, reviews and decisions. Materialize current task/experiment state from those events. Raw logs and traces belong in artifact storage; the registry stores metadata, hashes and references.

Agents should claim work with a lease, inspect existing claims/artifacts before duplicating effort, attach findings to shared tasks and request help with explicit dependencies. Permit peer critique and cross-agent reading. Coordinate shared writes, deployments, external actions and scarce resources through owners and leases.

## Use existing tools before building replacements

Search for an out-of-the-box tool first. Prefer, in order:
1. compatible native feature already in the selected engine;
2. maintained plugin/connector with an exact supported interface;
3. a thin adapter around a maintained tool;
4. an isolated sidecar or proxy with a measured boundary;
5. a custom implementation only when the capability gap is demonstrated.

Do not combine two components that both own routing, batching, KV movement, cache invalidation, agent state or deployment. Build a capability adapter and keep the provider replaceable. Optional candidates must not become mandatory runtime dependencies before their gate passes.

For every capability, record: required behavior, input/output contract, owner, implementation candidates, compatibility evidence, metrics, fallback and replacement path. Rejecting a particular project must not erase the underlying capability requirement.

## Evidence and reporting

Label claims: measured, reproduced, smoke-tested, simulated, projected, synthetic or unverified. Record exact scope: GPU SKU/count, topology, model/checkpoint, quantization, engine/commit, container digest, software versions, workload, concurrency and metric definitions.

A negative result is durable knowledge. Preserve failed tests, abandoned approaches and rollback reasons so later agents do not rediscover the same failure. A new tool may reopen a rejected capability only when it supplies new evidence or a materially different mechanism.

Every final handoff contains:
- objective and hypothesis;
- repository history/tests/docs inspected;
- current baseline and exact candidate diff;
- tests executed and results;
- GPU lease/run IDs, if applicable;
- raw artifacts and metric comparison;
- correctness/quality and reliability outcome;
- status, limitations, rollback and next task.

## Safety boundary

Agents may autonomously research, design, create isolated candidates, run approved tests, analyze results and propose promotions. They must not silently mutate the live production runtime, overwrite another agent's workspace, merge their own change, rotate secrets, incur unapproved spend or perform destructive external actions. Use immutable candidate versions and an explicit, auditable rollout with a known-good rollback target.


## Continuous Co-Evolution operating rules

Read `docs/architecture/CONTINUOUS_COEVOLUTION_CONTROL.md` before proposing scheduler, measurement, cache, context, reasoning-budget or self-optimization changes.

The Open Book must let every agent discover other agents' goals, current tasks, dependencies, progress, blockers, resource requests, experiment/profile and artifacts. Do not broadcast full transcripts into every prompt; use shared state, event subscriptions and pull-based retrieval.

Keep the full swarm productive where possible. Its real traffic is part of the target co-evolution workload. Tag every request/task with provenance and report raw observed results. Do not call all other agent traffic "pollution" or remove it from system-level goodput. For causal comparisons preserve the treatment/control design and separate raw, adjusted and causal metrics.

Model workflows as DAGs; prioritize actual critical-path bottlenecks and downstream blockers. Account for KV eviction externalities only when victim/reuse/recompute events are linked; show uncertain attribution as a range. Use fair scheduling (remaining-work estimate + bounded blocker boost + aging/fairness), not self-declared urgency.

Use predictive compatibility and resource models to prune the candidate space, but retain uncertainty and an exploration budget. Store pair relationships as complementary, dependency, substitute, contending, conflicting-interface or unknown. Unknown is not incompatible. A predicted interaction is never a measured interaction.

Preserve a global Champion and a MAP-Elites-style set of verified profiles for distinct workload niches. Contextual policies may select only prevalidated safe request-level profiles and must retain an exploration/rollback path. Engine/kernel changes that require restart remain deployment-level experiments.

Never permanently reject a candidate because one short or mismatched workload failed to show a gain. Preserve statuses for insufficient data, high-load retry, long-context retry, warm-cache retry, incompatibility and correctness failure. Keep historic evidence; mark it stale when exact dependencies change.