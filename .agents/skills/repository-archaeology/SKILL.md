---
name: repository-archaeology
description: Systematically recover capabilities, constraints and evidence from current and abandoned SUPER code, tests, docs, backlogs, issues, pull requests and Git history before rebuilding or replacing anything.
---

# Repository Archaeology Skill

## Purpose

Before building a new component, learn what the repository and its history already tried. Old work is not automatically correct or current, but it is a source of hypotheses, interfaces, test cases, failure modes and time-saving implementation paths.

This skill is mandatory when:
- starting a new subsystem;
- replacing an existing framework or integration;
- reopening a backlog item;
- preparing the first hardware window;
- investigating a missing feature or unexplained regression.

## Search the complete internal evidence surface

Inspect relevant material from all these groups, not just active source files:

1. **Current documentation:** README files, architecture docs, ADRs, design specs, runbooks, schemas, configs, migration guides and operator notes.
2. **Backlogs and plans:** ROADMAP, TODO lists, milestones, issue trackers, project boards, task manifests, blocked/deferred items, handoff notes and uncompleted PR checklists.
3. **Tests:** unit, integration, end-to-end, hardware, correctness, load, soak, recovery, benchmark and golden tests.
4. **Dormant tests:** skipped tests, xfail/expected-failure tests, quarantined/flaky tests, disabled CI jobs, ignored benchmark targets, tests behind feature flags, commented test cases and tests marked TODO.
5. **Implementation history:** source modules, deleted files, Git log, tags, branches, old commits, revert commits, migration code and previous prototypes.
6. **GitHub history:** open and closed issues, merged and closed PRs, review comments, requested changes, CI results, release notes, discussions and linked artifacts.
7. **Operational evidence:** launch scripts, Dockerfiles, lockfiles, dependency constraints, environment variables, telemetry, crash logs, performance traces and machine-specific workarounds.

Search exact feature names plus variants and terms such as:
`TODO`, `FIXME`, `XXX`, `skip`, `xfail`, `expected failure`, `quarantine`, `flaky`, `disabled`, `ignored`, `abandoned`, `reverted`, `deprecated`, `known issue`, `regression`, `benchmark`, `backlog`, `blocked`, `not implemented`, `workaround`.

Do not assume a closed PR was merged, a merged PR remains enabled, a test still reflects current behavior, or a stale backlog item is still desirable. Confirm current code and commit ancestry.

## Build a capability and test map

For every relevant subsystem, map:

- capability and user-visible behavior;
- current implementation and owner;
- previous implementations/prototypes;
- relevant tests and their current state;
- skipped/failed/abandoned tests and why;
- backlog/issue/PR references;
- runtime dependencies and compatibility assumptions;
- missing coverage and unknowns;
- what can be reused, adapted, revived or safely discarded.

Classify every test as one of:
- active and passing;
- active and failing;
- skipped/xfail with a known reason;
- quarantined/flaky;
- disabled or not wired into CI;
- stale/obsolete;
- not run on target hardware;
- missing.

An unrun test is not a pass. A skipped test is not proof the feature is impossible. A passing CPU unit test is not proof of MI300X/DeepSeek compatibility.

## Investigate abandoned work explicitly

For each abandoned, reverted, skipped or blocked item, identify:
1. original goal and intended capability;
2. implementation and interface;
3. exact failure, missing dependency or reason for abandonment;
4. whether the failure is intrinsic or tied to a now-obsolete version/topology;
5. tests and logs that prove the failure;
6. prerequisites needed to retry;
7. cheapest falsification test;
8. conditions under which it should remain rejected.

Do not revive old code by default. First reproduce the original failure or identify the changed assumption that makes a retry rational.

## Produce a durable archaeology report

Create a table with these columns:

| Capability | Historical artifacts | Test state | Failure / abandonment reason | Reusable parts | Current gap | Next validation | Status |

Include direct file paths, commit hashes, PR/issue URLs, test commands and log/artifact IDs. Record what was actually inspected; state when history or an artifact was inaccessible.

For the next implementation, produce a small traceability chain:

`requirement → historical evidence → current interface → test(s) → experiment → decision`

Every new feature should link to at least one test or explain why a test cannot yet exist. Every known failure should link to a regression test where practical.

## Do not destroy institutional memory

- Do not delete an abandoned test, old benchmark or rejected prototype merely because it is not active.
- Do not rename or rewrite history without preserving a reference.
- Mark stale artifacts with status and a reason; retain the raw report.
- Promote a revived test only after fixing its assumptions and validating it against the current target.
- Keep the short active Roadmap separate from the complete decision/backlog history.

## Completion gate

Repository archaeology is complete only when the agent returns:
- inspected paths, branches/commits and issue/PR ranges;
- capability map;
- dormant/abandoned test inventory;
- evidence-backed reasons for prior failures;
- reusable components and interfaces;
- missing tests and proposed regression coverage;
- ranked next experiments.

If access to part of the repository, issue history or test artifacts is unavailable, state that gap explicitly rather than treating it as empty.


## Evidence freshness and historical recovery

For every reused result, capture its exact runtime manifest, model/checkpoint, GPU architecture, ROCm/driver, engine/kernel commit, flags, connector/layout and workload. Compare those dependencies with the current target before applying the result.

A critical model, KV-layout, ABI, engine API or kernel change may invalidate compatibility evidence; mark it STALE_RETEST_REQUIRED while preserving the original record. A time-decay score may lower confidence, but age alone does not prove a result false. Old rejected or abandoned work becomes RETEST_ELIGIBLE only when a specific changed assumption, mechanism or dependency justifies reconsideration.

Never treat an abandoned test as wasted history. Recover what capability it tested, what conditions caused it to fail, whether its interface can be reused and the cheapest falsification test under the current stack.