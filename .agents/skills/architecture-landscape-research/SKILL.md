---
name: architecture-landscape-research
description: Research existing inference, GPU-kernel, KV-cache, agent orchestration and scheduling tools; verify exact compatibility and real-world results before changing SUPER architecture.
---

# Architecture Landscape Research Skill

## Trigger

Use this skill before proposing, selecting, replacing or integrating any software building block for SUPER. It is mandatory when the task asks for SOTA tools, performance optimization, MI300X compatibility, KV/context management, agent-swarm coordination, or comparison of serving frameworks.

The target is one DeepSeek-V4.1-Flash-1214 serving system across four AMD MI300X GPUs. The primary objective is maximum aggregate verified swarm goodput, not minimum single-request latency.

## 1. Freeze the question before searching

Read:
- ROADMAP.md
- ARCHITECTURE_DECISIONS.md
- AGENTS.md
- the relevant architecture and benchmark documents

Write a short target contract:
- model repository and exact checkpoint/revision;
- physical GPU SKU/count and target topology;
- ROCm/driver/PyTorch/runtime versions where known;
- serving engine and exact commit/image;
- workload class and concurrency range;
- primary metric and quality/reliability guardrails;
- current selected implementation that a candidate must beat.

Do not let a tool's marketing description redefine the objective.

## 2. Search the landscape, not just tool names

Search both primary engineering sources and practitioner discussions.

### Primary sources (highest priority)
1. Official project docs, release notes, compatibility matrices and install guides.
2. GitHub repositories, code, issue threads, PR diffs, review comments, CI runs and benchmark artifacts.
3. Vendor documentation and reference implementations (AMD ROCm, vLLM, SGLang, NVIDIA Dynamo, Red Hat/llm-d, storage/transport vendors).
4. Research papers, supplementary material, artifacts and author-maintained repositories.
5. Official benchmark dashboards and raw trace/configuration repositories.

### Practitioner and developer sources (discovery and failure reports)
- X.com: project/maintainer posts, replies, launch notes, benchmark threads and reports of regressions.
- Reddit: especially r/vllm, r/LocalLLaMA, r/LocalLLM, r/AMD, r/ROCm and framework-specific communities.
- GitHub Discussions, Discord/Slack public archives, Hacker News, Hugging Face discussions, technical blogs and conference talks.

Use X/Reddit to discover candidate approaches, real failure modes, workloads and maintainers to ask. Treat posts as leads, not proof. Verify important claims against code, current docs, PRs or reproducible tests. A search with no indexed result does not prove that no discussion or implementation exists.

### Search query pattern

Combine:
- exact model/checkpoint + GPU SKU + engine;
- kernel/backend + architecture code (for MI300X use gfx942);
- feature + engine + ROCm;
- issue/PR number + regression/benchmark;
- workload + cache/scheduler + hardware;
- project names + MI300X, ROCm, DeepSeek, TP4, agentic, KV cache, prefill, decode.

Search synonyms and old names. Search recent release history and closed/merged PRs as well as open PRs. Compare the date a benchmark was run with the publication/update date.

## 3. Audit each candidate deeply

For every candidate, inspect:
- repository identity, owner, license, latest commit, release/tag, maintenance activity and open/closed issues;
- documented architecture, interfaces, install/runtime dependencies and required services;
- exact hardware support, device architecture, operating system and runtime versions;
- exact model/checkpoint, quantization, attention/KV layout and tokenizer assumptions;
- integration boundary: engine plugin, kernel library, router, KV-transfer connector, application proxy, memory store or full replacement engine;
- benchmark command, GPU count, workload, concurrency, warmup, sample count and metric definitions;
- correctness tests, numerical tolerance, tool-call behavior and long-context behavior;
- startup/memory requirements, CPU RAM/bandwidth, network/RDMA, storage, orchestration and operational overhead;
- failure reports, known workarounds, reverted patches and abandoned hypotheses;
- whether claimed features are enabled by default, actually executed, merely wired, or no-op placeholders.

Read project audit/changelog/limitations documents. Search for words such as “known issue”, “not supported”, “workaround”, “abandoned”, “reverted”, “experimental”, “draft”, “no-op”, “not validated” and “TODO”.

Never infer compatibility from a generic badge such as “ROCm supported” or from a different GPU generation.

## 4. Evidence grades

Assign the strongest grade actually supported:

| Grade | Evidence |
|---|---|
| E0 — Claim | Social post, README claim, benchmark headline or unverified summary only |
| E1 — Exists | Maintained repository/package and documented interface |
| E2 — Platform | Hardware/runtime path or CI support for the relevant GPU architecture |
| E3 — Model smoke | Exact model/checkpoint and relevant hardware start, serve and pass correctness checks |
| E4 — Measured | Reproducible benchmark on the exact hardware/model/configuration and stated workload |
| E5 — Combined | Reproducible full-stack combination improves aggregate goodput against the current baseline without unacceptable regression |

Always annotate scope. A 2× MI300X / MiniMax result is useful evidence for a 4× MI300X / DeepSeek experiment, but it is not E3/E4 for that target. A TP8 result does not prove TP4 compatibility. A synthetic acceptance length is not a real acceptance measurement.

## 5. Build a compatibility graph

Do not produce a flat shopping list. For each pair or stack, identify:
- the interface connecting them;
- which component owns routing, scheduling, cache events, KV movement and lifecycle;
- shared dependencies and version constraints;
- incompatible assumptions or duplicated responsibilities;
- whether the integration is documented, CI-tested, hardware-tested or merely theoretically possible.

Check especially for:
- two routers trying to own the same traffic;
- two cache layers duplicating the same prefix/offload responsibility;
- different KV block sizes, dtypes, layouts, hashes or salts;
- incompatible tokenizer/system/tool prefixes;
- CPU offload competing with Engram and other host-memory consumers;
- multiple tools each claiming to manage agent state or context compaction;
- two inference engines both trying to own admission/batching;
- experimental plugins that silently do nothing when optional dependencies are absent.

A combined stack is not validated until the specific data path is known and tested.

## 6. Priority order for external questions

Use this order. Do not spend most research time on future multi-node orchestration while basic four-GPU compatibility remains uncertain.

### P0 — Can the target start and remain correct?
1. Exact DeepSeek-1214 checkpoint on 4 × MI300X/gfx942: current tested runtime, commit, image, model format and launch recipe.
2. HBM fit, Engram offload, host RAM/NUMA, KV/indexer workspace and startup stability.
3. Known gfx942 kernel, graph-capture, cache-layout, overflow, tool-call and long-context correctness bugs.
4. Which flags/configuration actually work at TP4; do not copy TP8/MI325X settings.

### P1 — What maximizes aggregate inference goodput?
5. Real DSpark acceptance and fixed/adaptive verification across concurrency and workload classes.
6. AITER vs specific FlashInfer/native kernels for the exact operations/layouts used by V4.1.
7. Continuous batching, chunked/token-parallel prefill, decode scheduling, graph capture and batch-size trade-offs.
8. Aggregate decode and prefill throughput, successful requests and verified tasks/hour on realistic agent traces.

### P2 — Where does memory/cache pressure become the bottleneck?
9. Native prefix caching vs LMCache vs native CPU/file offloading; identify the load crossover where each wins.
10. KV format compatibility, eviction, reuse frequency, session-aware retention, tiering, SSD/NVMe and transfer bandwidth.
11. Context/tool-output compression: token savings, quality loss, reversibility, CPU overhead and reduced prefill work.
12. Engram, KV and general host-memory competition; measure host bandwidth and NUMA placement.

### P3 — How should agents share compute and knowledge?
13. Session identity, cache locality, shared exact prefixes, task/artifact graph and durable state.
14. Admission control, GPU-time budgets, fairness, queue aging, suspend/resume and staged compaction.
15. Tool execution leases, idempotency, conflict prevention and independent verification.
16. Which agent-framework/memory/RAG tools add measurable task goodput rather than just another abstraction layer?

### P4 — What is useful only after scale-out?
17. Kubernetes-native multi-replica routing, Dynamo, llm-d, prefill/decode disaggregation, NIXL/MoRI, Connex and elastic failover.
18. Number of full model replicas, minimum GPUs per role, network fabric, service discovery and host-memory requirements.
19. Whether the extra control plane and transport overhead are justified by measured goodput.

## 7. Required research output

Return:
1. Executive conclusion: what changes and what does not.
2. Candidate table with role, status, evidence grade, exact tested environment and main limitation.
3. Compatibility graph or concise stack diagram.
4. Positive and negative evidence, including abandoned experiments.
5. Questions ranked P0–P4, with primary maintainer/repo links.
6. Minimal experiment matrix to resolve remaining uncertainty.
7. Proposed roadmap delta using only short rows: component, function, reason, status.
8. Full reasoning and citations in ARCHITECTURE_DECISIONS.md; only current choices/candidates in ROADMAP.md.

Every claim must retain source URL, author/project, publication date, event/test date if different, commit/PR/tag and test scope where available. Keep raw logs and configs as artifacts where possible.

## 8. Status policy

- **Selected:** meets the target and is supported by E4/E5 evidence, or is an unavoidable baseline dependency with a documented exact recipe.
- **Candidate:** plausible and worth a bounded test; exact advantage or compatibility is not yet demonstrated.
- **Deferred:** useful only after a dependency, hardware expansion or workload exists.
- **Replaced:** superseded by a better current choice; historical only.
- **Rejected:** incompatible, redundant, out of scope, or directly lost a controlled comparison.

Do not move a component to Selected based on a star count, social consensus, paper headline or another GPU's benchmark. Do not put Replaced/Rejected components into the active Roadmap.

## 9. Protect the current system

Research agents may explore freely and propose changes. Code changes go to isolated branches/config snapshots. No agent may silently alter the canonical serving runtime or promote its own optimization.

A benchmark controller owns the target GPUs. If the four cards form one TP4 model replica, a performance experiment leases all four cards as one unit. Parallel agents may research, prepare patches, run CPU tests, inspect logs and analyze results, but only the controller schedules GPU benchmarks. Concurrent GPU experiments are allowed only when the experiment explicitly measures contention/multi-tenancy; such results must not be presented as isolated kernel gains.

Promote only after correctness, aggregate-goodput, tail-latency, reliability and rollback checks pass. Record negative results and preserve the prior working image/commit.
