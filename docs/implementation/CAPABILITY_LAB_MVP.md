# SUPER Capability Lab — executable MVP

The branch now contains an initial implementation slice rather than documentation alone.

## Implemented code capabilities

| Capability | Behavior | Status and boundary |
|---|---|---|
| C001 | Inventory repository files, classify source/tests/docs/generated files, locate build surfaces and hash bounded files | Implemented read-only inspection |
| C002 | Discover applicable AGENTS.md / CONTRIBUTING.md files from repository root through target directory and return exact text + hashes | Implemented; does not reinterpret instructions |
| C004 | Find exact identifier occurrences with file/line provenance | Implemented lexical search; not a language-aware call graph |
| C005 | Map source symbol impact, direct test references and filename-linked test candidates | Implemented bounded lexical scan with SHA-256 evidence; heuristic, read-only |
| U001 | Capture explicit text/file/folder/agent-output context into ContextCard; attach an ActionRequest and build a typed TaskProposal | Implemented as a local library contract; does not dispatch or start agents |

## Local media adapter

FFmpegMediaAdapter performs deterministic local edits using fixed ffmpeg/ffprobe argument profiles:

- TRANSCODE_MP4 — H.264/AAC MP4 output.
- VERTICAL_9_16 — 1080×1920 vertical video with aspect-preserving padding.
- EXTRACT_AUDIO_WAV — PCM WAV at 48 kHz.
- TRIM — bounded time range into a new MP4.

This is conventional local media processing, not AI video generation or semantic video-to-video restyling. AI model adapters, transcription, scene segmentation, subtitles, template rendering and quality/rights evaluation remain later work.

## Run

Repository inspection:

    PYTHONPATH=src python -m super_capabilities --workspace /path/to/repository --capability C001
    PYTHONPATH=src python -m super_capabilities --workspace /path/to/repository --capability C002 --target src/module.py
    PYTHONPATH=src python -m super_capabilities --workspace /path/to/repository --capability C004 --target src --symbol calculate

Local video operations:

    PYTHONPATH=src python -m super_capabilities --workspace /path/to/media --media-operation VERTICAL_9_16 --input ad.mp4 --output ad_vertical.mp4
    PYTHONPATH=src python -m super_capabilities --workspace /path/to/media --media-operation EXTRACT_AUDIO_WAV --input ad.mp4 --output ad_audio.wav
    PYTHONPATH=src python -m super_capabilities --workspace /path/to/media --media-operation TRIM --input ad.mp4 --output ad_clip.mp4 --start-seconds 2 --end-seconds 8

Run tests:

    PYTHONPATH=src python -m unittest discover -s tests -v

## Local validation performed

- 13 tests passed for the new Universal Context & Action Unit and FFmpeg adapter using temporary fixtures and a synthetic video/audio clip.
- CLI help/argument registration smoke check passed.
- A real local CLI smoke run converted a generated test clip into 1080×1920 vertical MP4 and returned a PASS receipt.
- New context-card and task-proposal schema files parsed as valid JSON.
- These local tests do not establish Windows packaging, Chrome integration, desktop capture, model quality, GPU compatibility or production readiness. CI/GitHub Actions results are reported separately.

## Safety and execution contract

- Context capture is explicit: selected text, selected files/folders, or user-exported app diagnostics.
- The package does not enumerate/monitor all processes, read process memory, scrape cookies/tokens/passwords, capture all windows silently or use unrestricted CDP.
- Media operations use fixed FFmpeg argument profiles, no shell, a local protocol allowlist, path/symlink containment, bounded size/time and no overwrite by default.
- No remote provider calls, network fetch, GPU execution, public publication or financial actions are started.
- ActionRequest creates a proposal only. Miniature is the only task DAG, permission/budget authority and dispatcher.
- A PASS receipt means only that the selected local operation completed; it does not authorize an external action or promote the whole capability catalogue to VERIFIED.

## Krypton three-repository worker bridge

The current branch also includes a **local/read-only integration candidate** connecting the three repository roles:

- Miniature TaskSpec proposal → SUPER capability runner → optional, pre-exported Studious RepoIntel capsule proof → artifact and usage receipts.
- The adapter currently admits only C001/C002/C004. It does not generate/apply code patches or start a coding agent.
- Studious capsules are validated by schema, exact repository SHA, FRESH status and pack SHA-256. The bridge does not build/refresh RepoIntel.
- Capsule contents are currently verified and referenced as provenance; they are not yet injected into an LLM prompt.
- Result receipts include an integrity checksum, not a cryptographic signature or authenticated sender identity.

Install and run the local bridge:

    python -m pip install --no-deps -e .
    super-bridge --task-spec task.json --workspace /path/to/selected/repository --capsule context-pack.json

The capsule argument is optional only when the TaskSpec omits its Studious context reference. See [the full three-repository bridge contract](../integrations/KRYPTON_THREE_REPO_WORKER_BRIDGE.md) and [the v1 schemas](../schemas/).

Miniature remains the only scheduler, authorization authority, budget owner and global STOP. A future mutating coding-worker mode requires an authenticated Miniature task grant/ChangeIntent, isolated worktree, path/symbol ownership, independent evaluation and Miniature-owned integration. None of those mutation permissions are granted by this local bridge.


### C005 — Symbol Impact & Test Discovery

C005 scans an explicitly selected repository scope for a valid symbol, classifies source and test references, records SHA-256 hashes for reported files, and suggests additional tests by matching test-file names to impacted source-module names. It is lexical and heuristic, not a compiler, type checker or complete call graph. The scan is bounded by the RunConfig file/count limits and fixed match/result caps. Any truncation, skipped file or result cap produces `NEEDS_REVIEW`; no source files are modified and the worker uses no network, shell, subprocess or GPU.


## Creator asset rights preflight (supporting library S006)

`super_capabilities.creative_rights.evaluate_asset_rights` checks a selected asset's declared use scope, territory, validity window, evidence references and (when identifiable voice is present) separate performer consent. It returns `DRAFT_ONLY`, `REVIEW_REQUIRED`, `EVIDENCE_PRESENT` or `BLOCKED` with reason codes.

This is a non-authorizing helper, not a legal opinion or proof that supplied evidence is authentic. It always returns `authorization=false`, `legal_rights_verified=false`, `dispatch_allowed=false` and `miniature_review_required=true`. Owner declarations support draft-only work; public distribution, monetization and advertising require matching evidence marked VERIFIED by the upstream review process. Miniature remains the only task/approval authority. S006 is a local library helper and is deliberately **not** admitted by the current TaskSpec bridge.

Run its deterministic tests with:

    PYTHONPATH=src python -m unittest discover -s tests -p test_creative_rights.py -v
