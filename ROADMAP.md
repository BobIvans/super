# SUPER Roadmap

> Provisional build direction. Only current selected blocks and active candidates appear here. Replaced/rejected options belong in \`ARCHITECTURE_DECISIONS.md\`, never as parallel dependencies here.

| Building block | Function | Why included | Status |
|---|---|---|---|
| DeepSeek-V4.1-Flash-1214 | Target model | User's sole model target | Selected |
| vLLM + ROCm + AITER, TP4 | Serve one model across 4 × MI300X | Current MI300X recipe | Selected |
| Engram pinned-host offload + FULL_DECODE_ONLY graphs | Fit and run gfx942 workload | MI300X-specific runtime workarounds | Selected |
| Pinned runtime manifest | Lock image digest, versions, commits and launch args | Reproducible results | Selected |
| 0909 → 1214 benchmark/eval harness | Compare serving and agent quality | Separate hardware gain from model change | Selected |
| DSpark (5 draft tokens) | Speculative decode | Existing MI300X recipe lineage; verify on 1214 | Candidate |
| FlashInfer kernel lab | A/B supported attention/decode kernels | Find gains without destabilizing baseline | Candidate |
| SPX/NPS1 device profile | Full-device memory topology | Simple starting point; benchmark topology | Candidate |
| Adaptive Resource Governor | Dynamic context/KV/compute allocation | Reduce idle reservations and KV pressure | Candidate |
| Central Tool Execution Broker | Lease and audit shared tool side effects | Safe parallel agent work | Candidate |
| Shared task/artifact graph + isolated workspaces | Knowledge sharing without write conflicts | Improve swarm synergy and parallelism | Candidate |
| Lifecycle/event telemetry | Track progress, blockers, resource use and recovery | Make swarm behaviour observable | Candidate |

## Promotion rule

A Candidate becomes Selected only after:
1. Exact target hardware/model compatibility is demonstrated.
2. A reproducible benchmark or correctness test exists.
3. The result is better on a stated metric without unacceptable regression.
4. An implementation owner, interface and rollback path are defined.

No other inference engine, memory framework, scheduling framework or auxiliary model is an implicit dependency. The roadmap is intentionally replaceable.
