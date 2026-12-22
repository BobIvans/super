# SUPER

A hardware-aware inference and agent-swarm infrastructure project targeting one DeepSeek-V4.1-Flash-1214 serving system across 4× AMD MI300X GPUs.

## Architecture documents

- [ROADMAP.md](ROADMAP.md) — current building blocks only.
- [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) — decision history, alternatives, evidence and reversals.
- [AGENTS.md](AGENTS.md) — operating contract for human and AI contributors.
- [Research questions](docs/research/MI300X_VALIDATION_QUESTIONS.md) — external validation and benchmark evidence to collect.
- [MI300X Experiment Catalog](docs/research/MI300X_EXPERIMENT_CATALOG.json) — 38 prioritized hardware and swarm experiments with hypotheses, dependencies, metrics and stop rules.
- [Aggregate goodput plan](docs/research/AGGREGATE_GOODPUT_BENCHMARK.md) — fixed workload, metrics and staged A/B tests.
- [Architecture landscape research skill](.agents/skills/architecture-landscape-research/SKILL.md) — mandatory tool/compatibility discovery procedure.
- [Agent-driven optimization](docs/architecture/AGENT_DRIVEN_OPTIMIZATION.md) — post-bring-up experiment swarm, GPU leases and promotion gates.

- [Swarm Operating System](docs/architecture/SWARM_OPERATING_SYSTEM.md) — universal agent roles, parallel workstreams, shared intelligence graph and capability-first design.
- [Continuous Co-Evolution Control](docs/architecture/CONTINUOUS_COEVOLUTION_CONTROL.md) — DAG critical paths, mixed-traffic provenance, causal experiments, fair scheduling, KV admission, MAP-Elites, checkpoint-drain and evidence freshness.
- [Experimental Window Runbook](docs/architecture/EXPERIMENTAL_WINDOW_RUNBOOK.md) — single-window hardware-on sequence and prioritized candidate test queue.
- [SUPER Goodput Optimization skill](.agents/skills/super-goodput-optimization/SKILL.md) — mandatory universal agent objective and optimization loop.
- [Repository Archaeology skill](.agents/skills/repository-archaeology/SKILL.md) — inspect old docs, backlogs, tests, failed/abandoned work and Git history.
- [Controlled GPU Experiments skill](.agents/skills/controlled-gpu-experiments/SKILL.md) — registry, exclusive lease and reproducible runner protocol.
- [Experiment/lease/result schemas](docs/schemas/) — machine-readable contracts for future implementation, including co-evolution telemetry events.

Architecture is provisional. No candidate becomes selected without compatibility evidence and a reproducible test on the target hardware/model combination.

- [Universal Context & Action Unit (RU)](docs/architecture/UNIVERSAL_CONTEXT_ACTION_UNIT_RU.md) — local-first thought/text/code/file/audio/video/process-export/agent-output intake, annotations, action proposals and local FFmpeg media operations.
- [Capability Lab executable MVP](docs/implementation/CAPABILITY_LAB_MVP.md) — implemented C001/C002/C003/C004/C005/C006/C007/C008/C009/U001 subset, CLI examples, tests and safety boundaries.
- [Krypton three-repository worker bridge](docs/integrations/KRYPTON_THREE_REPO_WORKER_BRIDGE.md) — offline Miniature TaskSpec → SUPER worker → SHA-verified Studious context and receipt handoff.
- [Krypton voice-driven Creator, Growth and secure Commerce guide (RU)](docs/strategy/KRYPTON_VOICE_DRIVEN_CREATOR_GROWTH_AND_COMMERCE_RU.md) — voice/PC control across all three repositories, RU/EN music and content workflows, rights-aware TikTok/YouTube/Instagram ads, clothing dropshipping safeguards and read-only Web3 security boundaries.
