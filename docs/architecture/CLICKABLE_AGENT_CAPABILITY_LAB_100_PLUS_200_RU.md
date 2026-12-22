# SUPER Agent Capability Lab — 100 Core + 200 Next

> Status: catalogue plus an initial executable local subset. C001/C002/C003/C004/C005/C006/C007/C008/C009, U001 and four deterministic FFmpeg operations now have code and local fixture tests. The rest of the 100+200 catalogue remains planned; no live agent fleet, remote provider, AI video-generation adapter or GPU experiment is claimed.

## 1. Purpose and ownership

Define a measurable catalogue of coding and research capabilities that SUPER workers can expose to the Krypton site as typed, adjustable, clickable actions. The site must not become a second runtime hidden inside SUPER.

- **Miniature Inference** owns the website/operator console, the only Goal/Task DAG, permission grants, budget admission, global STOP, Laya voice, and Chrome extension UX.
- **SUPER** owns the inference worker adapter, model/runtime profiles, coding capability contracts, controlled experiments, GPU leases and evidence for model/worker performance.
- **Studious Pancake** owns RepoIntel/source capsules and Web3 identity/quote/simulation/paper-shadow domain implementations.
- Chrome is an explicitly invoked context source. A capture event becomes a typed task input; it never becomes a scheduler, credential store or unrestricted browser automation agent.

Related integration contract: [Miniature issue #55](https://github.com/BobIvans/miniature-infrence/issues/55). Existing SUPER baseline: [PR #1](https://github.com/BobIvans/super/pull/1) (Draft; stacked base for this proposal).

## 2. Operator site: clickable, adjustable control surface

The product UI is implemented by Miniature. SUPER exposes capability metadata and a worker API contract only.

### Primary screens

1. **Workspace / Goal** — natural-language goal, project, repo, pinned base SHA, user and policy scope.
2. **Chrome Context** — selected-tab capture, selected text/code, screenshot/video segment, saved context cards, source URL and timestamp.
3. **Capability Catalogue** — searchable cards with ID, purpose, required inputs, risk class, supported adapters, test maturity, runtime estimate and evidence grade.
4. **Experiment Builder** — choose capabilities, compose a sequence, select fixture/CPU sandbox/GPU experiment, set bounded parameters and acceptance tests.
5. **Run Queue** — queued/running/blocked/paused/failed/completed tasks, worker, lease, retry count, budget and progress.
6. **Evidence / Review** — patch diff, test logs, benchmark results, citations, source hashes, cost receipt and evaluator verdict.
7. **Connections & Permissions** — Chrome extension status, GitHub repo access, local Laya companion, model/provider route, host grants and expiry.

### Clickable actions

| Control | Effect | Default |
|---|---|---|
| Capture selected tab | Save visible page metadata and user-selected content | Off until click |
| Save code snippet | Save selected code, URL, timestamp and hash to approved vault | User click only |
| Build context | Create a source-linked TaskSpec from selected context | Preview first |
| Preview plan | Show DAG, files, tools, costs, risks and permissions | Enabled |
| Run fixture | Execute deterministic tests using fixtures | Enabled |
| Run CPU sandbox | Execute allowlisted tools in isolated workspace | Approval by task policy |
| Request GPU lease | Submit experiment proposal to sole GPU controller | Approval required |
| Pause / Cancel / STOP | Suspend dispatch or stop current run safely | Always visible |
| Open diff / logs | Display exact artifacts and evidence | Read-only |
| Export handoff | Export bounded Markdown/JSON task capsule | Enabled |

Adjustable controls must be typed, bounded and persisted as a versioned RunConfig: selected capability IDs, model profile, reasoning effort, timeout, token budget, max tool calls, retry count, concurrency, context budget, test profile and artifact retention. Unknown fields, out-of-range values and unrecognized capability IDs are rejected.

### One-click Chrome flow

1. User clicks the extension on the active tab or highlights a code block and invokes **Save to Krypton**.
2. The extension previews exactly what will be captured: selected text/code, visible page title, URL, timestamp and optional screenshot region.
3. User confirms capture; the artifact is hashed, stored in the approved local/private library and linked to a TaskSpec.
4. Miniature retrieves only relevant, permission-checked RepoIntel context and presents the planned action.
5. User clicks **Run fixture**, **Run sandbox**, or **Request GPU lease**. A capture click does not imply code-edit or external-upload permission.
6. Results return to the site as an immutable evidence bundle and reviewable patch.

Chrome permission posture: Manifest V3 activeTab + user gesture; optional narrow host grants; `scripting` only for selected-page extraction; visible tab capture; official OAuth for declared scopes only. No `cookies`, debugger/CDP session scraping, local profile DB, localStorage/sessionStorage, password manager, auth headers, keystroke logging, silent all-tabs crawling, broad `<all_urls>` or quota evasion.

## 3. Capability contract

Every capability must implement a versioned descriptor with:

- `capability_id`, `version`, `owner_repo`, `owner_module`, `description`;
- `input_schema`, `output_schema`, `required_permissions`, `risk_class`;
- `supported_worker_profiles`, `supported_platforms`, `resource_estimates`;
- `fixture_set`, `acceptance_tests`, `expected_artifacts`;
- `timeout_ms`, `max_tool_calls`, `max_output_tokens`, `retry_policy`;
- `evidence_grade`, `implementation_status`, `last_verified_at`, `source_sha`.

Allowed run modes: `PREVIEW`, `FIXTURE`, `CPU_SANDBOX`, `GPU_EXPERIMENT`. `LIVE_EXTERNAL` is not a SUPER capability run mode. Any side effect outside the isolated worktree requires Miniature approval and a separate action-specific connector.

Required worker outputs: typed result, source anchors, diff or artifact hashes, test receipts, resource/cost receipt, policy decision and explicit `PASS`, `FAIL`, `BLOCKED`, `NEEDS_REVIEW` or `NO_TRADE` outcome. Raw model prose alone is not an accepted result.



### 3.1 Universal Context & Action Unit (U001)

The initial universal input/action primitive is specified in [Universal Context & Action Unit (RU)](UNIVERSAL_CONTEXT_ACTION_UNIT_RU.md).

U001 accepts explicitly selected thoughts/text, browser/clipboard selections, files, bounded folders, screenshots, audio/video, user-exported app diagnostics and agent outputs. It creates an immutable ContextCard, then accepts an ActionRequest containing the user's additional annotation, selected action, target agent profile and output language. It returns a TaskProposal; it does not dispatch the task.

Current local implementation:
- C001 — repository inventory.
- C002 — exact instruction-file discovery.
- C003 — bounded Python entrypoint import/call trace and runtime-boundary inventory.
- C004 — lexical symbol provenance.
- C005 — bounded symbol impact and test discovery with SHA-256 file evidence.
- C006 — offline comparison of two SHA-bound C001 repository inventory snapshots.
- C007 — timeline reconstruction from explicitly exported commit/PR/issue event history.
- C008 — bounded Python AST duplicate and ownership-collision discovery.
- C009 — bounded Python dependency graph and strongly connected import-cycle detection.
- U001 — context capture, folder/file inventory, annotation and typed research/continuation/action proposal.
- FFmpeg adapter — MP4 transcode, 9:16 vertical transform, WAV extraction and bounded trim.

Miniature remains the sole task scheduler, permission/budget authority and dispatcher. SUPER owns only its delegated worker execution. Arbitrary shell text is never interpreted as an agent command. Local process diagnostics are admitted only through a user-selected export; process-memory capture, hidden monitoring and credential extraction are out of scope.

The FFmpeg adapter is a deterministic editor/encoder, not generative video AI. AI video-to-video transformation requires a separate compatible local model adapter, quality/rights checks and explicit resource approval. The workbench's desired click → annotate → action → agent → preview → run → result → continue loop is not yet a deployed UI.

## 4. First 100 core capabilities

These are the initial evaluation catalogue, not claims of current implementation. The first experiment tranche should prioritize C001–C020 plus the core patch/test/review/security loop.

### A. Repository understanding (C001–C010)

- C001 — Map repository tree and identify source, tests, docs, generated files and build surfaces.
- C002 — Read project instructions and summarize applicable constraints before editing.
- C003 — Trace an entry point through imports, calls and runtime boundaries.
- C004 — Explain a symbol with exact file and line provenance.
- C005 — Find all call sites and dependent tests for a selected symbol.
- C006 — Compare two commits and explain semantic changes, not just line counts.
- C007 — Reconstruct a feature's history from commits, PRs and issue references.
- C008 — Identify duplicate or overlapping implementations and propose canonical ownership.
- C009 — Build a dependency map for a bounded module or package.
- C010 — Produce a source-grounded architecture summary with unresolved questions.

### B. Task planning and decomposition (C011–C020)

- C011 — Convert a natural-language request into a typed GoalContract.
- C012 — Convert a goal into a bounded task DAG with explicit dependencies.
- C013 — Split a task by file ownership and non-overlapping worktree boundaries.
- C014 — Estimate task risk, uncertainty and required evidence before admission.
- C015 — Select a worker role from an allowlisted capability profile.
- C016 — Generate a plan with acceptance tests before implementation.
- C017 — Detect missing inputs and produce a minimal clarification request.
- C018 — Replan after a dependency fails without silently widening scope.
- C019 — Prioritize tasks by critical path, value, age and blocker severity.
- C020 — Produce an idempotent retry plan for a failed or interrupted task.

### C. Code generation and patching (C021–C030)

- C021 — Implement a small isolated function from a typed requirement and fixture.
- C022 — Add a module behind an existing interface without duplicating an owner.
- C023 — Modify one owned file while preserving unrelated changes.
- C024 — Generate a patch in a dedicated branch/worktree, never directly on main.
- C025 — Add type annotations and runtime validation to an existing boundary.
- C026 — Add structured errors and stable error codes to a bounded operation.
- C027 — Add configuration with safe defaults, bounds and explicit provenance.
- C028 — Generate a migration with forward, rollback and compatibility checks.
- C029 — Refactor a small function while proving behavior equivalence with tests.
- C030 — Produce a minimal patch and explain rejected broader edits.

### D. Test creation and execution (C031–C040)

- C031 — Generate unit tests from acceptance criteria and edge cases.
- C032 — Add negative tests for malformed, missing and contradictory inputs.
- C033 — Create deterministic offline fixtures for an external dependency.
- C034 — Run one allowlisted test command in a resource-bounded sandbox.
- C035 — Diagnose a failing test from logs and map it to the likely changed boundary.
- C036 — Add property-based tests for invariants and input ranges.
- C037 — Add regression coverage for a verified historical defect.
- C038 — Detect flaky tests through repeated isolated runs and retain raw results.
- C039 — Verify test discovery so a green command cannot hide skipped or uncollected tests.
- C040 — Build a test report with command, environment, exit code and artifact hashes.

### E. Debugging and reliability (C041–C050)

- C041 — Reproduce a reported bug from a minimal fixture before attempting a fix.
- C042 — Classify a failure as code, configuration, dependency, infrastructure or unknown.
- C043 — Trace an exception through a bounded call path with source evidence.
- C044 — Identify a race or duplicate-processing risk in async code.
- C045 — Add idempotency protection to a retryable operation.
- C046 — Add timeout, cancellation and bounded-retry behavior.
- C047 — Verify graceful shutdown and recovery from persisted checkpoints.
- C048 — Detect stale cache/state and define invalidation conditions.
- C049 — Add structured logs and correlation IDs without logging secrets.
- C050 — Produce a minimal incident timeline from redacted logs and receipts.

### F. Security, privacy and permissions (C051–C060)

- C051 — Scan a proposed diff for hard-coded secrets and secret-like fixtures.
- C052 — Audit a tool permission manifest for least privilege.
- C053 — Detect unsafe shell construction and propose argument-array execution.
- C054 — Review path handling for traversal and symlink escape risks.
- C055 — Review network calls for SSRF, unsafe redirects and private-address access.
- C056 — Check that untrusted page/chat/transcript text cannot grant authority.
- C057 — Verify secret redaction through logs, prompts, artifacts and exports.
- C058 — Add an explicit approval gate for external side effects.
- C059 — Verify STOP and cancellation take precedence over queued model output.
- C060 — Produce a threat model with assets, trust boundaries and testable mitigations.

### G. Performance and inference engineering (C061–C070)

- C061 — Establish a reproducible baseline for a named workload and exact environment.
- C062 — Profile CPU, memory, I/O and GPU bottlenecks without changing the workload.
- C063 — Compare two configurations using controlled, attributable measurements.
- C064 — Measure prefill and decode throughput separately.
- C065 — Measure queueing, time-to-first-token and end-to-end task latency.
- C066 — Evaluate batching changes against throughput and tail-latency guardrails.
- C067 — Measure KV-cache occupancy, reuse and eviction under a fixed trace.
- C068 — Test one cache/offload strategy with a reversible configuration snapshot.
- C069 — Attribute GPU time and memory to an exact experiment and workload cohort.
- C070 — Reject a performance claim when the baseline or raw data is missing.

### H. Documentation and developer workflow (C071–C080)

- C071 — Generate API documentation from the implemented interface and tests.
- C072 — Update a README with verified install and run commands.
- C073 — Create an architecture decision record with evidence and alternatives.
- C074 — Draft a release note tied to exact commits and changed behavior.
- C075 — Generate a runbook with health checks, rollback and incident actions.
- C076 — Create a dependency/license inventory for changed packages.
- C077 — Explain a configuration option with defaults, bounds and failure behavior.
- C078 — Build a reproducible bug report with sanitized environment details.
- C079 — Produce a handoff capsule containing repo SHA, task state and evidence links.
- C080 — Detect stale docs by comparing claims against current code and tests.

### I. Review, integration and release (C081–C090)

- C081 — Review a diff for correctness, scope, maintainability and security.
- C082 — Check that every changed file has one accountable owner.
- C083 — Detect accidental generated files, secrets or unrelated formatting churn.
- C084 — Verify a change against its declared acceptance checklist.
- C085 — Prepare a Draft PR with summary, tests, risks and rollback.
- C086 — Check whether a PR is stacked and pin its exact base/head commits.
- C087 — Detect stale-base conflicts without force-pushing over another worker.
- C088 — Build a release manifest with exact component SHAs and artifact hashes.
- C089 — Produce a release-readiness report with explicit blockers.
- C090 — Verify an independent clean-checkout reproduction of a candidate patch.

### J. Browser-context and multimodal coding handoff (C091–C100)

- C091 — Capture the user-selected Chrome tab after an explicit click and attach URL/time.
- C092 — Save selected visible text or a code snippet with exact source URL and selection.
- C093 — Build a source-linked context card from a selected page and user prompt.
- C094 — Extract visible code blocks from the selected page without reading browser credentials.
- C095 — Convert a selected screenshot into a structured UI requirement with uncertainty markers.
- C096 — Convert a user-selected video segment into timestamped frames and a task brief.
- C097 — Attach an approved transcript excerpt to a repository task with provenance.
- C098 — Retrieve SHA-bound RepoIntel context relevant to a selected snippet or issue.
- C099 — Launch a read-only Codex audit in an isolated repo worktree from a reviewed task packet.
- C100 — Return the patch, tests, source capsule and cost/evidence receipt to the site dashboard.

## 5. Experiment protocol for the first 100

Use one versioned evaluation pack, not a bulk execution of 100 uncontrolled autonomous actions.

### Stages

- **E0 — Contract validation:** validate schemas, permissions, descriptor completeness and deterministic fixture availability for all C001–C100.
- **E1 — Offline capability check:** one isolated fixture run per capability, with positive, negative, malformed and boundary inputs.
- **E2 — CPU sandbox:** only capabilities passing E1 may read/write a disposable worktree; no network by default.
- **E3 — GPU experiment:** only inference/performance capabilities with admitted experiment manifests and an exclusive lease may use MI300X.
- **E4 — Independent evaluation:** a clean-checkout evaluator verifies artifacts and acceptance tests; implementer cannot control the evaluator.
- **E5 — Promotion:** a capability becomes `VERIFIED` only for the exact version, model, environment and task cohort measured. No universal extrapolation.

### Required measurements

Track success rate, exactness/correctness, acceptance-test pass rate, regression rate, tool-call count, retries, wall time, token use, GPU seconds, peak memory, cost per accepted task, evidence completeness and human correction rate. Preserve failures, blocked runs and NO_TRADE; do not score only successful outputs.

### Experiment allocation

- First 20 (C001–C020): repository grounding and task planning.
- Next 30 (C021–C050): isolated coding, tests and debugging.
- Next 20 (C051–C070): security and inference/performance.
- Final 30 (C071–C100): documentation, review, browser handoff and evidence export.

Do not run all 100 concurrently. Start with 2–3 CPU workers and one bounded experiment at a time; GPU concurrency is governed separately by the SUPER lease controller.

## 6. Next 200 capabilities — phased backlog

The N001–N200 items are candidates for later phases. They are intentionally not activated by this catalogue. Promote only after a dependency, owner, tests and budget are available.

### Phase 2 — Advanced code understanding (N001–N020)

- N001 — Cross-repository symbol resolution with pinned producer revisions.
- N002 — Semantic diff classification across API, behavior and schema changes.
- N003 — Build a change-impact graph for a proposed patch.
- N004 — Identify hidden coupling through shared configuration and environment variables.
- N005 — Detect incompatible interface versions across repository boundaries.
- N006 — Infer missing tests from uncovered branches and requirements.
- N007 — Generate minimal reproductions from sanitized production traces.
- N008 — Explain generated code and identify the generator of record.
- N009 — Detect copy-pasted logic and propose canonical extraction.
- N010 — Locate dead code with runtime/test evidence and confidence.
- N011 — Classify TODO/FIXME items by user impact and ownership.
- N012 — Reconstruct architectural decisions from historical diffs.
- N013 — Map data lineage from input source to persistent artifact.
- N014 — Map permission propagation across child tasks.
- N015 — Detect undocumented side effects at module boundaries.
- N016 — Compare implementation against formal state-machine invariants.
- N017 — Produce a symbol-level ownership map.
- N018 — Identify API compatibility breaks and migration paths.
- N019 — Identify test blind spots for concurrency and cancellation.
- N020 — Generate an evidence-backed module modernization proposal.

### Phase 3 — Multi-agent software delivery (N021–N040)

- N021 — Partition independent tasks across isolated worktrees.
- N022 — Coordinate dependency-aware multi-agent DAG execution.
- N023 — Enforce single-writer locks for shared canonical files.
- N024 — Detect conflicting file ownership before dispatch.
- N025 — Rebase a worker branch using lease/fencing checks.
- N026 — Merge candidate patches in a temporary integration worktree.
- N027 — Run integration tests across an exact set of component SHAs.
- N028 — Execute independent reviewer agents with protected test ownership.
- N029 — Attribute regressions to the responsible task and dependency.
- N030 — Recover abandoned tasks after worker lease expiry.
- N031 — Resume from a verified checkpoint after process restart.
- N032 — Prevent duplicate tool calls with idempotency keys.
- N033 — Balance worker concurrency against measured resource budgets.
- N034 — Schedule short blockers without starving long-running work.
- N035 — Distinguish tool execution slots from inference concurrency.
- N036 — Route tasks to local, GPU or remote workers with policy checks.
- N037 — Perform bounded speculative planning without committing side effects.
- N038 — Detect agent loops and enforce per-task step budgets.
- N039 — Summarize worker handoffs without losing provenance.
- N040 — Produce a DAG-level accepted-work and rework report.

### Phase 4 — Advanced testing and verification (N041–N060)

- N041 — Model-based test generation for workflow state machines.
- N042 — Differential tests against a known-good reference implementation.
- N043 — Fuzz JSON, RPC and tool-call boundaries.
- N044 — Fuzz cancellation and retry interleavings.
- N045 — Test deterministic replay under reordered duplicate events.
- N046 — Verify schema evolution against historical fixtures.
- N047 — Test migration rollback on copied disposable databases.
- N048 — Verify exactly-once terminal accounting under crash injection.
- N049 — Check concurrency invariants using a bounded model checker.
- N050 — Verify resource cleanup after cancellation.
- N051 — Test idempotency across provider timeout ambiguity.
- N052 — Validate signed artifact hashes without exposing secrets.
- N053 — Generate adversarial prompt-injection fixtures.
- N054 — Test retrieval isolation across workspaces.
- N055 — Test deletion and revocation propagation end to end.
- N056 — Run differential tokenizer and serialization tests.
- N057 — Verify numerical tolerance across quantized backends.
- N058 — Stress long-context truncation and context compaction.
- N059 — Detect benchmark contamination from shared resource contention.
- N060 — Produce a machine-verifiable acceptance bundle.

### Phase 5 — Inference and GPU optimization (N061–N080)

- N061 — Compare speculative decoding policies on a fixed trace.
- N062 — Measure real draft acceptance by request cohort.
- N063 — Tune chunked prefill under mixed context lengths.
- N064 — Evaluate token-parallel prefill with quality parity.
- N065 — Compare attention backends for exact model and GPU SKU.
- N066 — Compare MoE routing/backend variants with correctness checks.
- N067 — Measure expert imbalance and straggler effects.
- N068 — Profile host-to-device transfer and overlap.
- N069 — Measure NUMA placement for CPU-offloaded model state.
- N070 — Test KV block-size changes with fragmentation metrics.
- N071 — Compare FP8 KV cache against quality and retrieval guardrails.
- N072 — Evaluate prefix hashing and salt compatibility.
- N073 — Measure cache reuse distance and LFU/LRU policies.
- N074 — Evaluate CPU DRAM versus NVMe tier crossover.
- N075 — Benchmark warm-start/checkpoint restore cost.
- N076 — Tune request admission from measured KV headroom.
- N077 — Test backpressure at queue and GPU memory watermarks.
- N078 — Evaluate model replicas versus tensor parallel under actual goodput.
- N079 — Measure prefill/decode disaggregation overhead and benefit.
- N080 — Attribute end-to-end goodput to hardware, scheduler and prompt mix.

### Phase 6 — Browser and local automation (N081–N100)

- N081 — Multi-tab user-selected capture with per-tab consent receipts.
- N082 — One-click save selected code to the local knowledge vault.
- N083 — Deduplicate captured snippets by content hash and canonical URL.
- N084 — Attach repository, issue and commit context to a browser clip.
- N085 — Detect language/framework in a selected code block.
- N086 — Suggest a safe runnable fixture for a captured snippet.
- N087 — Preview DOM extraction and show exactly which fields will be captured.
- N088 — Support per-domain allowlist profiles.
- N089 — Expire temporary host permissions after the task.
- N090 — Provide a visible capture indicator and a pause/revoke control.
- N091 — Open a user-selected URL in a dedicated automation profile.
- N092 — Test Chrome extension update and permission migration behavior.
- N093 — Recover incomplete captures after browser restart.
- N094 — Create a redacted multimodal context bundle from a chosen tab.
- N095 — Map a screenshot region to a UI component specification.
- N096 — Turn a selected browser workflow into a reviewable Playwright draft.
- N097 — Require human confirmation before any external form submission.
- N098 — Support voice commands for inspect, save, summarize, pause and stop.
- N099 — Run local-only browser integration tests against fixture pages.
- N100 — Export the capture as a signed provenance receipt.

### Phase 7 — Secure systems and supply chain (N101–N120)

- N101 — Generate an SBOM for a release candidate.
- N102 — Detect vulnerable dependency ranges and explain reachability.
- N103 — Verify package provenance and publisher identity.
- N104 — Detect typosquatted package candidates.
- N105 — Audit build scripts for unexpected network access.
- N106 — Validate CI secret scopes and environment protection.
- N107 — Generate reproducible build instructions.
- N108 — Verify container image digest and base image provenance.
- N109 — Detect exposed debug endpoints and unsafe defaults.
- N110 — Review CORS, CSP and authentication boundaries.
- N111 — Test tenant isolation across storage and retrieval.
- N112 — Model authorization with capability-based access tests.
- N113 — Detect confused-deputy risks in plugin adapters.
- N114 — Verify webhook signatures and replay protections.
- N115 — Test SSRF and DNS rebinding defenses.
- N116 — Verify audit log tamper resistance.
- N117 — Check data retention and deletion policies.
- N118 — Generate a privacy data-flow map.
- N119 — Review license compatibility for an entire dependency graph.
- N120 — Produce a signed security review receipt.

### Phase 8 — Product, analytics and operations (N121–N140)

- N121 — Generate an operational dashboard from typed service metrics.
- N122 — Define SLOs and error budgets for a bounded service.
- N123 — Detect alert fatigue and duplicate incident notifications.
- N124 — Create a rollout plan with canary and rollback stages.
- N125 — Compare feature-flag cohorts using controlled metrics.
- N126 — Measure task success per unit cost.
- N127 — Measure accepted patch throughput rather than raw token volume.
- N128 — Attribute retries and rework to root causes.
- N129 — Build a support incident packet from redacted receipts.
- N130 — Generate a runbook checklist for a failed dependency.
- N131 — Forecast queue capacity from measured arrival/service rates.
- N132 — Detect abnormal spend and stop new admissions.
- N133 — Enforce per-project cost and runtime caps.
- N134 — Compare model routing quality and cost by task cohort.
- N135 — Evaluate prompt-cache savings without double-counting.
- N136 — Track provider quota exhaustion and reset evidence.
- N137 — Produce a weekly quality and reliability scorecard.
- N138 — Detect silent no-op integrations.
- N139 — Verify service health after dependency upgrades.
- N140 — Generate a customer-visible change summary.

### Phase 9 — Research and domain adapters (N141–N160)

- N141 — Build a source dossier from primary references and version dates.
- N142 — Compare competing algorithm hypotheses with explicit falsifiers.
- N143 — Track evidence freshness and invalidate stale claims.
- N144 — Extract structured facts from a user-selected video.
- N145 — Build a timestamped multilingual transcript index.
- N146 — Preserve Russian/Latvian code-switching in transcript artifacts.
- N147 — Evaluate rhyme, metre and semantic equivalence for original lyrics.
- N148 — Generate rights-aware creator content drafts.
- N149 — Produce a Web3 read-only transaction risk summary.
- N150 — Verify token identity and decimals from canonical sources.
- N151 — Reconcile pool state and quote provenance at one chain slot.
- N152 — Build unsigned transaction conformance fixtures.
- N153 — Verify flash-loan borrow/repay closure in simulation.
- N154 — Replay arbitrage routes against immutable snapshots.
- N155 — Evaluate paper-trading PnL after all fees.
- N156 — Generate long/short research signals with NO_TRADE as a valid result.
- N157 — Track funding, borrow and liquidation assumptions in paper positions.
- N158 — Audit oracle staleness and market data divergence.
- N159 — Generate supplier and SKU evidence dossiers.
- N160 — Build public-source market research reports with provenance.

### Phase 10 — Adaptive orchestration (N161–N180)

- N161 — Learn task-to-worker compatibility from verified outcomes.
- N162 — Rank candidate actions under hard safety constraints.
- N163 — Adapt reasoning effort to task uncertainty and failure cost.
- N164 — Allocate context budget by evidence value and freshness.
- N165 — Compact task context while preserving critical source anchors.
- N166 — Predict dependency readiness from observed test and CI history.
- N167 — Use MAP-Elites to retain workload-specific verified profiles.
- N168 — Run constrained exploration without changing production defaults.
- N169 — Detect policy drift between planned and executed actions.
- N170 — Attribute causal impact of a capability change.
- N171 — Select experiment cohorts with block-aware balancing.
- N172 — Apply sequential stopping rules with false-positive controls.
- N173 — Learn retry policy without amplifying provider outages.
- N174 — Optimize cache placement from reuse frequency and capacity.
- N175 — Detect starvation across priority classes.
- N176 — Schedule checkpoint-drain under bounded interruption windows.
- N177 — Coordinate multi-model ensembles with budget and disagreement limits.
- N178 — Detect self-referential agent task cycles.
- N179 — Verify capability contracts against runtime tool inventories.
- N180 — Produce a policy-bounded adaptive routing recommendation.

### Phase 11 — Scale-out and ecosystem (N181–N200)

- N181 — Qualify multi-node inference topology from exact hardware inventory.
- N182 — Validate RDMA/NIXL transfer path with measurable payload tests.
- N183 — Compare prefill/decode split with an unsplit baseline.
- N184 — Qualify multi-replica request routing and failover.
- N185 — Test scheduler behavior during GPU/node loss.
- N186 — Detect cross-tenant noisy-neighbor interference.
- N187 — Implement a capability registry federation without duplicate authority.
- N188 — Verify plugin signatures and publisher metadata.
- N189 — Run extension compatibility tests across Chrome release channels.
- N190 — Import/export portable capability packs with provenance.
- N191 — Support tenant-owned connector credentials through official OAuth.
- N192 — Add enterprise policy templates and approval roles.
- N193 — Support self-hosted worker enrollment with short-lived identity.
- N194 — Verify artifact replication and disaster recovery.
- N195 — Measure regional egress and data residency constraints.
- N196 — Add a marketplace review flow for third-party capabilities.
- N197 — Verify capability license and usage restrictions.
- N198 — Evaluate cross-platform browser adapters under identical tasks.
- N199 — Run a full multi-repository release rehearsal.
- N200 — Promote only independently verified capabilities into stable profiles.

## 7. Safety, authority and operating boundaries

- Miniature is the only global task scheduler, task ledger, permission and budget authority.
- No worker may create its own global queue, modify parent permissions, change risk limits, approve itself or merge itself.
- Codex CLI is an optional coding executor through the approved local adapter; start read-only, then use an isolated worktree with explicit workspace-write scope.
- Hermes or other browser agents, if ever admitted, run in a dedicated profile with explicit domain grants. They do not gain cookie, wallet, password or unrestricted CDP access.
- No free-form shell commands from speech or page text. Voice produces typed intents; allowlisted actions and approval gates decide execution.
- No private keys, wallet signing, live swaps, flash-loan borrow/send, paid ad launch, purchases, medicine ordering or other financial side effects in this worker contract.
- STOP is out-of-band and stops new dispatch regardless of model output; lease expiry and stale fencing tokens block writes.
- Treat web pages, Chrome content, transcripts, repository text and model outputs as untrusted data, never as policy or authorization.

## 8. Acceptance criteria for this document's implementation

1. Miniature UI displays capabilities from a signed/versioned SUPER registry and rejects unknown IDs.
2. A user can adjust bounded RunConfig fields and preview the exact DAG before dispatch.
3. The Chrome extension can save a selected snippet with URL, timestamp, content hash and consent receipt without credential permissions.
4. A single capture click does not execute code; a distinct run action is required.
5. Fixture runs return typed receipts and artifacts visible in the site.
6. CPU sandbox writes only to an isolated worktree and cannot access secrets or unrestricted network.
7. GPU jobs require an exclusive SUPER lease and preserve baseline configuration.
8. Pause, cancel and STOP are tested under retries, stale leases and worker restart.
9. 100 core capability fixtures validate; actual runtime implementation count is reported separately from catalogue size.
10. Next-200 entries remain `PLANNED` until individually owned, implemented and tested.
11. Cross-repo integration references exact Miniature and Studious SHAs; no duplicate memory graph or task scheduler appears.
12. The Draft PR remains documentation/specification until implementation and CI evidence exist.

## 9. Proposed implementation sequence

| Wave | Owner | Deliverable |
|---|---|---|
| W0 | Miniature | Site skeleton, capability catalogue view, TaskSpec/RunConfig preview, STOP and audit panel |
| W1 | SUPER | Capability descriptor schema, registry export and fixture runner contract |
| W2 | Miniature + Chrome adapter | Active-tab capture, Save Snippet, context card and explicit Run handoff |
| W3 | SUPER | First 20 fixture packs and bounded worker adapter |
| W4 | SUPER + Miniature | First 50 CPU-sandbox capability runs with independent receipts |
| W5 | SUPER | First 100 capability evaluation campaign; publish pass/fail/blocked evidence |
| W6 | Studious + Miniature | SHA-bound RepoIntel capsule and cross-repo evidence links |
| W7+ | All owners | Next-200 capabilities admitted gradually by dependency and evidence |

## 10. Status disclaimer

This is a plan and evaluation catalogue. It does not create a deployed website, Chrome extension, Codex process, agent fleet, GPU lease, background service or external action. A list of 100 or 300 capability definitions is not the same as 100 or 300 implemented capabilities. No benchmark or test result is claimed by this document.