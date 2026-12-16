# Continuous Co-Evolution Control: Algorithms, Measurement and Safe Adaptation

**Status:** Candidate architecture specification. This document extends the SUPER swarm operating model. Formulas are measurement/decision models, not universal constants. Thresholds must be calibrated on the exact model, runtime, host and workload. No hardware result is implied.

## 1. Mission

Keep hundreds of logical agent sessions productive while they share one DeepSeek-V4.1-Flash-1214 serving system across four MI300X GPUs. Agents must see the shared system state, collaborate, research, build alternatives and learn from every run. Do not require the swarm to become idle just to collect useful evidence.

The system must distinguish:
1. **Observed facts:** requests, tokens, queue time, GPU/KV telemetry, task outcomes, version/configuration and timestamps.
2. **Accounting estimates:** allocated GPU/host cost, eviction tax and per-agent resource shares.
3. **Causal estimates:** the measured effect of a configuration change under a defined comparison design.
4. **Predictions:** forecasts from the compatibility graph, roofline/resource models or learned surrogate.

Never silently turn an estimate or prediction into an observed or causal fact.

## 2. Open Book and shared live state

All agents may read the current agent directory and shared task/evidence graph. A live agent card should expose:

- agent_id, role/capability profile, current task_id and parent_task_id;
- goal, expected artifact, acceptance criteria and dependencies;
- state, last progress event, checkpoint and blocker;
- current request/trace/experiment IDs when applicable;
- resource demand and attributed resource estimate;
- files/capabilities claimed, lease expiry and collaboration requests;
- recent outputs, evidence and links to immutable artifacts.

The Open Book is a queryable shared state, not a requirement to inject every agent's complete transcript into every other agent prompt. Use pull-based, module/task-scoped subscriptions and event notifications. Publish small state deltas, keep immutable details in artifact storage and retrieve the relevant context on demand. This preserves prefix stability and avoids O(N²) prompt fan-out.

Any agent may discover and propose work. Claims and shared writes require leases/ownership; shared reads and critique remain open. The supervisor resolves dependency/priority conflicts, while agents can directly offer help or reuse another agent's artifacts.

## 3. DAG critical-path accounting

Agent workflows are DAGs: model calls, tools, parallel tool calls, tests, reviews and dependent subtasks can overlap. Optimizing a stage that is not on the workflow's critical path may not improve end-to-end completion.

For workflow w, let G_w be its execution DAG and T_E2E(w) its observed completion time (or DAG makespan). For stage class k, define C_k(w) as its exclusive attributed duration on the realized critical path. Where several paths are tied or near-critical, distribute attribution across those paths using weights that sum to one; do not count overlapping parallel work as serial wall time.

A useful diagnostic is:

`CritShare_k = sum_w C_k(w) / sum_w T_E2E(w)`

Interpretation: the fraction of total observed critical-path time attributed to stage k. It is a descriptive allocation, not proof that speeding k will produce an equal workflow speedup.

For a proposed improvement to stage k, estimate its critical-path sensitivity:

`Sensitivity_k(delta) = [T_E2E(G_w) - T_E2E(G_w with stage k accelerated by delta)] / delta`

Estimate from trace replay or controlled ablation. Include near-critical paths: once the current longest path is shortened, another path may become critical. Prioritize stages with high measured critical-path share and high marginal sensitivity, not merely high total CPU/GPU utilization.

Record:
- parent/child task edges and dependency type;
- queue, service, tool-wait, sandbox and review intervals;
- start/end timestamps and clock source;
- parallel spans and join barriers;
- retries, retries' parent IDs and critical-path version.

Do not add all stage durations and call the sum E2E latency: concurrent branches overlap.

## 4. KV eviction externality / eviction tax

Direct request accounting misses the cost an agent can impose by evicting another agent's reusable KV blocks.

For an eviction event e, record:
- evictor_request_id / agent_id;
- victim cache block ID and victim request/session;
- bytes/tokens evicted, cache tier and block age/reuse count;
- later reuse attempt, recomputed prompt tokens and observed re-prefill time;
- whether the victim task was on a critical path and any resulting queue delay.

Define the estimated externality charged to agent i:

`EvictionTax_i = sum_{e caused by i} IncrementalRecomputeCost(victim(e))`

`TrueCost_i = DirectCost_i + EvictionTax_i`

Use GPU-seconds, host-bandwidth bytes/seconds or normalized resource units; do not add unlike units without an explicit conversion. Avoid double-counting if multiple evictions contribute to one recomputation. When the exact causal contribution is uncertain, store a range or shared attribution rather than pretending to know the responsible agent with certainty.

The strongest estimate compares an observed replay with a counterfactual that preserves the victim's block or changes admission/retention while holding the workload fixed. An eviction event alone does not prove that all subsequent recompute time was caused by one agent.

## 5. Mixed-traffic measurement and causal provenance

### 5.1 Three numbers, not one "cleaned" number

For every metric, preserve:
- **Raw observed metric:** directly measured under the actual shared workload.
- **Adjusted descriptive metric:** adjusted for declared covariates, with model/version and uncertainty.
- **Causal treatment effect:** candidate-vs-control effect from the randomized/controlled design.

Do not overwrite raw values with adjusted values. Do not call a regression residual a physically isolated measurement.

### 5.2 CUPED / covariate adjustment

For outcome Y_i and a pre-treatment covariate vector X_i, an adjustment is:

`Y_adj_i = Y_obs_i - theta^T (X_i - mean(X))`

Estimate theta from pre-period/control data or a predeclared training partition, then freeze it for the comparison block. Suitable X may include task type/difficulty known before assignment, input-length class, arrival intensity before the block, repository/test suite and time-of-day/host conditions.

Important: do not automatically adjust away variables that the candidate itself changes. Active batch size, queue depth, cache hit rate, KV occupancy, preemption and actual decode concurrency can be treatment mediators. Record them as mechanism/diagnostic metrics. Use them as causal covariates only when their timing and assignment make them pre-treatment or otherwise justified by a valid causal design. Post-treatment adjustment can hide the very effect being measured.

CUPED can reduce variance; it cannot recover an exact "pollution-free" number from arbitrary mixed traffic. Keep treatment assignment and provenance intact.

### 5.3 Switchback washout and carryover

For A/B switchback windows, log the transition period but identify it separately:

`block_state in {WARMUP, WASHOUT, MEASURED, DRAIN, INVALIDATED}`

Estimate washout from residual queue, active sequence, KV/cache and host-memory effects. Choose a washout duration or state-based gate before reading the outcome. Exclude designated washout observations from the primary causal estimator, but retain them for diagnostics. If carryover cannot be washed out cheaply, use a design/model that explicitly accounts for carryover rather than assuming a fixed number of seconds solves it.

ABBA is one possible ordering, not a guarantee of randomization. Randomize/counterbalance block order where feasible and stratify by load regime.

### 5.4 Sequential inference and autocorrelation

Do not repeatedly inspect ordinary p-values and stop when one crosses 0.05. Use an anytime-valid method appropriate to the outcome, such as a pre-specified mixture SPRT/e-process or confidence sequence, with its assumptions recorded.

For paired approximately Gaussian block differences d_i, a two-sided normal-mixture evidence process can be used under an explicit independent-block / known-variance model:

`E_n = sqrt(sigma^2 / (sigma^2 + n*tau^2)) * exp(n^2*tau^2*mean(d)^2 / (2*sigma^2*(sigma^2 + n*tau^2)))`

Crossing `E_n >= 1/alpha` is an anytime evidence threshold only under the model that generated the e-process. It is not valid merely because the formula was copied: serial dependence, variance estimation, optional data selection and multiple candidate comparisons must be handled.

For time-correlated observations, estimate effective sample size approximately as:

`N_eff = N / (1 + 2 * sum_{k=1..K} rho_k)`

Use a defensible truncation/window for autocorrelation estimates. Prefer block-level paired analysis, HAC/cluster-robust uncertainty or block bootstrap when requests within an agent/window are correlated. Do not treat hundreds of requests from one shared batch as hundreds of independent experiments.

### 5.5 Stationarity and load-regime coverage

Separate cold startup/JIT, warmup/cache fill, steady state, pressure and recovery. Do not apply statistical stopping until the run enters its declared measurement state. Stationarity is a diagnostic gate, not a requirement that every cache metric become perfectly constant.

Screen at multiple load/context strata (e.g. low/normal/surge; short/long context; decode-heavy/prefill-heavy). A candidate that loses at low concurrency may win under the intended swarm load. Mark it `NEEDS_HIGH_LOAD`, `NEEDS_LONG_CONTEXT` or similar instead of permanently rejecting it from one stratum.

## 6. Reasoning-effort elasticity and per-step policy

For task class q and reasoning setting e, measure:

`eta_reason(q,e) = Delta P(verified_pass | q,e) / Delta DecodeCost(q,e)`

This is a finite-difference estimate, not a universal derivative. Track the full quality-vs-cost curve by task class: file search/formatting, code generation, root-cause debugging, architecture, tool planning and review.

Choose the least costly setting that meets the quality/reliability target for that step, while allowing escalation when confidence, task difficulty or verifier feedback requires it. Do not infer that a string alias such as `low`, `none`, `minimal` or `high` has the same semantics across model encoders or serving versions. Verify accepted values against the exact checkpoint/tokenizer/engine and store resolved reasoning budget in request provenance.

## 7. Predictive configuration graph and compatibility

Each component has a function-neutral capability record and versioned technical profile:

- mechanism and lifecycle level (request, proxy, scheduler, engine, kernel, host, storage);
- target phase(s): queue, prefill, decode, KV, tools, sandbox, evaluation;
- resource footprint vector (HBM, host RAM, memory bandwidth, PCIe, CPU, FLOPs, network, storage);
- interfaces, data formats, owners and dependencies;
- exact tested GPU/model/runtime scope and evidence grade;
- startup/restart needs, reversibility, observability and rollback;
- known failure modes, old tests and stale assumptions.

Classify pair relationships:
- COMPLEMENTARY;
- DEPENDENCY;
- SUBSTITUTE;
- CONTENDING_RESOURCE;
- CONFLICTING_INTERFACE;
- UNKNOWN.

Reject only proven incompatibilities or combinations that violate explicit invariants. Unknown is not incompatible. Candidate pair prediction is:

`PredictedDelta(X,Y) = PredictedDelta(X) + PredictedDelta(Y) + PredictedInteraction(X,Y)`

The interaction term is a model prediction with uncertainty until measured. Resource overlap, shared queue/KV ownership and duplicate routing authority are features for the predictor, not automatic universal rejection rules.

Choose experiments by expected value/information per resource cost:

`VOI(c) = [P(win|D)*E(positive_goodput_gain|D) + lambda*InformationGain(c)] / [expected_GPU_time(c) + rho*CPU_prep_time(c)]`

Also maintain an exploration floor for poorly understood but potentially high-impact capabilities. Calibrate predictions using predicted-vs-observed gains: rank correlation (e.g. Spearman), absolute error and prediction-interval coverage. If calibration degrades, lower confidence in predictions and increase controlled exploration; do not silently rewrite past predictions.

## 8. Scheduler: SRPT + blocker boost + priority aging

SRPT is useful for shortening completion time when remaining work can be estimated. Pure SRPT can starve long workflows and can be harmful when every step is guessed independently.

Use it as one feature in a gateway/workflow scheduler, not as an assumption that the inference engine can safely preempt arbitrary decode tokens.

For ready task i, a candidate score is:

`Score_i = [Value_i * (1 + gamma*log(1 + DownstreamBlockers_i)) + Aging_i(wait)] / (EstimatedRemainingService_i + epsilon)`

Where:
- Value_i derives from task class, verified acceptance probability, deadline and dependency impact;
- DownstreamBlockers_i counts real blocked descendants, with bounded/log scaling to prevent fan-out gaming;
- Aging_i increases monotonically with queue wait and is capped/calibrated;
- EstimatedRemainingService_i is learned from historical task-class outcomes.

Use:
- authenticated/verified task metadata, not self-declared urgency;
- per-class minimum service and weighted fairness;
- per-task/agent quotas and bounded fan-out boosts;
- queue-age aging and maximum wait SLOs;
- idempotent checkpoints at workflow boundaries;
- protection against priority inversion and retry storms.

The gateway scheduler controls admission/order. The serving engine controls token scheduling. Verify the exact priority semantics of the pinned vLLM/SGLang version before mapping scores into engine priorities. Do not assume a numeric priority field implements SRPT or preemption.

## 9. KV watermark admission and prefix locality

Use dynamic high/low watermarks with hysteresis, not a universal 80% constant.

Let U be usable KV capacity and H current committed/reserved KV blocks. Maintain:
- high watermark H_hi: stop or defer admission of requests whose predicted reservation would cross measured safety headroom;
- low watermark H_lo: resume ordinary admission only after pressure recedes below it;
- per-request estimated KV reservation based on model layout, prompt/context, output budget and observed allocation;
- reserve for critical tool-return/follow-up work and recovery;
- separate metrics for active KV, retained reusable prefix blocks and evictable blocks.

At pressure, first defer new long-context/bulk exploratory requests or apply bounded backpressure; allow already admitted sessions to make progress where safe. Do not indiscriminately preempt all agents or discard high-reuse prefixes. Calibrate watermarks from allocator telemetry, fragmentation, graph/workspace headroom and failure history on the exact deployment.

Prefix-locality routing is useful only when multiple eligible workers/replicas exist. On one TP4 replica, preserve prefix stability within the shared engine; do not introduce a fleet router that has nowhere meaningful to route.

## 10. MAP-Elites + contextual bandits

A single global Champion is insufficient when workloads have different Pareto-optimal configurations. Maintain:
- immutable baseline;
- global best-known Champion;
- a MAP-Elites-style archive of best verified configuration per workload niche;
- candidate pool with uncertainty and evidence status.

Possible niche descriptors:
- load regime;
- context-length class;
- prefill/decode ratio;
- tool fan-out;
- shared-prefix/cache regime;
- task class and quality requirements.

A cell is eligible only after its correctness/quality gates. Preserve diverse solutions rather than overwriting the whole archive with one aggregate winner.

A contextual bandit may choose among pre-validated request-level profiles using context such as task type, input length, current queue/KV pressure and cache regime. Use Thompson Sampling or LinUCB only with:
- safe action set and validated parameter values;
- constrained exploration budget;
- quality and latency guardrails;
- logged context/action/reward and model version;
- delayed reward attribution to final task verification;
- a control profile and automatic fallback.

Do not let a bandit arbitrarily change engine/kernel flags that require a restart. Separate per-request controllable knobs from deployment-level configurations. Use a hierarchical policy: request-level routing among safe profiles, and offline/maintenance-window search for cold engine changes.

## 11. Graceful checkpoint-drain for single-TP4 restarts

"Zero-loss" means preserving task/workflow progress as far as the API and tool contracts permit; it does not mean preserving live GPU KV exactly or guaranteeing that no in-flight generated tokens need replay.

Protocol:
1. Mark the current runtime as DRAINING and stop admitting new GPU work.
2. Queue new requests with trace IDs and bounded backpressure; do not count intentional queueing as request failure.
3. Let active model requests complete where possible. At a deadline, checkpoint workflow state at safe boundaries.
4. Persist conversation/task state, exact prompt/artifact references, tool transaction state, pending calls, idempotency keys and last committed result.
5. Do not claim KV state is preserved unless the engine exposes and validates an exact checkpoint/restore mechanism. Otherwise expect re-prefill after restart.
6. Stop the runtime, verify device/process cleanup, then launch the new immutable manifest.
7. Run health and correctness smoke, JIT warmup and a short cache warmup replay.
8. Resume queued workflows from durable checkpoints; deduplicate tool side effects and record any replayed generation cost.
9. If readiness fails, restore the previous Champion manifest and resume under it.
10. Record drain duration, queued work, interrupted calls, replay tokens, lost/recovered tasks and rollback.

Do not write fake 502 errors for intentional drain. Record a distinct status such as `MAINTENANCE_QUEUED`, `DRAINED_AND_RESUMED` or `REPLAYED_AFTER_RESTART`.

## 12. Semantic context compaction

Compaction is a workflow-memory operation, not a substitute for raw evidence retention or KV eviction.

For each session, preserve:
- objective, constraints and acceptance criteria;
- decisions and their evidence references;
- current code diff/files/commit;
- exact commands, test outcomes and relevant error signatures;
- tool state, pending operations and idempotency keys;
- unresolved questions, next action and required context;
- artifact hashes/URIs for full logs and raw outputs.

Summarize repeated terminal output into structured error groups, counts and artifact links. Keep raw logs, traces and patches immutable. Verify compaction by resuming a sampled session and testing whether it can continue correctly. Rate-limit compaction, use hysteresis and protect active tool transactions.

## 13. Evidence freshness and prediction calibration

Evidence is version-scoped. Record model/checkpoint, GPU, ROCm/driver, kernel/runtime commit, configuration, workload and date.

A heuristic freshness weight may be:

`Freshness(e) = exp(-sum_j(lambda_j * Changed_j)) * exp(-lambda_age * Age(e))`

This is a ranking/confidence aid, not proof that a result became false. Critical dependency changes (e.g. KV layout, kernel ABI, model checkpoint or engine connector API) can mark evidence `STALE_RETEST_REQUIRED` immediately. Smaller changes reduce confidence according to measured relevance.

Keep historical facts and negative results. Never erase a past test. A formerly rejected candidate can become `RETEST_ELIGIBLE` when the mechanism, dependency or target changes; it is not automatically promoted.

Track predictive calibration:
- predicted vs measured gain and interaction;
- signed and absolute prediction error;
- rank correlation among candidates;
- prediction interval coverage;
- calibration by candidate family and workload niche.

If calibration is poor, increase exploration and uncertainty bounds; do not pretend predicted gains are measured.

## 14. Causal bisection and change attribution

Every runtime, prompt, gateway, scheduler, tool, model and evaluation change must emit a versioned change event linked to a manifest and commit. If goodput changes after multiple edits:
1. detect the change point and identify the candidate change set;
2. reconstruct the exact before/after manifests and workload;
3. replay the fixed trace against controlled ablations or use Git/binary bisection where deterministic;
4. test interactions where changes are coupled;
5. report individual effects, interaction effects and unresolved confounding.

Change-point detection indicates when a shift occurred; it does not prove which commit caused it. Leave-one-out replay is useful only if all other conditions can be held sufficiently stable.

## 15. Non-negotiable records and guardrails

Every request, task, agent action, experiment, run and runtime change must be attributable through IDs and timestamps. At minimum preserve:
- raw observed request and task metrics;
- config/manifest and code/checkpoint hashes;
- block phase and warmup/washout classification;
- per-request and aggregate resource observations;
- quality verifier version and holdout cohort;
- statistical method, assumptions, stopping decision and uncertainty;
- prediction vs measured outcomes;
- all failed, invalidated, stale and retriable results.

Do not:
- assert an exact clean TPOT by multiplying observed TPOT by a batch-size ratio;
- use arbitrary token weights as physical GPU accounting;
- treat request count as independent sample size;
- tune and evaluate on the same mutable golden set;
- hard-code 80% KV occupancy, 0.70 PCIe headroom, or fixed concurrency as universal limits;
- permanently reject a candidate from one short or mismatched workload;
- claim zero-loss KV continuity without validated engine support;
- infer causal responsibility from a change point or correlation alone.

## 16. Implementation priority

Implement in this order, without requiring the whole platform before useful measurement is possible:

1. **P0 telemetry provenance:** request/task/agent/trace/experiment/config IDs, raw timings and output counters.
2. **DAG event model:** workflow spans, dependencies, critical path and blocker counts.
3. **Resource/eviction observation:** KV block events, preemptions, recompute and host/GPU pressure; initially report estimates with uncertainty.
4. **Experiment block design:** switchback state, randomized/counterbalanced blocks, warmup/washout markers and raw/adjusted/causal result layers.
5. **Statistical evaluator:** block-aware confidence intervals, sequential method, quality non-inferiority and early-stop reasons.
6. **Scheduler policies:** fairness + aging first, then blocker-aware SRPT and watermark admission using measured engine semantics.
7. **Profile archive and contextual policy:** MAP-Elites niches first; safe contextual bandits only after adequate logged feedback.
8. **Checkpoint-drain and context compactor:** durable workflow state before runtime restarts.
9. **Evidence freshness and causal bisection:** version-aware invalidation and attribution.
10. **Predictive design calibration:** use measured outcomes to calibrate resource/interaction predictions and the next experiment queue.

This staged path is deliberately incremental. Provenance and correct evaluation come before sophisticated automation; otherwise the system will optimize noisy or gameable signals.
