# SUPER Swarm Operating System

**Status:** Candidate architecture contract. It defines how agents should investigate, build, observe and improve SUPER. It does not claim that the orchestration software is implemented.

## 1. Mission and optimization target

SUPER is not merely an inference endpoint and not a collection of agents independently generating code. It is a continuously improving intelligence infrastructure: agents research the system and the external landscape, recover previous work, prepare candidate improvements, measure them, learn from failures and update the shared system knowledge.

For the initial target, one DeepSeek-V4.1-Flash-1214 service uses all four MI300X GPUs as one TP4 replica.

Use this objective hierarchy:

1. Correctness, quality, tool integrity, safety and recoverability are hard gates.
2. Maximize verified tasks/hour, accepted patches/hour and successful workflows/hour.
3. Maximize useful aggregate generation: output/decode tok/s, prefill tok/s, useful tokens per successful task and verified work per GPU-hour.
4. Keep p95/p99 latency, starvation, failures, HBM/KV use and host-memory pressure within measured limits.

Raw tokens/s is an engine metric. It is not a substitute for verified useful work.

## 2. System topology

```text
                         HUMAN / OWNER
                               |
                       Mission & guardrails
                               |
                       SWARM SUPERVISOR
               / task graph / priority / dependencies
                              |
             +----------------+----------------+
             |                |                |
       RESEARCH PLANE    BUILD PLANE      QUALITY PLANE
       docs/history      isolated PRs     golden tests
       external tools    adapters/images  task verification
       compatibility    CPU builds       independent review
             |                |                |
             +----------------+----------------+
                              |
                      EXPERIMENT REGISTRY
              hypotheses / candidate / run queue
              status / evidence / artifacts / decisions
                              |
                     GPU LEASE CONTROLLER
                     one TP4 lease owner
                              |
                       BENCHMARK RUNNER
                   immutable candidate manifest
                              |
                +-------------+-------------+
                |                           |
         One TP4 vLLM service         Telemetry collector
        (four MI300X as one unit)     metrics / traces / logs
                |                           |
        Shared agent endpoint <---- Trace/workload replayer
                |
       Many simultaneous agent requests
       through one controlled workload
                |
        Quality + task outcome verifier
                |
         ANALYST → REVIEWER → STEWARD
                |
       ADR / roadmap / experiment record
                |
      Immutable knowledge + task/artifact graph
                |
         Next evidence-driven iteration
```

The diagram is a target design, not an assertion that all components already exist.

## 3. Two levels of parallelism

### 3.1 Parallel engineering — maximize it

Many workers should run concurrently in isolated workspaces:

| Workstream | Parallel deliverables | GPU required? |
|---|---|---:|
| Repository archaeology | Docs, tests, skipped tests, backlogs, commits, abandoned PRs and capability map | No |
| External research | Upstream repos, issues/PRs, papers, X/Reddit leads and compatibility matrix | No |
| Runtime/build preparation | Candidate images, dependency locks, launch manifests, compile and install checks | Usually no; use GPU only for a gated smoke |
| Benchmark design | Hypotheses, traces, acceptance criteria, experiment cards and priority | No |
| Telemetry and trace harness | Event schema, exporters, parsers, dashboards, data validation | No |
| Quality and verification | Golden tasks, patch graders, tool-call tests, long-context/recovery tests | No for most preparation |
| Candidate integration | Small adapters, optional connectors, feature flags, isolated branches | No for CPU/contract checks |
| Analysis and review | Parse completed runs, compute deltas, inspect quality and independently review patches | No |
| Documentation | Evidence register, ADR, runbook, status, rollback and handoff | No |

Do not create duplicate tasks just to increase agent count. Every work item has a unique ID, owner/claim lease, dependencies, expected artifact and acceptance criteria.

### 3.2 GPU execution — centrally controlled

Four MI300X cards are one TP4 resource. The initial controller grants all four as one indivisible lease for isolated tests.

- One measured GPU experiment runs at a time.
- Agents may prepare any number of candidate versions concurrently.
- The runner consumes a priority queue of already prepared candidate manifests.
- A single agent workload can contain many concurrent sessions and tool workflows. They all call the one serving endpoint and are dynamically batched. This is how swarm load is measured.
- Multiple competing benchmark processes are allowed only when the explicit experiment is a contention/fairness test. Such a run must be labelled as a shared-load experiment, not an isolated comparison.

The goal is not to limit the number of agents. It is to keep the expensive shared resource continuously and correctly fed while allowing all surrounding work to progress in parallel.

## 4. Agent roles and handoffs

| Role | Responsibility | Required output |
|---|---|---|
| Supervisor | Decompose goals, assign work, order dependencies and avoid duplicate effort | Task graph and prioritized queue |
| Repository archaeologist | Recover current and historical implementation, tests, backlog and failures | Capability/test archaeology report |
| Landscape researcher | Find maintained out-of-the-box tools and verify claims/compatibility | Evidence-graded candidate matrix |
| Compatibility auditor | Validate exact versions, interfaces, GPU/model/layout and ownership boundaries | Compatibility graph and blockers |
| Experiment designer | Form falsifiable hypotheses and fair controls | Experiment card |
| Implementer | Build a candidate in an isolated branch/worktree | Diff, candidate image/config and CPU tests |
| Test engineer | Create correctness, quality, recovery and load tests | Reusable test suite and result |
| Telemetry engineer | Capture request, system, GPU and task-outcome signals | Instrumentation and validated trace |
| Benchmark controller | Own registry transitions, GPU lease and runner queue | Run IDs and machine-readable result |
| Analyst | Compare baseline/candidate, estimate variance and find bottlenecks | Analysis report with raw artifact links |
| Independent reviewer | Check code, correctness, evidence, risk and rollback | Approval or explicit rejection |
| Architecture steward | Own canonical status, ADR and Roadmap | Decision record and next backlog |

The supervisor can parallelize research, implementation and CPU tests. It cannot grant itself a second GPU lease. The controller does not decide the architecture; it executes approved manifests.

## 5. Universal investigation protocol

Every new or replacement capability follows:

1. Read the current roadmap and full decision history.
2. Search relevant docs, old code, branches, commits, tests, CI and GitHub issue/PR history.
3. Inspect abandoned, skipped, xfail, quarantined, disabled and reverted tests. Recover the reason they were stopped and whether it is still applicable.
4. Search the external landscape for existing maintained implementations before writing a replacement.
5. Define the capability independently of any one project or vendor.
6. Build a compatibility graph: interfaces, shared ownership, version constraints, data formats, hidden services and overlapping responsibilities.
7. State expected metric movement and a falsification rule.
8. Prepare an isolated candidate plus cheap tests and a runnable experiment manifest.
9. Queue GPU work only after static/contract checks pass.
10. Measure, verify task quality, document raw evidence and decide.

Detailed procedures are mandatory in:
- [Repository Archaeology skill](../../.agents/skills/repository-archaeology/SKILL.md)
- [Architecture Landscape Research skill](../../.agents/skills/architecture-landscape-research/SKILL.md)
- [SUPER Goodput Optimization skill](../../.agents/skills/super-goodput-optimization/SKILL.md)
- [Controlled GPU Experiments skill](../../.agents/skills/controlled-gpu-experiments/SKILL.md)

## 6. Shared brain: event, task, artifact and evidence graph

The swarm should share knowledge without making every agent write to the same mutable prompt or file.

### Core entities

- **Task:** goal, parent, dependencies, priority, owner, lease, state and acceptance criteria.
- **Agent session:** role, capability/skill set, task claim, current state, resource budget and checkpoint.
- **Hypothesis:** predicted mechanism, expected change, confidence, falsification rule and related capability.
- **Candidate:** source branch/commit, patch, image/config, dependencies and rollback base.
- **Experiment/run:** hypothesis, baseline/candidate, workload, lease, measurements and outcome.
- **Artifact:** immutable file/blob, content hash, media type, provenance and retention.
- **Evidence:** claim, source type, evidence grade, scope, date, limitations and linked artifact.
- **Decision:** Selected/Candidate/Deferred/Replaced/Rejected, rationale, reviewer and superseding decision.
- **Runtime manifest:** exact model, image, code, flags, topology, dependencies and launch command.

### Event envelope

Every meaningful event should carry:
- event_id, event_type, timestamp and actor_id;
- task_id plus optional experiment_id, run_id and parent_event_id;
- prior_state/new_state and reason;
- artifact references and content hashes;
- resource delta, outcome and next_action.

Events are append-only. A current-state view can be rebuilt from the event stream. Large logs and traces remain in blob/object storage; the database stores metadata, hashes and references. Use one authoritative store for leases and experiment state; a message broker may notify workers but must not be a second source of truth.

### Shared navigation rules

- Search existing artifacts and claims before creating duplicate work.
- Claim tasks with expiries and heartbeat; allow recovery after a worker crash.
- Publish findings as small evidence records with source links, not only free-form agent summaries.
- Share reads and critique broadly; coordinate writes, deployments, tool side effects and GPU use with explicit ownership.
- Checkpoint suspended work as goal, constraints, decisions, evidence, open questions, tool state and artifact references.
- Use content hashes to deduplicate artifacts and citations to preserve provenance.
- Keep secrets, private prompts and unnecessary personal data out of shared telemetry.

## 7. Capability contracts: retain functions, replace tools

Architecture decisions must be capability-first. A tool can be rejected while the underlying function remains a requirement.

### Shared Context Efficiency Layer

The function is to reduce repeated context preparation and memory cost across agents while preserving correctness and provenance. It may be delivered by several distinct mechanisms:

| Mechanism | What it does | What it does not prove |
|---|---|---|
| Native automatic prefix caching | Reuses exact compatible token prefixes within engine rules | Does not provide semantic sharing of unrelated histories |
| Application-level context compiler / deduplication | Removes repeated tool output, canonicalizes shared facts and fetches only needed context | Does not transfer live model KV tensors |
| Durable shared artifacts and retrieval | Shares code, findings, decisions and verified task state across agents | Retrieved text must still be prefetched and evaluated |
| KV offload / compatible transfer (e.g. connector) | Moves compatible KV blocks between supported tiers/workers | Does not make incompatible KV layouts or different token histories interchangeable |
| Cross-agent KV sharing experiment | Attempts direct state reuse across agent sessions | Must beat native APC and pass exact correctness; semantic similarity is insufficient |

**Apohara ContextForge / ROMY decision:** reject its cross-agent ROMY KV-sharing performance path as the default. Its own GATE #0 reported lower aggregate throughput and higher TTFT than native APC. This does **not** remove the Shared Context Efficiency Layer requirement. Preserve the function-neutral capability contract above so a future maintained tool, native engine feature or adapter can replace the rejected mechanism. Re-open only with a new mechanism and exact A/B evidence. Treat judge isolation/safety contracts and prompt compression as separate capabilities with their own tests.

### Other replaceable capabilities

- Inference runtime and kernel selection.
- Speculative decode and verification.
- KV placement, offload and context compaction.
- Admission, scheduling and fairness.
- Tool execution idempotency and shared side-effect coordination.
- Durable agent state, checkpoints and task navigation.
- Quality verification and accepted-artifact measurement.
- Fleet routing and mobility when there are multiple full replicas.

For each capability keep an interface, conformance tests, selected implementation, candidate alternatives and fallback. Avoid hard-coding tool-specific assumptions into the agent operating contract.

## 8. Adaptive Resource Governor integration

ARG allocates two budgets separately:
- **Serving budget:** live inference, prefill/decode, live KV and urgent tasks.
- **Optimization budget:** diagnostics, candidate smokes, benchmark runs and evaluation.

During live demand, reduce or pause background optimization first. During an experimental maintenance window, the owner may reserve the node for optimization. ARG never splits a TP4 model among agents and never allows multiple isolated benchmark runs.

ARG and the GPU Lease Controller are separate:
- ARG decides whether optimization work is allowed and how much budget it receives.
- The lease controller decides who exclusively owns the devices now.
- The benchmark runner executes the one authorized run.

See [Adaptive Resource Governor](ADAPTIVE_RESOURCE_GOVERNOR.md), [Agent-Driven Inference Optimization](AGENT_DRIVEN_OPTIMIZATION.md) and [Experimental Window Runbook](EXPERIMENTAL_WINDOW_RUNBOOK.md).

## 9. Promotion and rollback

A Candidate becomes Selected only after:
- exact target model/hardware/runtime compatibility;
- reproducible correctness and task-quality tests;
- repeated improvement on the fixed workload;
- no unacceptable latency, reliability, fairness or resource regression;
- independent review;
- immutable runtime manifest and rollback reference;
- decision history and roadmap update.

Agents may create and test candidates autonomously inside their isolated workspaces. They must not secretly rewrite or restart the live production runtime. With one TP4 replica, a candidate swap needs an explicit maintenance window unless a genuinely independent safe deployment path has been proven. Preserve the last known-good manifest and verify rollback.

## 10. Success state

The swarm is successful when it can turn every useful discovery into a traceable experiment and decision, steadily increasing verified aggregate work and useful token throughput without losing correctness, operational control or institutional memory.


## 11. Continuous co-evolution controls

The Open Book, DAG attribution, mixed-load causal measurement, fair scheduler, KV admission, niche-specific configuration archive, checkpoint-drain and evidence freshness rules are specified in [Continuous Co-Evolution Control](CONTINUOUS_COEVOLUTION_CONTROL.md).

Treat this as a refinement of the shared mission:
- all agents can inspect the live agent directory, tasks, blockers, current work and evidence;
- full transcripts remain on-demand artifacts, not broadcast context;
- the swarm's own traffic is part of the production/co-evolution workload and must be attributed rather than discarded;
- request-level raw metrics, resource-accounting estimates and causal effects remain distinct;
- workflow critical path and KV eviction externalities are measured explicitly;
- fair scheduling combines remaining work, downstream blocker value and aging;
- validated profiles may be retained by workload niche instead of one universal Champion;
- engine-level changes use checkpoint-drain and immutable rollback rather than in-place mutation.

The detailed formulas and assumptions are in that specification. It intentionally labels predictions and estimates separately from observed facts and causal evidence.