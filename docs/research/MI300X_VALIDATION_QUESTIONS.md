# MI300X / DeepSeek-V4.1-Flash-1214 — External Validation Questions

**Purpose:** collect evidence before renting hardware. Ask maintainers and practitioners for exact configurations, commits, logs and measurements. Social posts are leads, not proof.

## Evidence requested in every answer

Ask respondents to include:
- exact GPU SKU, physical GPU count and topology (TP/EP/DP/DCP);
- exact checkpoint (0909 / 1017 / 1214), weight format and KV/indexer dtype;
- serving engine, commit/tag, ROCm/driver/PyTorch versions and container digest;
- complete launch command and environment variables;
- workload, prompt/output distribution, warmup, sample count and concurrency;
- TTFT and TPOT/ITL percentiles, prefill tok/s, decode tok/s and whole-replica throughput;
- HBM/KV usage, host RAM/bandwidth and correctness/quality results;
- public issue/PR, config or raw logs that reproduce the claim.

Always distinguish per-GPU, per-replica and whole-system numbers, and measured from projected/synthetic values.

## Questions for X, GitHub Discussions and project maintainers

### A. Exact MI300X TP4 baseline
1. Has anyone run DeepSeek-V4.1-Flash-1214 on **4 × MI300X (gfx942), TP4**? Please share exact commit, image digest, launch command and raw throughput/latency.
2. Is the current vLLM MI300X recipe fully verified on 1214, or only format/memory-layout compatible with a 0909/1017 benchmark lane?
3. Which ROCm nightly, driver, PyTorch and vLLM commit are currently stable for MI300X TP4? Which combinations fail?
4. What host RAM capacity, NUMA binding, pinned-memory settings and memory bandwidth are needed for Engram CPU offload at TP4?

### B. Decode, speculation and kernels
5. The MI300X AgentX preset removes \`--monokernel\` for TP4 but keeps a TP8 lane. Is there a tested TP4 patch/branch that enables it safely on four MI300X? What are memory overhead and latency results?
6. What DSpark draft count and real acceptance length do you observe on checkpoint 1214 at concurrency 1, 4, 8, 16 and 32? Are throughput reports using synthetic acceptance controls?
7. On gfx942, which AITER MoE path is selected (CK vs Triton), and which explicit settings improve throughput without hurting correctness?
8. Which FlashInfer MLA/sparse-attention/decode kernels actually support DeepSeek V4.1's paged KV layout on gfx942? Please provide the working flags, commit and comparison against AITER/native vLLM.
9. What attention/indexer backend is best at low vs high concurrency on MI300X TP4? Provide latency/throughput curves, not only a peak.

### C. Alternative engines and cache
10. Has anyone served this exact model on SGLang + MI300X/gfx942 (not MI355X)? Which preview image/commit, flags and known failures?
11. Does RadixAttention work with V4.1's paged KV layout on ROCm? Which operations are cached: prefill only, decode, or both?
12. Has HiCache been tested on MI300X ROCm for this model? What L2 host-pinned and L3 storage tiers are usable, and what are the transfer/replay costs?
13. Are there reproducible Moreh/MoAI or other serving results for this exact model and four MI300X? Which kernels/features account for the gain?

### D. Parallelism and four-GPU topology
14. On exactly four MI300X, has TP4 beaten any EP/DP/DCP arrangement for this checkpoint and workload? Share the concurrency frontier and memory use.
15. Is any 2-prefill + 2-decode disaggregation feasible without a working TP2 model instance? What minimal GPU count and per-role parallelism are required?
16. Does SPX/NPS1 outperform NPS4 for one TP4 model workload on MI300X? Please include NUMA locality, HBM throughput and inter-GPU communication measurements. We are not splitting the cards to run helper models.

### E. Dynamic context and swarm scheduling
17. Which runtime APIs expose live KV blocks, per-session context usage, admission control, pause/resume and safe eviction on vLLM ROCm?
18. What context compaction/checkpoint format has proven safe for long coding-agent tasks? How do you validate that summaries preserve constraints, decisions, tool state and task correctness?
19. Which policy works best for deciding whose context to compact/offload first: marginal progress per KV byte, priority, age, cache reuse, deadline or dependency impact?
20. How do you prevent a synchronized compaction wave when many sessions simultaneously hit memory pressure? Any production hysteresis, token-bucket or staged-preemption designs?
21. Which agent tool brokers reliably prevent duplicate writes/tool calls while allowing agents to share findings, review each other and work in parallel?

### F. Aggregate swarm goodput
25. Which fixed agentic traces best represent our real coding swarm, including prefill/decode mix, tool wait time, shared prefixes and long-context growth?
26. At concurrency 8/16/32/64/128, what settings maximize aggregate output tok/s and verified task goodput while keeping p95/p99 latency and quality within limits?
27. Does DSpark with five drafts and adaptive verification outperform fixed block verification on 1214 at each concurrency? What are real (not synthetic) acceptance curves?
28. What proportion of total GPU time is prefill, decode, verification, queueing and idle time in multi-agent runs?

### G. KV hierarchy and Engram
29. On TP4, confirm actual pinned Engram host memory per rank and in aggregate. Does 256 GiB RAM leave sufficient NUMA-local headroom, or is 512 GiB needed for a DRAM KV tier?
30. Does the vLLM OffloadingConnector support the exact DeepSeek V4.1 paged KV layout on gfx942? Compare HBM-only, CPU DRAM and file/SSD tiers at fixed aggregate workload.
31. Compare LRU, reuse-frequency/LFU and session-aware retention on our trace. Which policy minimizes migration/re-prefill while maximizing completed tasks/hour?
32. Is there a working BraidKV implementation, or only the paper? Can its layerwise load-deadline placement be integrated with the current runner without stalling decode?
33. Which prefetch schemes have measured overlap on MI300X? What PCIe/NUMA/host-bandwidth cost appears at high concurrency?
34. How do explicit session-completion signals and content-addressed shared-prefix identity affect KV retention and duplicate context storage?

### H. SGLang TP4 prefill candidate
35. What is the current status of #58337 and its stacked dependency #53097? Has the repeated ~20K prompt stall been fixed and CI passed?
36. Does token-parallel prefill improve aggregate task goodput, not just median TTFT, on a realistic mixed prefill/decode swarm trace?
37. Can the candidate run with DSpark and 1M context on MI300X TP4? Which exact commits and flags are required?
38. Which gfx942 fixes from #40351 are merged into main, especially int64 paged-store offsets and long-duration radix-cache correctness?

### I. Routers and distributed orchestration
40. On a single TP4 endpoint using all four MI300X, what measurable benefit would llm-d or Dynamo provide when there is no second full replica to route to?
41. Which Dynamo vLLM KV-event features are tested on ROCm/gfx942, and which are only validated on CUDA or another model/GPU?
42. What is the minimum GPU/node topology for useful prefill/decode disaggregation of this 552B checkpoint? Can each role independently fit the model and a usable KV pool?
43. Does a combined llm-d + Dynamo deployment have one ingress/router owner, and which component owns service discovery, KV locality and P/D control?

### J. Offload and context compression candidates
44. Does LMCache's ROCm connector work with DeepSeek-V4.1-Flash-1214 paged KV and TP4? Compare it against vLLM native OffloadingConnector using our trace at low and high HBM pressure.
45. Which LMCache version/build requires PYTHONHASHSEED=0 and what cache-key behavior changes across workers?
46. Does Copium compress the actual SUPER tool outputs/schema/context used in our coding agents? Measure tokens saved, CPU/proxy overhead, recall, accepted-patch rate and retrieval/reversal correctness.
47. Does any exact QuantCore project/repository implement the described dynamic 4/3/2-bit KV quantization? What model layouts and ROCm architectures are supported?
48. Does SparseEngine have a reproducible MI300X/gfx942 port for DeepSeek V4.1, or only paper-level results on other hardware/models?
49. Which Connex vLLM/SGLang plugin versions are upstream/merged, and what hardware/network/model combinations have been reproduced beyond A40/Llama demos?

### K. Agent-led optimization
50. Which tools can safely expose vLLM queue, KV, prefill/decode, graph and GPU-utilization signals to an external benchmark controller?
51. How can an experiment runner lease all four TP4 GPUs, version candidate containers, collect raw traces and automatically roll back without competing with live serving?
52. Which agent swarm systems support independent branches/worktrees, benchmark ownership, artifact lineage and review gates?
53. How should the optimizer allocate a dynamic budget between live serving, correctness evaluation and performance experiments without contaminating benchmark results?

### L. Failure reports and project history
55. Which open issues/PRs block MI300X gfx942, DeepSeek V4.1, DSpark, AITER or FlashInfer?
56. Which apparently successful configurations fail at long context, prefix hits, graph capture, high concurrency, restarts or host-memory pressure?
57. Which related DeepSeek V4 ROCm correctness bugs are fixed in current mainline versus fork-only patches?
58. Which benchmark setups are misleading (synthetic acceptance, prompt mix, per-GPU normalization, warmup or assumed cache hits)?

## Suggested X search queries

Use separate targeted searches rather than one broad "best setup" question:

- \`"DeepSeek-V4.1-Flash" "MI300X" TP4\`
- \`"DeepSeek-V4.1-Flash-1214" ROCm\`
- \`"MI300X" "DSpark" vLLM\`
- \`"MI300X" "monokernel" TP4\`
- \`"gfx942" AITER MXFP4 DeepSeek\`
- \`"gfx942" FlashInfer MLA sparse\`
- \`"DeepSeek V4.1" SGLang MI300X\`
- \`"MI300X" "Engram" pinned memory\`
- \`"DeepSeek V4.1" HiCache ROCm\`
- \`"MI300X" prefill decode disaggregation\`

When posting, ask for a reproducible config and actual run artifacts. Avoid asking respondents to endorse a whole stack without isolating the variable.

## How to triage replies

| Reply evidence | Treatment |
|---|---|
| Exact 4 × MI300X + 1214 + reproducible commit/log | Strong candidate for direct replication |
| Exact MI300X, but 0909/1017 | Useful baseline; repeat on 1214 |
| MI355X/MI325X only | Related evidence; not assumed compatible |
| Generic "ROCm works" or a tok/s headline | Lead only; ask for config and metric definition |
| Linear scaling projection | Not a measurement |
| No checkpoint/commit/command/workload | Unverified; keep out of Selected decisions |

External research narrows the experiment matrix. It cannot replace direct tests on the rented 4 × MI300X system.
