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


## 2026-12-16 — Block 3: orchestration, cross-agent cache, tiering and context-compression landscape

### Objective and architecture boundary

The primary objective remains maximum aggregate verified swarm goodput on the four-GPU TP4 serving system. Do not equate exact prefix KV reuse, cross-worker KV transfer/offload, semantic context sharing between agents, text/tool-output compression, and model KV quantization. They operate at different boundaries and require different correctness tests. Native prefix caching reuses compatible exact token prefixes; it is not a general mechanism for injecting semantically similar KV states between different agent conversations.

### llm-d — deferred for the initial single TP4 replica

Evidence:
- [vLLM llm-d integration docs](https://docs.vllm.ai/en/stable/deployment/integrations/llm-d/) describe llm-d as a Kubernetes-native framework coordinating a fleet of vLLM instances.
- Its prefix-aware router sends a request to a replica with a matching prefix. The published 3× output-throughput / 2× TTFT result is for Llama 3.1 70B on AMD MI300X versus round-robin, not DeepSeek 1214.
- The router's unit of choice is a replica/worker endpoint. Our initial four cards are required by one TP4 model replica; there is no second full replica among those same four cards to route to.

**Decision:** Deferred. Do not put llm-d in the initial four-GPU runtime. Revisit for a Kubernetes multi-replica / multi-node deployment, where there are multiple full model endpoints or independently scalable prefill/decode pools. Prefix-aware routing must be measured against the actual number of replicas and shared-prefix hit rate.

### NVIDIA Dynamo — useful router capabilities, but not an initial dependency

Evidence:
- Current [Dynamo native KV offloading docs](https://docs.nvidia.com/dynamo/knowledge-base/modular-components/backends/v-llm/native-kv-offloading) document vLLM KV events and event-driven KV routing. The support matrix marks aggregated event-driven routing validated, TP>1 validated at TP2, shared-pool routing still in progress, and P/D with MultiConnector not yet fully validated.
- The current vLLM DeepSeek V4.1 recipe documents a Dynamo sidecar path, but its explicit benchmark caveat says the B300 Dynamo deployment used the original 0909 checkpoint; 1017 and 1214 were not covered by that validation. It is not proof of Dynamo + 4 × MI300X + 1214.
- A router needs meaningful worker/replica choices to improve locality. A single TP4 vLLM endpoint has no alternate replica to route to.
- The proposed 2+2 prefill/decode split is not feasible for the initial MI300X setup under the current recipe's TP2 memory result. It cannot be made valid merely by adding a router.

**Decision:** Deferred for the initial node. Keep as a future multi-replica/KV-event routing candidate only after a supported worker topology exists. Do not run Dynamo and llm-d as two competing frontends. Any combined design must define one ingress/router owner and explicitly tested integration boundaries.

### llm-d vs Dynamo — not a plug-and-play stack pair

[Kaito PR #1995](https://github.com/kaito-project/kaito/pull/1995), merged 2026-04-30, is a Kubernetes integration comparison. It recommends llm-d for that project's K8s-native P/D deployment because of its Gateway API/InferencePool alignment and looser coupling; it describes Dynamo as requiring its own NATS/service-discovery infrastructure. This is a deployment-specific recommendation, not a universal proof that one is faster or that both can automatically be combined.

**Decision:** Treat them as alternative orchestration/control-plane approaches until a concrete topology calls for composition. Sharing a Gateway API endpoint concept does not make their routing, membership, KV-event and lifecycle control planes interchangeable.

### LMCache — high-priority KV-offload candidate, not an unconditional win

[LMCache's MI300X benchmark](https://blog.lmcache.ai/en/2026/05/12/benchmarking-lmcache-for-multi-turn-agentic-workloads-on-amd-mi300x/) used 739 anonymized Claude Code traces, MiniMax-M2.5, 2 × MI300X and vLLM 0.19.0 with LMCache built for ROCm.

Under the reported stress case (32 users, 100K context), CPU-DRAM LMCache versus HBM-only prefix caching delivered 3.0× lower average TTFT and 2.3× more completed requests. The same report says HBM prefix cache wins at low load; LMCache overhead is not worthwhile when the working set fits in HBM. It also reports that PYTHONHASHSEED=0 is required for consistent cache keys.

**Decision:** Candidate, prioritized for a controlled comparison with the native vLLM OffloadingConnector on our fixed 1214 workload. Do not assume the MiniMax/2-GPU result transfers to DeepSeek 1214 TP4, and do not add LMCache as a dependency until the exact paged KV layout, connectors and ROCm build are verified.

### Apohara ContextForge — reject cross-agent KV sharing as the default performance path

The project exists and exposes a vLLM plugin, safety/JCR code and compression components. However, its own current [README and GATE #0 report](https://github.com/SuarezPM/Apohara_Context_Forge) record that its mechanical ROMY cross-agent KV-sharing hypothesis was abandoned after a one-MI300X comparison against vLLM Automatic Prefix Caching: about 21.8% lower aggregate throughput and 147% higher TTFT than APC alone. The project repositions ROMY as a judge-isolation/safety contract, not a cache-speedup mechanism.

The published [vLLM plugin package](https://pypi.org/project/apohara-vllm-plugin/) also states that its default plugin surface can be no-op telemetry unless real ContextForge dependencies are injected, and that cross-worker KV transfer is wired separately through a KV-transfer connector such as LMCache.

**Decision:** Rejected as a default cross-agent KV-throughput layer. Do not put Apohara + LMCache into the active stack on the assumption that Apohara performs the transfer. Revisit its safety/isolation and prompt-compression components only as separate experiments with explicit quality and latency tests; no 1214 TP4 combined result is established.

### Copium — candidate for tool-output/context compression, not KV quantization

[Copium](https://github.com/iKislay/copium) is an existing local proxy/context-management project. Its README describes tool-output and schema compression, repeated-output deduplication, shared context, incremental checkpoints and reversible retrieval. It reports its own benchmarks/production telemetry, including about 52 ms median proxy overhead and a 4.8% median compression rate across all requests, with larger savings on heavy tool workloads. Its own HTML extraction benchmark falls from F1 0.958 to 0.919, so “zero quality loss” must not be assumed.

**Decision:** Candidate for a bounded application-layer A/B test. It can reduce prompt/pre-fill work by compacting tool outputs and context before inference, but it does not compress the model's live GPU KV tensor pool in the same way as KV quantization or offload. Test on representative SUPER tool outputs, with exact retrieval/checkpoint tests and task-quality gates. Do not trust the headline compression ratio as a guaranteed swarm throughput gain.

### SparseEngine — research-stage alternative engine

[SparseEngine, arXiv:2609.39068](https://arxiv.org/abs/2609.39068), describes a ground-up sparse-first inference engine with 15 methods, Chain Cache and prefix-cache pruning. Its paper reports large gains for its tested methods/workloads; no direct DeepSeek-1214 + gfx942/MI300X validation has been established in this audit. It is an engine-level alternative, not a drop-in vLLM cache plugin.

**Decision:** Deferred research candidate. Do not replace vLLM or mix its cache representations into the current runtime without a complete model/backend compatibility port and exact-hardware correctness/performance tests.

### Connex — future scale-out/failover candidate

[Connex](https://github.com/HeterInfra/connex) provides endpoint mobility and failure/replica migration primitives, with vLLM/SGLang plugins for documented PP, PD, TP, EP and agent-session scenarios. Its published measured examples include Llama-3-8B on A40/InfiniBand and multi-replica pipeline tests; they are not MI300X + DeepSeek 1214 results. Agent-session migration may re-prefill lost KV state.

**Decision:** Deferred until multi-node or elastic-replica deployment is a real requirement. It is not a KV-sharing speedup or a requirement for one local TP4 model endpoint.

### QuantCore — unverified identity/claim

The supplied “QuantCore” 4→3→2-bit dynamic KV compression claim could not be tied to a verifiable repository, paper or maintainer source during this audit.

**Decision:** Unverified; not in Roadmap. Add only when an exact URL/project identity and reproducible target compatibility evidence are supplied.

### Other proposed application-layer tools

- **optillm:** Best-of-N/MCTS can add extra inference requests and tokens. Candidate only for task classes where quality gain per GPU-second outweighs the compute cost; not a global throughput optimization.
- **DSPy:** offline prompt/program optimization; orthogonal to serving. Test for fewer prompt tokens or higher task success, but do not add as a runtime dependency.
- **Letta:** persistent agent memory/state, not a GPU/KV scheduler. Defer until a concrete durable-memory requirement and state interface are defined.
- **Qdrant / rerankers / Docling / LLMLingua-2:** application retrieval and prompt-preparation tools. Select per workload only after end-to-end goodput and retrieval-quality tests; not a mandatory inference foundation.

### Agent-led optimization system — new architecture candidate

Add a controlled optimization swarm after the first stable server launch:
- parallel research/compatibility/patch/static-test/log-analysis agents;
- one experiment registry and one GPU-lease controller;
- one benchmark run at a time across all four GPUs for isolated TP4 measurements;
- many agent requests batched together through the single serving endpoint for realistic concurrency tests;
- independent correctness reviewer and architecture steward;
- branch/image-based promotion with rollback.

This is not “one GPU per agent”. Four MI300X are the shared TP4 inference resource. Research and code preparation can run in parallel on CPU/control-plane resources; GPU tests must be serialized or intentionally run as a contention workload. No agent may silently rewrite the live serving build.

Full plan: [docs/architecture/AGENT_DRIVEN_OPTIMIZATION.md](docs/architecture/AGENT_DRIVEN_OPTIMIZATION.md). Reusable discovery procedure: [.agents/skills/architecture-landscape-research/SKILL.md](../../.agents/skills/architecture-landscape-research/SKILL.md).

### Roadmap status changes from Block 3

| Building block | Status | Reason |
|---|---|---|
| Architecture landscape research skill | Selected (process) | Reproducible external compatibility discovery |
| Agent-led optimization lab | Candidate | Parallel research + controlled full-node tuning |
| LMCache CPU KV offload | Candidate | MI300X agentic stress benchmark; exact 1214 TP4 untested |
| Copium tool/context compression | Candidate | Reduce repeated tool-output prefill; quality/overhead need tests |
| llm-d | Deferred | Requires multi-replica/Kubernetes topology to exploit routing |
| Dynamo KV router | Deferred | One TP4 endpoint has no routing locality choice; 1214 MI300X validation absent |
| Apohara ROMY cross-agent KV sharing | Rejected | Its own GATE #0 lost to native APC |
| SparseEngine | Deferred | Replacement engine; no gfx942/1214 result established |
| Connex | Deferred | Multi-node mobility/failover, not initial single-node need |
| QuantCore 4→3→2-bit claim | Unverified | No exact project/source identified |

## Additional source register

19. [llm-d integration and MI300X benchmark summary](https://docs.vllm.ai/en/stable/deployment/integrations/llm-d/)
20. [Dynamo native KV offload/router support matrix](https://docs.nvidia.com/dynamo/knowledge-base/modular-components/backends/v-llm/native-kv-offloading)
21. [Kaito Dynamo vs llm-d comparison PR #1995](https://github.com/kaito-project/kaito/pull/1995)
22. [LMCache MI300X multi-turn agentic benchmark](https://blog.lmcache.ai/en/2026/05/12/benchmarking-lmcache-for-multi-turn-agentic-workloads-on-amd-mi300x/)
23. [Apohara ContextForge current README / GATE #0](https://github.com/SuarezPM/Apohara_Context_Forge)
24. [Apohara vLLM plugin](https://pypi.org/project/apohara-vllm-plugin/)
25. [Copium repository](https://github.com/iKislay/copium)
26. [SparseEngine paper](https://arxiv.org/abs/2609.39068)
27. [Connex repository](https://github.com/HeterInfra/connex) and [SIGCOMM project summary](https://yanyinglin.github.io/projects/connex/)
28. [Reddit: NVMe tier vs DRAM for agentic KV (MI355X/MoRI, not MI300X)](https://www.reddit.com/r/Vllm/comments/1ya2t0f/we_skipped_the_host_dram_tier_and_put_vllms/)
29. [Reddit: sub-agent KV swap discussion (community report, not vLLM proof)](https://www.reddit.com/r/LocalLLaMA/comments/1vo5im4/what_kv_cache_tricks_do_you_guys_do_with_your/)
30. [Reddit: prefix cache miss diagnostics discussion](https://www.reddit.com/r/Vllm/comments/1xt518x/why_did_my_vllm_sglang_prefix_cache_miss_an/)


## Capability contract retained after Apohara ROMY rejection

The rejection of Apohara ContextForge's ROMY cross-agent KV-sharing performance path does **not** mean SUPER should abandon the function it was meant to provide.

**Retained capability: Shared Context Efficiency Layer.** Reduce duplicated context preparation, prefill work and memory overhead across agents while preserving provenance, exactness and task quality. Keep implementations replaceable and test these mechanisms separately:

1. Native automatic prefix caching for exact compatible token prefixes.
2. Application-level context compilation, canonicalization, tool-output deduplication and reversible retrieval.
3. Durable shared artifacts and task/evidence retrieval, which may reduce repeated discovery and prompt assembly but still incur prefill when text is re-injected.
4. Compatible KV offload/transfer between supported tiers or workers, with matching model, tokenizer, layout, dtype, block metadata and connector contracts.
5. Direct cross-agent KV reuse only as a separate research hypothesis; semantic similarity between contexts is not proof that KV states are interchangeable.

Apohara's own GATE #0 reported that ROMY cross-agent KV sharing lost to native APC on its tested setup (about 21.8% lower aggregate throughput and 147% higher TTFT). Keep that implementation Rejected as the default throughput route. Do not treat LMCache as a drop-in semantic sharing mechanism: it is a separate compatible KV movement/offload path. ROMY judge-isolation/safety behavior and prompt compression are separate capabilities, not reasons to reintroduce the rejected sharing path.

A future out-of-the-box tool may replace this implementation if it satisfies the capability contract and passes exact SUPER workload tests. Required metrics: repeated prompt tokens avoided, APC hit/reuse, prefill tokens and time, transfer bytes and stalls, CPU overhead, quality/recall, task goodput and p95/p99. Record interface ownership and ensure there is no duplicate cache, routing or state authority.

## New operational control-plane decisions — 2026-12-16

- **Selected (process):** universal SUPER Goodput Optimization, Repository Archaeology and Controlled GPU Experiments skills.
- **Candidate:** Experiment Registry, GPU Lease Controller, Benchmark Runner/Observer and shared event/task/artifact graph. Their data contracts and one-window operating design are documented; implementation and hardware validation remain outstanding.
- **Selected (policy):** all agents may prepare independent candidate versions and run approved checks, but no agent may silently alter the live production runtime.
- **Selected (policy):** parallelize engineering and candidate preparation; serialize isolated GPU benchmark runs behind one full TP4 lease. Measure many-agent concurrency through one shared endpoint in one workload.
- **Candidate capability:** Shared Context Efficiency Layer remains required and replaceable even though Apohara ROMY cross-agent KV sharing is Rejected.


## Continuous Co-Evolution control block — 2026-12-16

**Status:** Candidate architecture refinements; formulas and policy thresholds require calibration on the exact target. No mechanism is claimed implemented or benchmarked.

Added capability requirements:
- Open Book live agent directory and task/resource state, with pull-based context retrieval rather than transcript broadcast.
- Workflow DAG critical-path attribution and downstream blocker tracking.
- Request/task/experiment/config provenance, including KV eviction-victim and recompute events.
- Separate raw observations, adjusted descriptive estimates and causal treatment effects.
- Switchback block states, measured washout/carryover, sequential inference and autocorrelation-aware uncertainty.
- SRPT-style remaining-work signal combined with blocker boost, priority aging, fairness floors and anti-gaming quotas.
- Calibrated KV high/low watermark admission with hysteresis; no universal hardcoded occupancy threshold.
- Reasoning-effort elasticity by task class and constrained per-step profile selection.
- MAP-Elites-style niche archive plus safe contextual selection among prevalidated profiles.
- Graceful checkpoint-drain with durable workflow/tool state and explicit replay accounting; no unsupported promise of exact KV preservation.
- Semantic context compaction with immutable source artifacts.
- Version-scoped evidence freshness, prediction calibration and causal bisection.

The formulas, assumptions, failure modes and incremental implementation order are specified in [docs/architecture/CONTINUOUS_COEVOLUTION_CONTROL.md](docs/architecture/CONTINUOUS_COEVOLUTION_CONTROL.md). The experiment catalog adds corresponding P0–P3 validation tasks.