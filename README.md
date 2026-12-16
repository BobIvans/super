# SUPER

A hardware-aware inference and agent-swarm infrastructure project targeting one DeepSeek-V4.1-Flash-1214 serving system across 4× AMD MI300X GPUs.

## Architecture documents

- [ROADMAP.md](ROADMAP.md) — current building blocks only.
- [ARCHITECTURE_DECISIONS.md](ARCHITECTURE_DECISIONS.md) — decision history, alternatives, evidence and reversals.
- [AGENTS.md](AGENTS.md) — operating contract for human and AI contributors.
- [Research questions](docs/research/MI300X_VALIDATION_QUESTIONS.md) — external validation and benchmark evidence to collect.
- [Aggregate goodput plan](docs/research/AGGREGATE_GOODPUT_BENCHMARK.md) — fixed workload, metrics and staged A/B tests.
- [Architecture landscape research skill](.agents/skills/architecture-landscape-research/SKILL.md) — mandatory tool/compatibility discovery procedure.
- [Agent-driven optimization](docs/architecture/AGENT_DRIVEN_OPTIMIZATION.md) — post-bring-up experiment swarm, GPU leases and promotion gates.

Architecture is provisional. No candidate becomes selected without compatibility evidence and a reproducible test on the target hardware/model combination.
