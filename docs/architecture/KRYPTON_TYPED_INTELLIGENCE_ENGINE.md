# Krypton Typed Intelligence and Iteration Engine

Read-only proposal contract. It does not dispatch work or modify Miniature's control plane.

## Three layers

1. Fast policy layer: deterministic in-process checks and confidence gates. Candidate libraries: JevLang (MIT policy language, TypeScript/Python, offline validation and replay) and GoRules ZEN (MIT Rust decision engine). Benchmark both on target hosts before selection. Miniature remains sole authority for policy, budget, Task DAG, scheduler and dispatch.
2. Intelligence model layer: optional typed-decision provider. Jev is TypeSafe's hosted model; JevLang is the open policy library; Laya is a separate open-weight Apache-2.0 model family. The Laya card reports about 33 ms on T4, not 10 ms. Use model answers for intent/risk/ranking, never privileged authorization.
3. Iteration loop: retrieve evidence -> hypothesis -> bounded experiment proposal -> approved sandbox tests -> baseline comparison -> evidence receipt -> Draft PR proposal. This is not a second scheduler.

## Latency

10 ms applies only as a target for local deterministic routing, policy evaluation and exact translation-cache hits. It is not a measured SLA. Neural inference, Google Search, cloud translation, GitHub retrieval and repository IO are asynchronous.

## Typed questions

- choice: one value from a declared finite set.
- score: one integer from a declared ordered scale.
- noul: a yes/no probability represented as a number from 0 to 1.

Responses must match declared question names and types. Invalid choices, scores, probabilities or missing answers fail closed. Low confidence routes to human review. Confidence is not execution permission.

## Russian owner view and English canonical repository

- Canonical GitHub source, API names, identifiers, tests, paths and CLI commands remain English.
- Owner-facing explanations, PR summaries and reviews are shown in Russian.
- Translate Markdown documentation to Russian sidecars; do not rewrite canonical English files.
- Translation cache key includes source SHA-256, locale pair, glossary version and model version.
- Re-translate changed docs/cache misses only; protect code blocks, paths, symbols, JSON keys, env vars and commands.
- Human review is required before committing translated sidecars.

## Retrieval DAGs

Translation: repository metadata -> Markdown docs -> project glossary -> exact-SHA cache -> translate changed docs -> human review.

PR: PR metadata -> changed files and exact CI results -> English canonical PR text plus Russian owner summary -> human review.

Code/test: repository tree -> symbol search -> impact graph -> candidate tests -> Git history -> human review.

Research: local sources first -> optional async Google Search grounding -> primary-source verification -> human review.

## Current implementation boundary

Python implementation is pure deterministic classification, typed question/answer validation, confidence gating, retrieval DAG planning, translation-cache key and local routing benchmark. No provider, network, translation execution, shell or workspace writes. JevLang/Laya/Google Search adapters remain future, separately approved integrations.

## Promotion gates

Benchmark p50/p95 for local routing, cache hits, warm Laya CPU/GPU, and external search separately. Evaluate Russian and English on a reviewed dataset, calibrate by question type, keep abstain/unknown and human escalation, and require explicit approval for writes, shell, publishing, spending and Web3 actions.
