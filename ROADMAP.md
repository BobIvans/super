# SUPER Roadmap

> **Primary objective:** maximize aggregate verified swarm goodput on 4 × MI300X. Single-stream latency is secondary. Architecture remains provisional; alternatives/history live in ARCHITECTURE_DECISIONS.md.

| Building block | Function | Why included | Status |
|---|---|---|---|
| DeepSeek-V4.1-Flash-1214 | Target model | Sole model target | Selected |
| vLLM + ROCm + AITER, TP4 | Main serving backend | Best-evidenced MI300X baseline | Selected |
| Engram pinned-host offload | Move Engram tables out of HBM | Preserves KV capacity | Selected |
| Immutable runtime manifest | Lock ROCm, vLLM, AITER, image digest and flags | Reproducible runs | Selected |
| Aggregate goodput harness | Measure tasks/h, accepted patches/h, aggregate prefill/decode tok/s | Optimize whole swarm | Selected |
| DSpark 5 + verification A/B | Speculative decode; fixed vs adaptive | Increase aggregate decode output | Candidate |
| FlashInfer kernel lab | A/B supported attention/decode operations | Find kernel-level gains | Candidate |
| SGLang TP4 token-parallel prefill | Alternative prefill path | 1214 TP4 tests show lower median TTFT; stalls unresolved | Candidate |
| KV offload A/B (native connector / LMCache) | Move cold KV out of HBM | MI300X agentic stress result; exact 1214 untested | Candidate |
| Copium tool/context compression | Compact repeated tool outputs before prefill | Potentially reduce prefill work; quality/overhead need tests | Candidate |
| Workload-aware KV placement | Reuse-frequency / BraidKV-style load deadlines | Reduce reload stalls and prefill delay | Candidate |
| Adaptive Resource Governor | Allocate context, KV and compute dynamically | Maximize live goodput under HBM pressure | Candidate |
| Agent-led optimization lab | Coordinate research, patch, test and benchmark agents | Use idle resources for measured tuning | Candidate |
| Tool Execution Broker | Coordinate shared side effects | Safe parallel execution | Candidate |
| Shared task/artifact graph + isolated workspaces | Share knowledge without write conflicts | Increase useful collaboration | Candidate |
| Lifecycle/event telemetry | Track progress, blockers, resource pressure and recovery | Make swarm observable | Candidate |
| SPX/NPS1 profile | Full-device memory topology | Simple initial topology to benchmark | Candidate |

| SUPER Goodput Optimization skill | Universal objective and investigate/build/test/measure/document loop | Keep every agent aligned to verified aggregate goodput | Selected (process) |
| Repository archaeology skill | Mine docs, backlogs, dormant tests, CI, issues/PRs and Git history | Recover prior work and prevent repeated failures | Selected (process) |
| Controlled GPU Experiments skill | Common registry/lease/runner protocol for all benchmark agents | Safe high-throughput one-window experimentation | Selected (process) |
| Experiment Registry | Durable hypotheses, candidate versions, run queue, state and evidence | Avoid duplicate work; preserve every result | Candidate |
| GPU Lease Controller | Atomic exclusive lease for all four TP4 devices, heartbeat and fencing | Prevent competing runs and stale workers | Candidate |
| Benchmark Runner + telemetry | Execute immutable manifests, replay traces, verify quality and store results | Reproducible, fast screening and confirmation | Candidate |
| Shared event/task/artifact graph | Coordinate parallel agents and share immutable findings | Shared swarm knowledge without write conflicts | Candidate |
| Repository/test archaeology inventory | Map current and abandoned tests, backlogs and failure reasons | Turn old work into actionable experiments | Candidate |
| Shared Context Efficiency Layer | Combine exact prefix reuse, application context compiler, durable retrieval and compatible KV tiering | Preserve the function independently of any one rejected tool | Candidate |
| Quality + workflow verifier | Measure accepted patches and verified workflows, not token volume alone | Prevent throughput optimizations from degrading intelligence | Candidate |

**Hardware window queue:** `docs/research/MI300X_EXPERIMENT_CATALOG.json` contains 26 prioritized experiments with hypotheses, dependencies, GPU requirements, metrics and stop rules. All entries begin as `PREPARE_OFFLINE` or topology-gated `DEFERRED`; none represents an executed benchmark.

## Promotion rule

Promote a Candidate only after exact target compatibility, reproducible tests, aggregate-goodput improvement, quality guardrails and rollback are demonstrated. Do not add replaced/rejected tools as parallel dependencies.
