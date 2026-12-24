# Krypton authorization handoff: ChangeIntent → TaskGrant → SUPER

**Status:** contract preparation only. Runtime authorization and mutation are not enabled.  
**Canonical authority:** `BobIvans/miniature-infrence`, issue #36.  
**Worker adapter:** SUPER PR #2.  
**Current admitted SUPER capabilities:** C001 / C002 / C004 / C005, local and read-only.

## 1. Two different records

### ChangeIntent — what the user wants changed

A ChangeIntent is an immutable, versioned and source-linked statement of intent. It records the original request (when available), normalized objective, related goal, repository and exact base SHA, permitted paths, requested bounded operations, acceptance criteria, required tests, exclusions and risk classification.

The original request and source provenance must not be overwritten by later summaries. A changed objective or permission boundary creates a new revision with a new content hash and a link to the prior revision. Approval is a separate, auditable EventStore event; a text field saying `APPROVED` is not proof by itself.

Schema: `docs/schemas/krypton-change-intent.schema.json`.

### TaskGrant — what a worker is allowed to do

A TaskGrant is a short-lived, task-specific capability issued by Miniature only after its authorization policy confirms the ChangeIntent and any required human approval. It binds:

- task ID and goal ID;
- exact ChangeIntent SHA-256;
- worker audience and canonical repository;
- target repository and exact base commit SHA;
- exact allowed paths;
- granular operations;
- hard file, diff, time, model-token, provider-spend and GPU limits;
- issue/expiry time, single-use nonce and revocation epoch;
- detached Ed25519 signature and key ID.

Schema: `docs/schemas/krypton-task-grant.schema.json`.

A TaskGrant is not a permanent worker credential and must never be copied into an LLM prompt. A worker receives only the scoped grant envelope and the minimum public verification material it needs.

## 2. Binding and cryptographic verification

1. Miniature stores the approved ChangeIntent as an immutable event/artifact and calculates its SHA-256 over canonical JSON.
2. Miniature creates a TaskGrant whose `change_intent_sha256`, `task_id`, `goal_id`, `repository.full_name` and `repository.base_sha` exactly match the approved ChangeIntent.
3. Miniature signs the canonical grant payload with its Ed25519 signing key. The signature is detached from the payload fields; define the exact signed-field exclusion and canonicalization consistently across implementations. Use RFC 8785 JSON Canonicalization Scheme (JCS) and sign the UTF-8 bytes.
4. SUPER verifies the Ed25519 signature against a pinned Miniature public key and key ID, then checks audience, worker identity, scope, paths, base SHA, expiry, nonce uniqueness, revocation epoch and every numeric budget.
5. The lease/worktree owner rechecks authorization at admission and before each mutating step. A grant cannot survive task cancellation, STOP, expiry, revocation or a changed base.
6. SUPER returns bounded patch, test and evaluation receipts to Miniature. Miniature alone decides whether to integrate, create/update a PR, or request more owner review.

**Fail closed:** unknown key, invalid signature, unsupported algorithm, missing approval event, mismatched intent/hash/base, expired or replayed nonce, revoked epoch, stale lease, path escape, excess diff/runtime/token/spend/GPU budget, or unknown operation must block the task. Do not retry under a broader grant automatically.

## 3. Least-privilege scope

The proposed scope vocabulary is intentionally small:

- `REPO_READ` — read only the explicitly granted repository snapshot.
- `PATCH_PROPOSE` — produce a patch artifact; no workspace write.
- `WORKTREE_WRITE` — apply the bounded patch only inside the lease-owned isolated worktree.
- `TEST_RUN` — run an allowlisted test profile in a resource-limited sandbox.

The initial contract pins provider spend and GPU seconds to zero. Shell access, arbitrary network, secrets, credential access, host control, deployments, commits/pushes, merges, public publishing, ad spend, wallets, signers, transaction sending, borrowing, swaps and payments are not scopes in this contract. A future requirement must be separately reviewed and versioned; do not smuggle it into an existing scope.

## 4. Integration with the current bridge

The existing `krypton.task-spec.v1` is still a declaration-only, read-only request format. Its `coordinator` field is not an authenticated identity. The current `execute_task_spec()` path accepts only C001/C002/C004/C005 as local read-only capabilities and must not accept `PATCH_PROPOSE` or `WORKTREE_WRITE` merely because these schemas exist.

Before enabling a mutating worker, Miniature must provide:
- authoritative approval events and a trusted EventStore reference;
- signing-key custody, public-key distribution/rotation and revocation semantics;
- one-use nonce persistence and lease fencing;
- task cancellation and global STOP checks before every write/test operation;
- bounded worktree ownership, patch size/path policy and test sandbox;
- an independent evaluator and artifact receipts;
- conflict resolution with Miniature PR #127's dispatch/launch freeze proposal.

This PR adds machine-readable preparation contracts only. It does not implement signature verification, authorization, a scheduler, a coding agent, a patch applier, or runtime dispatch. No test in this PR should be described as proving cryptographic authenticity or production authorization.

## 5. Required negative tests before runtime admission

- altered payload / invalid signature;
- unknown or rotated-out signing key;
- ChangeIntent SHA mismatch or rejected/revised intent;
- wrong repository, base SHA, worker audience or task identity;
- path traversal, symlink escape or path outside allowlist;
- unsupported scope or attempt to widen scopes;
- expired, revoked or replayed grant;
- lease cancellation / global STOP during a multi-step task;
- file, diff, runtime, model-token, provider-spend or GPU limit exceeded;
- stale repo state between grant issue and worker admission.

## 6. Shared ownership across all three repositories

- **Miniature:** intent lifecycle, operator approval, key custody, TaskGrant issuance, one DAG/scheduler, lease/revocation, EventStore, budgets, cancellation, STOP, integration and UX.
- **SUPER:** worker capability execution, scoped patch/test artifacts, resource receipts and verification of Miniature-issued grants. No independent scheduler or authorization database.
- **Studious:** read-only RepoIntel evidence and exact-SHA context capsules; no duplicated context graph and no authority to issue TaskGrants.

The voice/media client, Chat/Code/Research/Creator/Web3 workbench and local TTS player are clients of the same Miniature task/memory/event plane. None gets authority by being the UI that originated the request.
