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
| vLLM CPU/FS KV tiering | Offload inactive KV blocks | Increase session capacity; verify ROCm layout | Candidate |
| Workload-aware KV placement | Reuse-frequency / BraidKV-style load deadlines | Reduce reload stalls and prefill delay | Candidate |
| Adaptive Resource Governor | Allocate context, KV and compute dynamically | Maximize live goodput under HBM pressure | Candidate |
| Tool Execution Broker | Coordinate shared side effects | Safe parallel execution | Candidate |
| Shared task/artifact graph + isolated workspaces | Share knowledge without write conflicts | Increase useful collaboration | Candidate |
| Lifecycle/event telemetry | Track progress, blockers, resource pressure and recovery | Make swarm observable | Candidate |
| SPX/NPS1 profile | Full-device memory topology | Simple initial topology to benchmark | Candidate |

## Promotion rule

Promote a Candidate only after exact target compatibility, reproducible tests, aggregate-goodput improvement, quality guardrails and rollback are demonstrated. Do not add replaced/rejected tools as parallel dependencies.
