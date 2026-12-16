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
