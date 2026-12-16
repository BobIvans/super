# Architecture Decisions

> Living decision history for SUPER. This file records what was considered, selected, deferred, replaced, or rejected. It is not the implementation plan.

**State:** provisional; incoming conversation blocks and hardware tests may change every decision.  
**Target:** one DeepSeek-V4.1-Flash-1214 inference system across all 4 × AMD MI300X GPUs. No separate helper LLM or auxiliary-model GPU partition is in scope.

## Decision rules

- **Selected:** supported by an applicable source or reproducible test and chosen for the current baseline.
- **Candidate:** plausible, not yet proven on the exact target configuration.
- **Deferred:** potentially useful, but not justified for the current build.
- **Replaced:** superseded by a better current choice.
- **Rejected:** incompatible, redundant, or outside the current scope.
- Only **Selected** and active **Candidate** items belong in \`ROADMAP.md\`. Historical alternatives stay here.
- A claim is not evidence merely because it appears in a benchmark table. Record GPU SKU/count, checkpoint, quantization, engine commit, container digest, workload, concurrency, and metric definition.
- Never extrapolate 1-GPU results linearly to 4-GPU TP4 and call the result measured.

## Evidence grades

| Grade | Meaning |
|---|---|
| A | Exact 4 × MI300X + 1214 checkpoint + reproducible workload and configuration |
| B | Actual MI300X measurements, but different checkpoint, topology, or workload |
| C | Different AMD GPU or related model; useful only as a hypothesis |
| D | Unverified claim, extrapolation, or undocumented configuration |

## 2026-12-16 — Initial architecture block

### 1. Target model and hardware scope

| Decision | Status | Rationale |
|---|---|---|
| DeepSeek-V4.1-Flash-1214 | Selected | Explicit target; published update dated 2026-12-14 |
| All four MI300X assigned to this model-serving system | Selected | User scope; no helper-model partition |
| CPX/NPS4 for separate auxiliary models | Rejected | Conflicts with the one-model/four-GPU scope |
| SPX/NPS1 per physical MI300X | Candidate | Simple full-device memory topology; verify actual BIOS/driver mode and benchmark before locking |

**Important distinction:** CPX, NPS and tensor/data/expert parallelism are not interchangeable. Do not infer that NPS4 automatically creates an independent GPU or a place to run another model. NPS1 is only the starting topology hypothesis; NPS1 vs NPS4 must be validated for this exact serving workload if both are available.

DeepSeek's 2026-12-14 update identifies the 1214 revision and publishes improved agent benchmarks. Those quality numbers were produced with the Claude Code harness; they are not proof of our self-hosted agent swarm's quality.

### 2. First serving baseline

| Building block | Status | Evaluation |
|---|---|---|
| vLLM + ROCm | Selected | Current model recipe includes a MI300X path |
| AITER MoE backend | Selected | MI300X recipe sets the AITER backend |
| TP4 across four MI300X | Selected | Current MI300X recipe's supported single-node topology |
| Engram CPU offload to pinned host memory | Selected | Required MI300X recipe workaround; leaves device HBM for KV |
| FULL_DECODE_ONLY graph capture; breakable graphs off | Selected | MI300X/gfx942 graph-capture workaround |
| Exact ROCm image, vLLM commit and launch flags | Selected | Must be immutable in the runtime manifest |
| DSpark with five draft tokens | Candidate | Recipe/benchmark lineage uses five drafts; validate acceptance and correctness on 1214 |
| Monokernel on 4 × MI300X TP4 | Rejected | MI300X TP4 benchmark preset explicitly removes the flag; do not copy TP8/MI325X settings |
| Monokernel on MI300X TP8 | Deferred | Appears in the MI300X TP8 lane, but exceeds our four-GPU topology |
| TP2 on MI300X | Rejected | Current recipe reports negative available KV memory at TP2 |
| vLLM TP4 as permanent best engine | Candidate, not final | Strongest evidenced starting point, but replaceable after same-hardware comparison |

The current vLLM model recipe states:
- MI300X: TP4; Engram CPU offload enabled; \`FULL_DECODE_ONLY\`; \`VLLM_USE_BREAKABLE_CUDAGRAPH=0\`.
- At TP4, resident weights are approximately 81 GiB per rank.
- TP2 does not fit the tested MI300X memory budget; the recipe reports \`Available KV cache memory: -13.51 GiB\`.
- gfx942 does not use the same graph-capture/FP4 kernel path as gfx950 devices.

The InferenceX MI300X AgentX lane is useful prior art, not an exact final proof:
- It includes both TP8 and TP4 configurations.
- The shared launch arguments include \`--monokernel\`, but TP4 points explicitly remove it.
- It uses five DSpark draft tokens.
- The lane's throughput curve uses a synthetic DSpark acceptance-length control of 3.51; distinguish this from a complete, naturally sampled end-to-end 1214 workload.
- Its source lane is described as serving the 0909 launch checkpoint. The vLLM recipe says 1017/1214 share format and memory layout, but explicitly notes that independent accuracy checks at every concurrency/checkpoint were not run.

### 3. Runtime alternatives

| Option | Status | Why not selected now |
|---|---|---|
| SGLang as primary engine | Deferred | Current DeepSeek V4.1 SGLang deployment matrix names MI355X, not MI300X; model support is preview-Docker based, not a verified MI300X TP4 recipe |
| SGLang RadixAttention | Deferred | Potential prefix reuse benefit, but exact MI300X/gfx942 + V4.1 paged-KV compatibility and hit-rate benefit are unproven |
| SGLang HiCache | Deferred | ROCm support for this model is not validated; documentation also says decode-side radix caching is unsupported for the V4.1 paged KV layout |
| Moreh vLLM / MoAI | Deferred | Performance claims on other hardware/models do not prove a gain on 4 × MI300X + 1214 |
| MoRI | Deferred | KV transport is not needed in the first single-node TP4 baseline; revisit only with a measured disaggregation/multi-node need |
| FlashInfer | Candidate, isolated kernel lab | Keep separate experiments for supported attention/decode kernels; do not assume the whole model path benefits or mix dependencies into the baseline prematurely |
| AITER | Selected baseline backend | Directly used by the current MI300X vLLM recipe |

**Replacement rule:** SGLang, Moreh or another engine may replace vLLM only after the same checkpoint, same four cards, same workload, comparable concurrency, and correctness tests show a better latency/throughput/quality/cost frontier.

### 4. Parallelism and memory strategies

| Option | Status | Evaluation |
|---|---|---|
| TP4 | Selected | Current MI300X baseline |
| TP2 | Rejected | Insufficient KV memory in the current MI300X recipe |
| EP4 / DP+EP | Deferred | No exact applicable MI300X/1214 result established in this evidence block |
| 2-GPU prefill + 2-GPU decode | Rejected for initial design | No demonstrated 2+2 configuration; TP2 memory result is a blocker |
| KV HBM → host RAM → SSD hierarchy | Candidate | Valuable capacity lever; requires measured transfer/replay cost and compatible implementation |
| KV-aware routing | Deferred | Useful only when multiple replicas/workers or a real locality-aware scheduler exist |
| NPS4/CPX helper-model partitioning | Rejected for current scope | All four physical GPUs are dedicated to DeepSeek 1214 |

### 5. Memory and concurrency: do not conflate capacity with throughput

Track these separately:
1. **Registered agent sessions** — all persistent agent/task identities.
2. **Runnable sessions** — tasks eligible to run.
3. **Live decode concurrency** — sequences actually decoding now.
4. **KV-resident tokens** — token states currently occupying HBM.
5. **Durable context** — checkpoints, summaries and artifacts outside the live KV pool.

Theoretical KV arithmetic is not a concurrency benchmark. The earlier estimates of ~14,000 32K contexts / ~3,600 128K contexts / ~470 1M contexts assume an available KV budget and a nominal bytes-per-token figure. They do not prove that the engine can admit, schedule, prefill, decode, or serve that many sessions at acceptable latency.

Do not place those session counts in capacity promises. Measure KV bytes/token for the actual model/runtime, allocator overhead, fragmentation, graph buffers, indexer buffers, Engram residency/offload, and host memory.

### 6. Swarm architecture: policy before framework selection

| Building block | Status | Function |
|---|---|---|
| Adaptive Resource Governor (ARG) | Candidate | Allocate live KV/context/compute dynamically; pressure-aware compact, suspend and resume sessions |
| Central Tool Execution Broker | Candidate | Serialize/lease shared side effects; enforce idempotency, locks and audit |
| Shared task/artifact graph | Candidate | Allow agents to reuse discoveries and coordinate dependencies without copying every full context |
| Independent agent workspaces | Candidate | Enable parallel code/research without shared-file corruption |
| Event-based lifecycle telemetry | Candidate | Report agent state, progress, blockers, resource pressure, checkpoints and outputs |
| Weighted-fair allocation with aging | Candidate | Allocate by marginal value and urgency while preventing starvation |
| Universal free-for-all shared writes | Rejected | Concurrency conflicts, duplicate actions and unrecoverable mutations |

**Balance principle:** keep the *reasoning and knowledge plane* open (agents can read, propose, critique, share evidence and request collaboration); govern the *side-effect plane* (shared writes, tool execution, deployments and scarce compute) with leases, ownership, idempotency and quotas. Do not restrict agents from helping each other merely to prevent file conflicts.

An equal token budget for every agent is not the target. Allocate by expected marginal task value, urgency, dependency criticality and resource cost, with aging/fairness controls and per-project minimum service. Measure useful completed work, not raw token volume.

### 7. Context/KV management concept

The proposed Adaptive Resource Governor is a **candidate algorithm**, not a selected external tool:

1. Each session has a minimum viable context, soft target, hard limit and durable checkpoint.
2. The governor monitors free KV blocks, HBM pressure, prefill queue, decode queue, latency and cache-reuse value.
3. Under pressure, it chooses specific low-marginal-value or idle sessions; it does not broadcast a simultaneous compaction request to all agents.
4. The selected agent checkpoints goal, constraints, decisions, evidence, open questions, tool state and artifact references.
5. The context manager compacts semantic history; KV manager separately evicts/offloads cached tensors. Never call these the same operation.
6. If a task still needs more context, preserve it as a resumable waiting session and retry when capacity returns.
7. Use staged admission, rate-limited compaction, hysteresis and queue aging to avoid synchronized compaction waves and starvation.

Detailed provisional design: [docs/architecture/ADAPTIVE_RESOURCE_GOVERNOR.md](docs/architecture/ADAPTIVE_RESOURCE_GOVERNOR.md).

### 8. Prior research before rental vs. mandatory hardware tests

**Do before renting:** map public recipes, issue/PR histories, exact hardware reports, kernel support, launch flags, model/checkpoint formats, host-RAM requirements and known failure modes. Ask maintainers for reproducible commit/image details, not generic "best settings".

**Must test on the rented four cards:** kernel combinations, true TP4 performance, DSpark acceptance, KV capacity, host-offload latency, prefill/decode scheduling, tail latency, model quality, recovery and multi-agent throughput. Online anecdotes cannot establish the interaction between all these components.

A focused question pack is maintained in [docs/research/MI300X_VALIDATION_QUESTIONS.md](docs/research/MI300X_VALIDATION_QUESTIONS.md).

### 9. Explicit corrections to earlier provisional claims

- The earlier 80–120 tok/s TP4 single-stream figure is not established by the evidence collected here.
- The earlier 40k–90k aggregate tok/s range was an extrapolation from per-GPU measurements, not a four-card measurement.
- The theoretical 32K/128K/1M session counts are not runnable-agent concurrency.
- Monokernel is not a blanket "never on gfx942" rejection: the current recipe includes it in an MI300X TP8 lane, but removes it from the TP4 points. For our four-card TP4 setup it is not selected.
- CPX/NPS4 helper-model placement is out of current scope; all four GPUs serve the same target model.

## Source register

1. [DeepSeek API changelog — 1214 update, 2026-12-14](https://api-docs.deepseek.com/updates/)
2. [vLLM DeepSeek-V4.1-Flash recipe](https://github.com/vllm-project/vllm/blob/main/recipes/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml)
3. [InferenceX MI300X benchmark page](https://inferencex.semianalysis.com/run/deepseek-v41-flash-on-mi300x)
4. [InferenceX run referenced by the vLLM recipe: #5058](https://github.com/SemiAnalysisAI/InferenceX/pull/5058)
5. [SGLang DeepSeek-V4.1 deployment documentation](https://github.com/sgl-project/sglang/blob/main/docs/cookbook/autoregressive/DeepSeek/DeepSeek-V4_1.mdx)
6. [FlashInfer ROCm documentation](https://docs.flashinfer.ai/)

**Next update rule:** every incoming conversation block must be compared against this register and the current roadmap. Add new evidence chronologically; supersede a decision only with a reason and a source/test reference.


## 2026-12-16 — Block 2: aggregate throughput priority and new compatibility evidence

### Objective change: optimize the whole swarm

The project owner has made **maximum aggregate swarm performance** the primary objective. Single-stream latency is secondary, subject to quality and tail-latency guardrails.

Primary evaluation:
- verified task goodput: completed tasks / wall-clock time on a fixed real-workload mix;
- accepted code-change goodput: independently accepted patches / hour;
- aggregate output/decode tok/s and prefill tok/s across the complete four-GPU replica;
- successful request throughput and quality/error rate.

Guardrails: p95/p99 end-to-end latency, failed/invalid requests, task quality, recovery rate, HBM/host-memory pressure and starvation. Never optimize raw token count at the expense of useful work.

### New vLLM evidence

| Evidence | Status / applicability | Decision effect |
|---|---|---|
| [vLLM #67853](https://github.com/vllm-project/vllm/pull/67853), merged | 4 × MI300X TP4, no monokernel; gfx942 layer-0 mHC seam optimization. Interactivity P50 +3.5% at c8; output tok/s/GPU +0.53% at c8 and +1.16% at c32 (one pair). | Keep current vLLM path; prefer current mainline gfx942 fix. Modest measured output-throughput effect, not a 1214 result. |
| [vLLM #67540](https://github.com/vllm-project/vllm/pull/67540), merged | 8 × MI300X TP8 only. Monokernel decode step 2.16× faster at c1 and 1.71× at c4; AgentX throughput/GPU +21–53% across c2–8. | Strong evidence for TP8, **not applicable as a selected four-GPU TP4 setting**. |
| [vLLM #67853](https://github.com/vllm-project/vllm/pull/67853) TP4 monokernel attempt | Does not start on MI300X TP4; reported available KV cache -5.33 GiB. | Keep TP4 monokernel rejected for this 4-GPU target. Not a blanket rejection of gfx942/TP8 or MI325X. |
| DSpark acceptance in #67853 | Real block verification mean 3.495 vs 3.519 baseline, but the PR predates 1214. AgentX throughput curves separately use synthetic 3.51. | Do not claim a measured 1214 acceptance length. Measure 1214 with real block verification. The separately cited 3.98/3.96 values in the supplied research are not traceable here to a 1214 MI300X run, so remain unverified. |
| [Current vLLM recipe](https://github.com/vllm-project/vllm/blob/main/recipes/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml) | Updated 2026-12-14; 1214 is an explicit opt-in FP8 checkpoint variant. The generic MI300X DSpark feature enables five-token drafting with adaptive verification; the AgentX preset keeps fixed verification for comparable benchmark runs. | DSpark(5) remains Candidate. Benchmark fixed vs adaptive verification on 1214 and the real swarm trace. |

### Engram host-memory sizing and performance

New source review resolves the memory budget more accurately.

- [vLLM #57491](https://github.com/vllm-project/vllm/pull/57491) is merged. It opens the ROCm host-offload path by changing CUDA-only guards to CUDA-alike checks.
- [vLLM #59045](https://github.com/vllm-project/vllm/issues/59045) documents the v0.30.0 AMD regression: the two Engram table layers remained on GPU, adding about 47.2 GiB per TP rank and causing startup OOM. The issue's local fix restored pinned-host offload.
- The current model recipe identifies vLLM 0.31.0 as the first release carrying the KV-offload and ROCm Engram gates required by the MI300X recipe. Keep cpu_offload=true explicit and verify the host-offload log on every rank.
- Engram footprint in the vLLM measurements is about 23.6 GiB per layer per rank; two layers give about 47.2 GiB per rank. At TP4 this implies roughly 188.8 GiB aggregate pinned host memory across four ranks. Budget at least this measured amount plus OS/runtime/allocator headroom; 256 GiB system RAM is a practical starting target, not a proven universal minimum. More RAM is required if host DRAM will also retain KV.
- #57491's throughput and KV-capacity measurements are on MI355X, not MI300X: TP4 KV capacity rose 43.2% while output throughput was statistically flat (~620.6 tok/s). This is supporting evidence for the design, not an exact MI300X guarantee.
- The same PR records a background/prefetch stream that overlaps Engram gathers with compute. Keep this built-in path; benchmark host bandwidth and prefill interference on MI300X.
- disk_offload_dir exists in the Engram configuration history but is not a substitute for the fast pinned-DRAM path. Keep disk-backed Engram as a separate experiment; do not make it the serving default.

**Decision:** pinned-host Engram offload remains Selected in the vLLM TP4 baseline. Host memory sizing and NUMA/bandwidth validation become pre-rental checks.

### FlashInfer and AITER: narrowed compatibility claim

AMD's current FlashInfer ROCm documentation lists MI300X support across several operations. Some prefill operations can select AITER; other paths use HIP. The AITER-backed operations have layout/dtype constraints (including NHD and matching FP16/BF16 query/KV for documented paths).

This is **not** a blanket transparent replacement for vLLM's DeepSeek-V4.1 sparse-attention/indexer implementation. Keep AITER as the vLLM MoE baseline and FlashInfer as an isolated kernel experiment. Promote only specific operations after exact V4.1 layout, dtype and numerical tests.

References: [AMD FlashInfer operation matrix](https://rocm.docs.amd.com/projects/flashinfer/en/latest/what-is-flashinfer.html), [AMD FlashInfer ROCm release notes](https://rocm.blogs.amd.com/artificial-intelligence/flashinfer-release2/README.html).

### SGLang: stronger TP4 evidence, still not a primary dependency

1. [SGLang #58337](https://github.com/sgl-project/sglang/pull/58337) is an **open Draft**, stacked on #53097. It contains actual DeepSeek-V4.1-Flash **1214, TP4, 4 × MI300X** tests at 128K context, but no speculative decoding. Token-parallel prefill lowers median TTFT about 12–15% in reported cases; decode throughput is essentially unchanged (543 → 549 tok/s). The same PR reports one in 6–16 sequential ~20K prompts stalling for 2.6–5.7 seconds, with P90 around 4.2–4.4 seconds vs 0.94 seconds when disabled. Its PR CI is not complete.
2. [SGLang #40351](https://github.com/sgl-project/sglang/pull/40351) is **closed without merge**. Its fork tested gfx942 TP8/EP8, found a paged-KV-store int32 offset overflow after cache offsets crossed 2 GiB, and reported 32.6 minutes / 576 requests without the earlier fault after the patch. This is important prior art and a regression-test target, not proof that mainline SGLang is ready for our four-GPU TP4 server.
3. [SGLang #36390](https://github.com/sgl-project/sglang/issues/36390) reports long-context output degradation for the related DeepSeek-V4-Flash FP8 model on MI300X/gfx942. It is **not direct proof of a 1214 failure**, but reinforces the need for long-context numerical validation. Current SGLang HIP code also disables a sparse-prefill path by default where output correctness is not established.

**Decision:** retain SGLang TP4 token-parallel prefill as a high-value Candidate for prefill-heavy swarm workloads. Do not replace vLLM or adopt its draft branch until the repeated-prompt stall is fixed, dependencies are merged, long-context correctness is verified, and aggregate goodput improves on the same trace.

### KV hierarchy and retention policy: do not hardcode LFU

Research results are workload-specific:

- [Where Should the KV Cache Live?](https://arxiv.org/abs/2609.16215), submitted 2026-09-14, evaluates placement with a discrete-event simulator calibrated by an execution-time predictor. Its 73.02× sessions/GPU and 62.04× lower cost/session come from the simulated HBM:DRAM:SSD capacity ratio (1:8:64), not an LFU policy gain. At batch-one decode, placement barely changes throughput; it mainly affects migration traffic and TTFT.
- The same study finds reuse-frequency placement best for its agent and document-QA workloads, while recency/LRU moves 2.30× less data for chat. Its shipped predicted-reuse implementation is byte-identical to recency; its genuine EWMA predictor trails reuse frequency in the tested agent/document workloads. Prefetching does not pay for migration bandwidth in its simulation.
- [BraidKV](https://arxiv.org/abs/2612.16196), submitted 2026-12-10, proposes bandwidth-demand-aware placement: split KV across tiers according to the time available to load it before computation stalls, not simply access frequency. The paper reports up to 90.7% less GPU stall time and 1.1–5.9× mean TTFT improvement over its compared systems on two agentic workloads and three models. This is research evidence, not an MI300X/1214 result; a ready-to-use implementation has not been established here.
- The [vLLM OffloadingConnector guide](https://docs.vllm.ai/en/latest/features/kv_offloading_usage.html) documents CPU and secondary/file tiers and states ROCm support, with asynchronous transfers. Exact DeepSeek-V4.1 paged-KV compatibility and gains on gfx942 still require testing.

**Decision:** tiered KV stays Candidate for session capacity and reduced re-prefill, not an assumed raw-decode accelerator. Test workload-aware policies: shared-prefix reuse frequency, session-aware lifecycle/recency, and BraidKV-style load-deadline placement. Do not select one global LFU/LRU policy or blanket prefetch.

### Roadmap status changes from Block 2

| Building block | Current status | Reason |
|---|---|---|
| Aggregate goodput benchmark | Selected | Primary project objective |
| SGLang TP4 token-parallel prefill | Candidate | 1214/4×MI300X prefill evidence; draft with stalls |
| DSpark 5 + adaptive/fixed verification A/B | Candidate | MI300X supported path; no measured 1214 acceptance curve |
| vLLM CPU/FS KV OffloadingConnector | Candidate | ROCm tier support; exact V4.1 layout and throughput unknown |
| Workload-aware KV placement (reuse frequency / BraidKV) | Candidate | Research-backed capacity and stall reduction; not MI300X-proven |
| Monokernel TP4 on 4 × MI300X | Rejected | TP4 HBM/KV budget; negative available KV in measured startup |
| Global LFU-only eviction | Rejected as a fixed policy | Chat and agent workloads prefer different policies; newer demand-aware approach exists |

## Updated source register

7. [vLLM #57491 — ROCm Engram host offload](https://github.com/vllm-project/vllm/pull/57491)
8. [vLLM #59045 — v0.30 AMD Engram offload regression](https://github.com/vllm-project/vllm/issues/59045)
9. [vLLM #63816 — gfx942 adaptive DSpark/mono routing fix](https://github.com/vllm-project/vllm/pull/63816)
10. [vLLM #67853 — gfx942 TP4 mHC entry seam](https://github.com/vllm-project/vllm/pull/67853)
11. [vLLM #67540 — gfx942 monokernel TP8](https://github.com/vllm-project/vllm/pull/67540)
12. [SGLang #58337 — gfx942 token-parallel prefill (Draft)](https://github.com/sgl-project/sglang/pull/58337)
13. [SGLang #40351 — gfx942 bring-up (closed, unmerged)](https://github.com/sgl-project/sglang/pull/40351)
14. [SGLang #36390 — related V4 Flash long-context correctness report](https://github.com/sgl-project/sglang/issues/36390)
15. [Where Should the KV Cache Live?](https://arxiv.org/abs/2609.16215)
16. [BraidKV](https://arxiv.org/abs/2612.16196)
17. [AMD FlashInfer operation support](https://rocm.docs.amd.com/projects/flashinfer/en/latest/what-is-flashinfer.html)
18. [vLLM KV OffloadingConnector](https://docs.vllm.ai/en/latest/features/kv_offloading_usage.html)
