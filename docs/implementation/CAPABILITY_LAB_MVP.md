# SUPER Capability Lab — executable slice

This package implements a deliberately narrow, offline subset of the Capability Lab catalogue.

| Capability | Implemented behavior | Boundary |
|---|---|---|
| C001 | Inventory repository files, classify source/tests/docs/generated files, identify build surfaces and hash bounded files | Read-only local filesystem |
| C002 | Discover applicable AGENTS.md / CONTRIBUTING.md files from repository root through the target directory and return their exact contents with hashes | Surfaces instructions verbatim; does not infer or rewrite policy |
| C004 | Find exact identifier occurrences and line provenance in supported source files | Lexical matches only; not a language-aware call graph |

Only these three IDs are accepted. The remaining C001–C100 and N001–N200 entries remain planned; catalogue membership is not implementation evidence.

## Run

    PYTHONPATH=src python -m super_capabilities --capability C001 --workspace /path/to/repository
    PYTHONPATH=src python -m super_capabilities --capability C002 --workspace /path/to/repository --target src/module.py
    PYTHONPATH=src python -m super_capabilities --capability C004 --workspace /path/to/repository --target src --symbol calculate

Run tests without third-party dependencies:

    PYTHONPATH=src python -m unittest discover -s tests -v

## Safety and execution contract

- No shell commands, subprocesses, network requests, GPU operations, provider calls or external side effects.
- Filesystem access is read-only and bounded by max_files / max_file_bytes.
- Symlinks and paths escaping the explicit workspace root are rejected or skipped.
- Generated/dependency/build directories are excluded from recursive inventory.
- Every run returns a structured receipt and a SHA-256 hash of canonical JSON output.
- A PASS means only that the selected offline inspection completed; it is not a code-change approval or capability-wide verification.
