# SUPER Capability Lab — executable MVP

The branch now contains an initial implementation slice rather than documentation alone.

## Implemented code capabilities

| Capability | Behavior | Status and boundary |
|---|---|---|
| C001 | Inventory repository files, classify source/tests/docs/generated files, locate build surfaces and hash bounded files | Implemented read-only inspection |
| C002 | Discover applicable AGENTS.md / CONTRIBUTING.md files from repository root through target directory and return exact text + hashes | Implemented; does not reinterpret instructions |
| C004 | Find exact identifier occurrences with file/line provenance | Implemented lexical search; not a language-aware call graph |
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
