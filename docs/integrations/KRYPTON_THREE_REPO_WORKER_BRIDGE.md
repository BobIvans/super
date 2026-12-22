# Krypton three-repository worker bridge

**Status:** implemented local/read-only adapter candidate; not a production dispatcher.  
**Primary implementation:** SUPER PR #2.  
**Contract authority to reconcile:** Miniature Inference issue #36.  
**Context producer:** Studious Pancake PR #723 (Draft; not merged to `main`).  

## 1. Ownership — one system, three repositories

| Repository | Sole responsibility | This bridge does |
|---|---|---|
| `BobIvans/miniature-infrence` | Krypton UI, canonical task DAG/scheduler, approvals, budgets, EventStore, memory and global STOP | Names Miniature as coordinator; does not create another queue or ledger |
| `BobIvans/super` | Local/remote worker capabilities, inference/runtime adapters, execution and usage evidence | Accepts a proposed TaskSpec and runs only the local read-only subset |
| `BobIvans/studious-pancake` | RepoIntel snapshots, graph/context retrieval and Web3 research/simulation evidence | Supplies an already-exported SHA-bound context capsule; no graph is copied into SUPER |

The TaskSpec is a worker input contract, not a second scheduler, a claim database or proof of authorization. The `coordinator` string is currently a declaration, not an authenticated identity. Before any mutating worker is enabled, Miniature must provide an authenticated task grant/ChangeIntent and enforce its existing lease, budget, cancellation and STOP policy.

## 2. Current local vertical slice

1. A caller supplies one bounded `krypton.task-spec.v1` JSON document and an explicitly selected local workspace.
2. Optionally, the caller supplies a pre-exported Studious context capsule and its expected `repo_sha` / `pack_sha256`.
3. SUPER verifies the capsule schema, canonical pack checksum, exact Studious repository SHA and `FRESH` freshness marker. It never builds or refreshes RepoIntel.
4. SUPER invokes one existing read-only capability: `C001` repository inventory, `C002` instruction discovery, or `C004` lexical symbol provenance.
5. The adapter returns a worker result, artifact receipt, usage receipt and a deterministic receipt checksum.

The output keeps context provenance separate from the SUPER workspace revision. In this version the capsule is verified and referenced as evidence, but its contents are not yet injected into a model prompt or passed to a coding agent.

## 3. Machine contracts

- `docs/schemas/krypton-task-spec.schema.json`
- `docs/schemas/krypton-worker-capability.schema.json`
- `docs/schemas/krypton-usage-receipt.schema.json`
- `docs/schemas/krypton-artifact-receipt.schema.json`
- `docs/schemas/krypton-super-worker-result.schema.json`

Python entry points:

- `super-bridge --task-spec task.json --workspace <explicit-workspace> --capsule context-pack.json`
- `python -m super_capabilities.bridge --task-spec task.json --workspace <explicit-workspace> --capsule context-pack.json`

Install the package in the chosen environment with `python -m pip install -e .`. Omitting `--capsule` is valid only when the TaskSpec has no `context_capsule` reference.

## 4. Example TaskSpec

```json
{
  "schema": "krypton.task-spec.v1",
  "task_id": "task_repo_audit_001",
  "goal_id": "goal_krypton_integration",
  "coordinator": "MINIATURE_INFERENCE",
  "worker_repo": "BobIvans/super",
  "capability_id": "C001",
  "target_path": ".",
  "symbol": null,
  "limits": {
    "max_files": 1000,
    "max_file_bytes": 1000000
  },
  "context_capsule": {
    "provider": "STUDIOUS_PANCAKE",
    "repo_full_name": "BobIvans/studious-pancake",
    "repo_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "pack_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "schema": "studious.universal-data-plane.v1.context-pack"
  }
}
```

The SHA values above are placeholders. A real request must use the exact values from a real exported capsule.

## 5. Hard limits in this version

- Only `C001`, `C002` and `C004` are admitted.
- No patch generation or application, no worktree writes and no automatic commit/PR creation.
- No network access, shell, hidden PC/process observation, credential capture or process-memory access.
- No GPU, cloud provisioning, provider API spend or wallet/signing capability.
- The receipt's `receipt_sha256` detects accidental or malicious content changes; it is **not** a digital signature and does not authenticate the sender.
- Studious capsule contents are verified but not yet used as model context in this implementation.
- `network_calls=0`, `gpu_seconds=0`, `provider_spend_usd=0` and `workspace_mutations=0` are properties of this code path, not estimates of external service usage.

## 6. Next integration sequence

1. Reconcile this proposed TaskSpec and receipt schema with Miniature issue #36; Miniature remains the only task/approval authority.
2. Add authenticated task-grant and ChangeIntent verification, using the existing Miniature task lifecycle/lease design rather than a SUPER scheduler.
3. Reconcile the historical Miniature Hermes runner work in closed-unmerged PRs #17/#18 before reusing or replacing it; do not assume those PRs are active code.
4. Confirm the Studious PR #723 exporter is available on an approved base and produce a fresh graph/export receipt for an exact pinned SHA. Do not silently consume stale or unmerged branch code.
5. Add a separate, explicitly authorized coding-worker mode: isolated worktree, path/symbol ownership, bounded patch artifact, clean-checkout tests, independent evaluator and Miniature-owned integration. This is not implemented by this read-only bridge.

Voice, Chrome and mobile clients should ultimately create/update ContextCards through Miniature and submit the same TaskSpec contract. Voice is an input surface, not the scheduler or the background worker process.
