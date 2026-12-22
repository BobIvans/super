"""Read-only, offline implementation slice for SUPER capabilities C001/C002/C004.

This runner intentionally does not execute shell commands, access the network,
write into the target workspace, or request GPU resources.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .contracts import ArtifactReceipt, ConfigurationError, RunConfig, RunReceipt, RunStatus


IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", ".tox", ".mypy_cache",
    ".pytest_cache", "__pycache__", "node_modules", "vendor", "dist", "build",
    "target", ".next", ".turbo", "coverage",
}
CODE_SUFFIXES = {
    ".py", ".pyi", ".rs", ".go", ".js", ".jsx", ".ts", ".tsx", ".java",
    ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".rb", ".php", ".swift",
    ".kt", ".kts", ".scala", ".sh", ".ps1",
}
BUILD_SURFACES = {
    "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "Pipfile",
    "poetry.lock", "uv.lock", "Cargo.toml", "Cargo.lock", "package.json",
    "pnpm-lock.yaml", "yarn.lock", "package-lock.json", "go.mod", "go.sum",
    "Makefile", "Dockerfile", "docker-compose.yml", "compose.yaml", "justfile",
    "CMakeLists.txt", "build.gradle", "pom.xml",
}


class WorkspaceReader:
    """Read files below one explicit root while rejecting symlinks and traversal."""

    def __init__(self, root: Path, max_files: int, max_file_bytes: int) -> None:
        try:
            resolved = root.expanduser().resolve(strict=True)
        except OSError as exc:
            raise ConfigurationError(f"workspace cannot be resolved: {exc}") from exc
        if not resolved.is_dir():
            raise ConfigurationError("workspace must be an existing directory")
        self.root = resolved
        self.max_files = max_files
        self.max_file_bytes = max_file_bytes

    def resolve_target(self, relative: str) -> Path:
        candidate = self.root / relative
        cursor = self.root
        for part in Path(relative).parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ConfigurationError("symlink targets are not allowed")
        try:
            resolved = candidate.resolve(strict=True)
        except OSError as exc:
            raise ConfigurationError(f"target does not exist: {relative}") from exc
        if not resolved.is_relative_to(self.root):
            raise ConfigurationError("target escapes the workspace")
        return resolved

    def files(self, start: Path | None = None) -> tuple[list[Path], bool]:
        base = start or self.root
        if not base.is_relative_to(self.root):
            raise ConfigurationError("scan root escapes the workspace")
        if base.is_file():
            return ([base] if not base.is_symlink() else []), False
        found: list[Path] = []
        truncated = False
        for current, dirs, filenames in os.walk(base, topdown=True, followlinks=False):
            current_path = Path(current)
            dirs[:] = sorted(
                d for d in dirs
                if d not in IGNORED_DIRS and not (current_path / d).is_symlink()
            )
            for filename in sorted(filenames):
                path = current_path / filename
                if path.is_symlink() or not path.is_file():
                    continue
                try:
                    if not path.resolve(strict=True).is_relative_to(self.root):
                        continue
                except OSError:
                    continue
                if len(found) >= self.max_files:
                    truncated = True
                    return found, truncated
                found.append(path)
        return found, truncated

    def read_text(self, path: Path) -> str | None:
        if path.is_symlink():
            return None
        try:
            if path.stat().st_size > self.max_file_bytes:
                return None
            with path.open("rb") as handle:
                data = handle.read(self.max_file_bytes + 1)
            if len(data) > self.max_file_bytes:
                return None
            return data.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _classify(path: Path, relative: str) -> str:
    parts = {p.lower() for p in Path(relative).parts}
    name = path.name.lower()
    if "generated" in parts or name.endswith((".generated.py", ".min.js", ".min.css")):
        return "generated"
    if any("test" in part for part in parts) or name.startswith("test_") or name.endswith("_test.py"):
        return "tests"
    if "docs" in parts or name in {"readme", "readme.md", "readme.rst", "changelog.md", "contributing.md"}:
        return "docs"
    if path.suffix.lower() in CODE_SUFFIXES:
        return "source"
    return "other"


def _repository_map(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    paths, truncated = reader.files()
    buckets: dict[str, list[dict[str, Any]]] = {
        "source": [], "tests": [], "docs": [], "generated": [], "other": [],
    }
    build_surfaces: list[str] = []
    for path in paths:
        relative = reader.relative(path)
        category = _classify(path, relative)
        try:
            size = path.stat().st_size
        except OSError:
            continue
        digest: str | None = None
        if size <= config.max_file_bytes:
            try:
                with path.open("rb") as handle:
                    raw = handle.read(config.max_file_bytes + 1)
                if len(raw) > config.max_file_bytes:
                    digest = None
                else:
                    digest = _sha256(raw)
            except OSError:
                continue
        buckets[category].append({"path": relative, "bytes": size, "sha256": digest})
        if path.name.lower() in BUILD_SURFACES:
            build_surfaces.append(relative)
    return {
        "workspace": str(reader.root),
        "counts": {key: len(value) for key, value in buckets.items()},
        "files": buckets,
        "build_surfaces": sorted(build_surfaces),
        "truncated": truncated,
        "read_only": True,
    }


def _instruction_documents(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    target = reader.resolve_target(config.target_path)
    directory = target.parent if target.is_file() else target
    ancestors: list[Path] = []
    current = directory
    while current.is_relative_to(reader.root):
        ancestors.append(current)
        if current == reader.root:
            break
        current = current.parent
    documents: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    # Root-to-leaf order makes inheritance explicit.
    for directory_path in reversed(ancestors):
        for name in ("AGENTS.md", "CONTRIBUTING.md"):
            path = directory_path / name
            if not path.exists() or path.is_symlink() or not path.is_file():
                continue
            content = reader.read_text(path)
            relative = reader.relative(path)
            if content is None:
                skipped.append({"path": relative, "reason": "unreadable, non-UTF-8 or over size limit"})
                continue
            raw = content.encode("utf-8")
            documents.append({"path": relative, "sha256": _sha256(raw), "content": content})
    return {
        "target_path": config.target_path,
        "documents": documents,
        "skipped": skipped,
        "instruction_count": len(documents),
        "note": "Documents are surfaced verbatim; this runner does not infer or rewrite policy.",
    }


def _symbol_provenance(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    assert config.symbol is not None
    base = reader.resolve_target(config.target_path)
    paths, truncated = reader.files(base)
    identifier = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(config.symbol)}(?![A-Za-z0-9_])")
    hits: list[dict[str, Any]] = []
    skipped_large = 0
    match_limit_reached = False
    for path in paths:
        if path.suffix.lower() not in CODE_SUFFIXES:
            continue
        text = reader.read_text(path)
        if text is None:
            skipped_large += 1
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if identifier.search(line):
                stripped = line.strip()
                if re.search(rf"\b(def|class|fn|function)\s+{re.escape(config.symbol)}\b", stripped):
                    kind = "declaration"
                elif re.search(rf"\b{re.escape(config.symbol)}\s*\(", stripped):
                    kind = "possible_call"
                else:
                    kind = "reference"
                if len(hits) >= 1_000:
                    match_limit_reached = True
                    break
                hits.append({
                    "path": reader.relative(path),
                    "line": line_number,
                    "kind": kind,
                    "excerpt": stripped[:240],
                })
            if match_limit_reached:
                break
        if match_limit_reached:
            break
    return {
        "symbol": config.symbol,
        "target_path": config.target_path,
        "matches": hits,
        "match_count": len(hits),
        "truncated": truncated,
        "skipped_unreadable_or_large_files": skipped_large,
        "match_limit_reached": match_limit_reached,
        "note": "Lexical identifier matches only; not a language-aware call graph.",
    }


def _symbol_impact(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    """Build a bounded lexical impact map and candidate-test index for a symbol."""
    assert config.symbol is not None
    base = reader.resolve_target(config.target_path)
    paths, truncated = reader.files(base)
    identifier = re.compile(
        rf"(?<![A-Za-z0-9_]){re.escape(config.symbol)}(?![A-Za-z0-9_])"
    )
    source_files: list[dict[str, Any]] = []
    direct_test_files: list[dict[str, Any]] = []
    test_index: list[dict[str, str]] = []
    skipped_files: list[dict[str, str]] = []
    skipped_file_count = 0
    scanned_code_files = 0
    total_matches = 0
    match_limit_reached = False
    file_result_limit_reached = False
    per_file_match_limit_reached = False
    max_total_matches = 1_000
    max_matches_per_file = 20
    max_result_files = 200

    for path in paths:
        if path.suffix.lower() not in CODE_SUFFIXES:
            continue
        relative = reader.relative(path)
        category = _classify(path, relative)
        if category not in {"source", "tests"}:
            continue
        scanned_code_files += 1
        try:
            if path.is_symlink():
                skipped_file_count += 1
                if len(skipped_files) < 50:
                    skipped_files.append({"path": relative, "reason": "symlink"})
                continue
            if path.stat().st_size > config.max_file_bytes:
                skipped_file_count += 1
                if len(skipped_files) < 50:
                    skipped_files.append({"path": relative, "reason": "file exceeds max_file_bytes"})
                continue
            with path.open("rb") as handle:
                raw = handle.read(config.max_file_bytes + 1)
            if len(raw) > config.max_file_bytes:
                skipped_file_count += 1
                if len(skipped_files) < 50:
                    skipped_files.append({"path": relative, "reason": "file grew beyond max_file_bytes"})
                continue
            content = raw.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            skipped_file_count += 1
            if len(skipped_files) < 50:
                skipped_files.append({"path": relative, "reason": "unreadable or non-UTF-8"})
            continue

        digest = _sha256(raw)
        if category == "tests":
            test_index.append({"path": relative, "sha256": digest, "module_stem": path.stem.lower()})

        file_matches: list[dict[str, Any]] = []
        file_match_count = 0
        for line_number, line in enumerate(content.splitlines(), start=1):
            if not identifier.search(line):
                continue
            if total_matches >= max_total_matches:
                match_limit_reached = True
                break
            file_match_count += 1
            total_matches += 1
            if len(file_matches) < max_matches_per_file:
                stripped = line.strip()
                if re.search(rf"\b(def|class|fn|function)\s+{re.escape(config.symbol)}\b", stripped):
                    kind = "declaration"
                elif re.search(rf"\b{re.escape(config.symbol)}\s*\(", stripped):
                    kind = "possible_call"
                else:
                    kind = "reference"
                file_matches.append({"line": line_number, "kind": kind, "excerpt": stripped[:240]})
            else:
                per_file_match_limit_reached = True
        if file_match_count:
            entry = {
                "path": relative, "sha256": digest, "match_count": file_match_count,
                "matches": file_matches, "matches_truncated": file_match_count > max_matches_per_file,
            }
            bucket = source_files if category == "source" else direct_test_files
            if len(bucket) < max_result_files:
                bucket.append(entry)
            else:
                file_result_limit_reached = True
        if match_limit_reached:
            break

    source_stems = {
        Path(item["path"]).stem.lower() for item in source_files
        if Path(item["path"]).stem not in {"", "__init__"}
    }
    related_test_files: list[dict[str, Any]] = []
    direct_paths = {item["path"] for item in direct_test_files}
    for item in test_index:
        reasons: list[str] = []
        if item["path"] in direct_paths:
            reasons.append("direct_symbol_reference")
        matching_modules = sorted(stem for stem in source_stems if stem in item["module_stem"])
        if matching_modules:
            reasons.append("filename_matches_impacted_module")
        if not reasons:
            continue
        if len(related_test_files) >= max_result_files:
            file_result_limit_reached = True
            break
        related_test_files.append({
            "path": item["path"], "sha256": item["sha256"], "reasons": reasons,
            "related_source_modules": matching_modules,
        })

    incomplete = (
        truncated or skipped_file_count > 0 or match_limit_reached
        or file_result_limit_reached or per_file_match_limit_reached
    )
    return {
        "symbol": config.symbol,
        "target_path": config.target_path,
        "summary": {
            "impacted_source_files": len(source_files),
            "direct_test_files": len(direct_test_files),
            "related_test_candidates": len(related_test_files),
            "symbol_matches": total_matches,
            "scanned_code_files": scanned_code_files,
        },
        "source_files": source_files,
        "direct_test_files": direct_test_files,
        "related_test_candidates": related_test_files,
        "scan": {
            "truncated": truncated,
            "skipped_file_count": skipped_file_count,
            "skipped_files": skipped_files,
            "match_limit_reached": match_limit_reached,
            "per_file_match_limit_reached": per_file_match_limit_reached,
            "file_result_limit_reached": file_result_limit_reached,
            "complete": not incomplete,
            "read_only": True,
        },
        "note": (
            "Lexical identifier matches only, not a language-aware call graph. "
            "Filename-based test links are heuristic candidates, not proof of dependency "
            "or test coverage. Review the pinned source hashes before editing."
        ),
    }


def _entrypoint_trace(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    """Trace a Python entrypoint's bounded local import closure without execution."""
    entry = reader.resolve_target(config.target_path)
    if not entry.is_file() or entry.suffix.lower() not in {".py", ".pyi"}:
        raise ConfigurationError("C003 target_path must identify a Python source file")

    all_paths, truncated = reader.files()
    python_paths = [p for p in all_paths if p.suffix.lower() in {".py", ".pyi"}]
    module_index: dict[str, Path] = {}
    for path in python_paths:
        relative = Path(reader.relative(path))
        module_parts = list(relative.with_suffix("").parts)
        if module_parts and module_parts[-1] == "__init__":
            module_parts.pop()
        if module_parts:
            module_index[".".join(module_parts)] = path

    def module_name(path: Path) -> str:
        relative = Path(reader.relative(path))
        parts = list(relative.with_suffix("").parts)
        if parts and parts[-1] == "__init__":
            parts.pop()
        return ".".join(parts)

    def relative_module(path: Path, module: str, level: int) -> str:
        if level <= 0:
            return module
        package = module_name(path).split(".") if module_name(path) else []
        if path.name != "__init__.py" and package:
            package = package[:-1]
        keep = max(0, len(package) - level + 1)
        return ".".join(package[:keep] + (module.split(".") if module else []))

    def call_name(node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            prefix = call_name(node.value)
            return f"{prefix}.{node.attr}" if prefix else node.attr
        return type(node).__name__

    boundary_prefixes = (
        "subprocess.", "socket.", "requests.", "httpx.", "urllib.",
        "multiprocessing.", "ctypes.", "importlib.",
    )
    boundary_exact = {"eval", "exec", "compile", "open", "__import__"}
    visited: set[Path] = set()
    queue: list[tuple[Path, int]] = [(entry, 0)]
    traced_modules: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    unresolved_local_imports: list[dict[str, Any]] = []
    runtime_boundaries: list[dict[str, Any]] = []
    depth_limit_reached = False
    module_limit_reached = False
    max_depth = 8

    while queue:
        path, depth = queue.pop(0)
        if path in visited:
            continue
        visited.add(path)
        relative = reader.relative(path)
        if len(traced_modules) >= config.max_files:
            module_limit_reached = True
            break
        try:
            if path.is_symlink() or path.stat().st_size > config.max_file_bytes:
                skipped.append({"path": relative, "reason": "symlink or file exceeds size limit"})
                continue
            with path.open("rb") as handle:
                raw = handle.read(config.max_file_bytes + 1)
            if len(raw) > config.max_file_bytes:
                skipped.append({"path": relative, "reason": "file grew beyond size limit"})
                continue
            source = raw.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            skipped.append({"path": relative, "reason": "unreadable or non-UTF-8"})
            continue

        digest = _sha256(raw)
        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError as exc:
            skipped.append({"path": relative, "reason": f"syntax error at line {exc.lineno or 0}"})
            continue

        imports: list[dict[str, Any]] = []
        calls: list[dict[str, Any]] = []
        internal_targets: set[Path] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    resolved = module_index.get(alias.name)
                    imports.append({
                        "line": node.lineno, "module": alias.name, "kind": "import",
                        "resolution": "INTERNAL" if resolved else "EXTERNAL_OR_UNRESOLVED",
                        "target_path": reader.relative(resolved) if resolved else None,
                    })
                    if resolved:
                        internal_targets.add(resolved)
            elif isinstance(node, ast.ImportFrom):
                resolved_module = relative_module(path, node.module or "", node.level)
                # Prefer explicit submodule imports before falling back to the
                # package/module that may export the imported name as an attribute.
                candidates = [
                    f"{resolved_module}.{alias.name}"
                    for alias in node.names
                    if alias.name != "*" and resolved_module
                ]
                if resolved_module:
                    candidates.append(resolved_module)
                resolved = next((module_index[name] for name in candidates if name in module_index), None)
                imports.append({
                    "line": node.lineno, "module": "." * node.level + (node.module or ""),
                    "kind": "from_import", "resolution": "INTERNAL" if resolved else "EXTERNAL_OR_UNRESOLVED",
                    "target_path": reader.relative(resolved) if resolved else None,
                })
                if resolved:
                    internal_targets.add(resolved)
                elif node.level:
                    unresolved_local_imports.append({
                        "path": relative, "line": node.lineno,
                        "module": "." * node.level + (node.module or ""),
                    })
            elif isinstance(node, ast.Call):
                name = call_name(node.func)
                calls.append({"line": node.lineno, "call": name})
                if (
                    name in boundary_exact or name.startswith(boundary_prefixes)
                    or name in {"os.system", "os.popen", "asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell"}
                ):
                    runtime_boundaries.append({
                        "path": relative, "line": node.lineno,
                        "call": name, "risk": "RUNTIME_BOUNDARY_REQUIRES_REVIEW",
                    })

        traced_modules.append({
            "path": relative, "module": module_name(path), "sha256": digest, "depth": depth,
            "imports": sorted(imports, key=lambda x: (x["line"], x["module"])),
            "calls": sorted(calls, key=lambda x: (x["line"], x["call"])),
            "internal_import_count": len(internal_targets),
        })
        if depth >= max_depth and internal_targets:
            depth_limit_reached = True
            continue
        for target in sorted(internal_targets, key=lambda p: reader.relative(p)):
            if target not in visited:
                queue.append((target, depth + 1))

    incomplete = (
        truncated or bool(skipped) or depth_limit_reached or module_limit_reached
        or bool(unresolved_local_imports)
    )
    return {
        "entrypoint": reader.relative(entry),
        "modules": traced_modules,
        "summary": {
            "modules_traced": len(traced_modules),
            "internal_import_edges": sum(x["internal_import_count"] for x in traced_modules),
            "call_sites": sum(len(x["calls"]) for x in traced_modules),
            "runtime_boundary_count": len(runtime_boundaries),
        },
        "runtime_boundaries": runtime_boundaries,
        "unresolved_local_imports": unresolved_local_imports,
        "scan": {
            "truncated": truncated, "skipped": skipped,
            "depth_limit_reached": depth_limit_reached,
            "module_limit_reached": module_limit_reached,
            "complete": not incomplete, "read_only": True, "executed_code": False,
        },
        "note": (
            "Static Python AST import closure and call-site inventory only. "
            "Imports may be dynamic or platform-conditional; call sites are not "
            "a proven runtime call graph. External/unresolved imports are not fetched."
        ),
    }


def _snapshot_inventory(reader: WorkspaceReader, path: Path, config: RunConfig) -> dict[str, Any]:
    """Read and validate one explicit C001 inventory snapshot envelope."""
    if path.is_symlink() or not path.is_file():
        raise ConfigurationError("inventory snapshot must be a regular non-symlink file")
    try:
        if path.stat().st_size > config.max_file_bytes:
            raise ConfigurationError("inventory snapshot exceeds max_file_bytes")
        with path.open("rb") as handle:
            raw = handle.read(config.max_file_bytes + 1)
        if len(raw) > config.max_file_bytes:
            raise ConfigurationError("inventory snapshot exceeds max_file_bytes")
        payload = json.loads(raw.decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ConfigurationError(f"cannot read inventory snapshot: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("schema") != "super.repo-inventory-snapshot.v1":
        raise ConfigurationError("unsupported C006 inventory snapshot schema")
    repo_name = payload.get("repo_full_name")
    commit_sha = payload.get("commit_sha")
    inventory = payload.get("inventory")
    if not isinstance(repo_name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_name):
        raise ConfigurationError("snapshot repo_full_name is invalid")
    if not isinstance(commit_sha, str) or not re.fullmatch(r"[a-f0-9]{40}", commit_sha):
        raise ConfigurationError("snapshot commit_sha must be a full Git SHA")
    if not isinstance(inventory, dict) or not isinstance(inventory.get("files"), dict):
        raise ConfigurationError("snapshot inventory.files must be an object")
    flattened: dict[str, dict[str, Any]] = {}
    incomplete = bool(inventory.get("truncated"))
    for category, entries in inventory["files"].items():
        if not isinstance(category, str) or not isinstance(entries, list):
            raise ConfigurationError("snapshot file categories must contain arrays")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ConfigurationError("snapshot file entry must be an object")
            relative = entry.get("path")
            digest = entry.get("sha256")
            if not isinstance(relative, str) or not relative or "\\\\" in relative:
                raise ConfigurationError("snapshot contains an invalid relative path")
            candidate = Path(relative)
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ConfigurationError("snapshot contains a path traversal")
            if relative in flattened:
                raise ConfigurationError(f"snapshot contains duplicate file path: {relative}")
            if digest is not None and (
                not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
            ):
                raise ConfigurationError(f"snapshot SHA-256 is invalid for {relative}")
            if digest is None:
                incomplete = True
            flattened[relative] = {"category": category, "sha256": digest}
            if len(flattened) > config.max_files:
                incomplete = True
                break
        if len(flattened) > config.max_files:
            break
    return {
        "repo_full_name": repo_name, "commit_sha": commit_sha, "files": flattened,
        "incomplete": incomplete or len(flattened) > config.max_files,
        "file_count": len(flattened),
    }


def _compare_inventory_snapshots(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    """Compare two explicit C001 inventory exports; no Git/network access."""
    directory = reader.resolve_target(config.target_path)
    if not directory.is_dir():
        raise ConfigurationError("C006 target_path must be a directory containing base.json and head.json")
    base = _snapshot_inventory(reader, directory / "base.json", config)
    head = _snapshot_inventory(reader, directory / "head.json", config)
    if base["repo_full_name"] != head["repo_full_name"]:
        raise ConfigurationError("inventory snapshots refer to different repositories")
    if base["commit_sha"] == head["commit_sha"]:
        raise ConfigurationError("base and head commit SHAs must differ")

    before, after = base["files"], head["files"]
    base_paths, head_paths = set(before), set(after)
    added, removed = sorted(head_paths - base_paths), sorted(base_paths - head_paths)
    shared = sorted(base_paths & head_paths)
    modified = [path for path in shared if before[path]["sha256"] != after[path]["sha256"]]
    unknown = [path for path in shared if before[path]["sha256"] is None or after[path]["sha256"] is None]
    unchanged = [path for path in shared if path not in set(modified) and path not in set(unknown)]

    def change(path: str, old: dict[str, Any] | None, new: dict[str, Any] | None) -> dict[str, Any]:
        return {
            "path": path,
            "change": "ADDED" if old is None else "REMOVED" if new is None else "MODIFIED",
            "before": old, "after": new,
        }

    changes = (
        [change(path, None, after[path]) for path in added]
        + [change(path, before[path], None) for path in removed]
        + [change(path, before[path], after[path]) for path in modified]
    )
    incomplete = base["incomplete"] or head["incomplete"] or bool(unknown)
    return {
        "repository": base["repo_full_name"], "base_commit": base["commit_sha"],
        "head_commit": head["commit_sha"],
        "summary": {
            "added": len(added), "removed": len(removed), "modified": len(modified),
            "unchanged": len(unchanged), "unknown_hash": len(unknown),
            "base_file_count": base["file_count"], "head_file_count": head["file_count"],
        },
        "changes": changes, "unknown_hash_paths": unknown,
        "scan": {
            "complete": not incomplete, "read_only": True, "network_access": False,
            "truncated_base": base["incomplete"], "truncated_head": head["incomplete"],
        },
        "note": (
            "Compares two pre-exported C001 inventories by path and SHA-256 only. "
            "It does not fetch commits or inspect textual diffs; file-level change classes "
            "are not semantic behavior analysis."
        ),
    }


def _feature_history(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    """Reconstruct a timeline from one explicit, bounded history export."""
    path = reader.resolve_target(config.target_path)
    if not path.is_file() or path.is_symlink():
        raise ConfigurationError("C007 target_path must identify a regular history export file")
    try:
        if path.stat().st_size > config.max_file_bytes:
            raise ConfigurationError("feature history export exceeds max_file_bytes")
        with path.open("rb") as handle:
            raw = handle.read(config.max_file_bytes + 1)
        if len(raw) > config.max_file_bytes:
            raise ConfigurationError("feature history export exceeds max_file_bytes")
        payload = json.loads(raw.decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ConfigurationError(f"cannot read feature history export: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("schema") != "super.feature-history-export.v1":
        raise ConfigurationError("unsupported C007 feature history export schema")
    repo_name = payload.get("repo_full_name")
    feature_id = payload.get("feature_id")
    events = payload.get("events")
    if not isinstance(repo_name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_name):
        raise ConfigurationError("feature history repo_full_name is invalid")
    if not isinstance(feature_id, str) or not feature_id.strip() or len(feature_id) > 160:
        raise ConfigurationError("feature_id must contain 1..160 characters")
    if not isinstance(events, list):
        raise ConfigurationError("feature history events must be an array")

    allowed_kinds = {"commit", "pull_request", "issue", "release", "decision", "test_run"}
    timeline: list[dict[str, Any]] = []
    event_ids: set[str] = set()
    unresolved: list[dict[str, str]] = []
    truncated = len(events) > config.max_files
    for event in events[:config.max_files]:
        if not isinstance(event, dict):
            raise ConfigurationError("feature history event must be an object")
        event_id, kind, occurred_at, title = (
            event.get("event_id"), event.get("kind"), event.get("occurred_at"), event.get("title")
        )
        if not isinstance(event_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", event_id):
            raise ConfigurationError("history event_id is invalid")
        if event_id in event_ids:
            raise ConfigurationError(f"duplicate feature history event_id: {event_id}")
        event_ids.add(event_id)
        if kind not in allowed_kinds:
            raise ConfigurationError(f"unsupported feature history event kind: {kind!r}")
        if not isinstance(occurred_at, str):
            raise ConfigurationError("history occurred_at must be an ISO timestamp")
        try:
            parsed = datetime.fromisoformat(occurred_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ConfigurationError("history occurred_at must be an ISO timestamp") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ConfigurationError("history occurred_at must include a timezone")
        if not isinstance(title, str) or not title.strip() or len(title) > 1000:
            raise ConfigurationError("history event title must contain 1..1000 characters")
        url = event.get("url")
        if url is not None and (
            not isinstance(url, str) or not url.startswith(("https://", "http://")) or len(url) > 2048
        ):
            raise ConfigurationError("history event URL must be an HTTP(S) URL")
        source_sha = event.get("source_sha")
        if source_sha is not None and (
            not isinstance(source_sha, str) or not re.fullmatch(r"[a-f0-9]{40}", source_sha)
        ):
            raise ConfigurationError("history source_sha must be a full Git SHA")
        refs = event.get("references", [])
        if not isinstance(refs, list) or any(
            not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", ref)
            for ref in refs
        ):
            raise ConfigurationError("history references must be stable event IDs")
        timeline.append({
            "event_id": event_id, "kind": kind, "occurred_at": parsed.isoformat(),
            "title": title.strip(), "url": url, "source_sha": source_sha,
            "references": refs,
        })

    known_ids = {item["event_id"] for item in timeline}
    for item in timeline:
        for ref in item["references"]:
            if ref not in known_ids:
                unresolved.append({"event_id": item["event_id"], "reference": ref})

    timeline.sort(key=lambda item: (item["occurred_at"], item["event_id"]))
    incomplete = truncated or bool(unresolved)
    return {
        "repository": repo_name, "feature_id": feature_id,
        "source_sha256": _sha256(raw), "timeline": timeline,
        "summary": {
            "events_in_export": len(events), "events_returned": len(timeline),
            "unresolved_references": len(unresolved), "truncated": truncated,
        },
        "unresolved_references": unresolved,
        "scan": {
            "complete": not incomplete, "read_only": True, "network_access": False,
            "source_authentication": "NOT_VERIFIED",
        },
        "note": (
            "Timeline reconstructed only from the supplied export. No GitHub/API fetch, "
            "repository verification, event-signature validation or causal interpretation occurs."
        ),
    }


def _duplicate_implementations(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    """Find exact normalized Python AST duplicates and same-name collisions."""
    base = reader.resolve_target(config.target_path)
    paths, truncated = reader.files(base)
    exact: dict[str, list[dict[str, Any]]] = {}
    names: dict[tuple[str, str], list[dict[str, Any]]] = {}
    skipped: list[dict[str, str]] = []
    scanned_files = 0
    definition_count = 0
    result_limit_reached = False
    max_definitions = 10_000

    for path in paths:
        if path.suffix.lower() not in {".py", ".pyi"}:
            continue
        category = _classify(path, reader.relative(path))
        if category not in {"source", "tests"}:
            continue
        relative = reader.relative(path)
        scanned_files += 1
        try:
            if path.is_symlink() or path.stat().st_size > config.max_file_bytes:
                skipped.append({"path": relative, "reason": "symlink or file exceeds size limit"})
                continue
            with path.open("rb") as handle:
                raw = handle.read(config.max_file_bytes + 1)
            if len(raw) > config.max_file_bytes:
                skipped.append({"path": relative, "reason": "file grew beyond size limit"})
                continue
            source = raw.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            skipped.append({"path": relative, "reason": "unreadable or non-UTF-8"})
            continue
        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError as exc:
            skipped.append({"path": relative, "reason": f"syntax error at line {exc.lineno or 0}"})
            continue
        file_sha = _sha256(raw)

        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            definition_count += 1
            if definition_count > max_definitions:
                result_limit_reached = True
                break
            kind = "class" if isinstance(node, ast.ClassDef) else "async_function" if isinstance(node, ast.AsyncFunctionDef) else "function"
            original_name = node.name
            normalized = copy.deepcopy(node)
            normalized.name = "__SYMBOL__"
            normalized_hash = _sha256(
                ast.dump(normalized, annotate_fields=True, include_attributes=False).encode("utf-8")
            )
            location = {
                "path": relative, "line": node.lineno, "symbol": original_name,
                "kind": kind, "file_sha256": file_sha, "normalized_ast_sha256": normalized_hash,
            }
            exact.setdefault(normalized_hash, []).append(location)
            names.setdefault((kind, original_name), []).append(location)
        if result_limit_reached:
            break

    duplicate_groups = [
        {"normalized_ast_sha256": digest, "definitions": sorted(items, key=lambda x: (x["path"], x["line"]))}
        for digest, items in sorted(exact.items())
        if len(items) > 1
    ]
    name_collisions = []
    for (kind, symbol), items in sorted(names.items()):
        hashes = {item["normalized_ast_sha256"] for item in items}
        paths_for_name = {item["path"] for item in items}
        if len(paths_for_name) > 1 and len(hashes) > 1:
            name_collisions.append({
                "kind": kind, "symbol": symbol,
                "definitions": sorted(items, key=lambda x: (x["path"], x["line"])),
            })

    incomplete = truncated or bool(skipped) or result_limit_reached
    return {
        "target_path": config.target_path,
        "summary": {
            "scanned_files": scanned_files, "definitions": min(definition_count, max_definitions),
            "exact_duplicate_groups": len(duplicate_groups),
            "duplicate_definitions": sum(len(group["definitions"]) for group in duplicate_groups),
            "same_name_collisions": len(name_collisions),
        },
        "duplicate_groups": duplicate_groups,
        "name_collisions": name_collisions,
        "scan": {
            "truncated": truncated, "skipped": skipped,
            "result_limit_reached": result_limit_reached,
            "complete": not incomplete, "read_only": True, "auto_canonical_owner": False,
        },
        "note": (
            "Exact normalized Python AST shape is a duplicate candidate, not proof of equivalent "
            "runtime behavior. Same-name collisions may be intentional. No canonical owner is "
            "selected automatically; humans must review paths, context and callers."
        ),
    }


def _python_dependency_map(reader: WorkspaceReader, config: RunConfig) -> dict[str, Any]:
    """Build a bounded static Python import graph for the selected path subtree."""
    base = reader.resolve_target(config.target_path)
    paths, truncated = reader.files(base)
    python_paths = [p for p in paths if p.suffix.lower() in {".py", ".pyi"}]
    module_index: dict[str, Path] = {}
    for path in python_paths:
        parts = list(Path(reader.relative(path)).with_suffix("").parts)
        if parts and parts[-1] == "__init__":
            parts.pop()
        if parts:
            module_index[".".join(parts)] = path

    def module_name(path: Path) -> str:
        parts = list(Path(reader.relative(path)).with_suffix("").parts)
        if parts and parts[-1] == "__init__":
            parts.pop()
        return ".".join(parts)

    def relative_module(path: Path, module: str, level: int) -> str:
        if level <= 0:
            return module
        package = module_name(path).split(".") if module_name(path) else []
        if path.name != "__init__.py" and package:
            package = package[:-1]
        keep = max(0, len(package) - level + 1)
        return ".".join(package[:keep] + (module.split(".") if module else []))

    nodes: dict[str, dict[str, Any]] = {}
    adjacency: dict[str, set[str]] = {}
    external_imports: list[dict[str, Any]] = []
    unresolved_relative: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    for path in python_paths:
        relative = reader.relative(path)
        try:
            if path.is_symlink() or path.stat().st_size > config.max_file_bytes:
                skipped.append({"path": relative, "reason": "symlink or file exceeds size limit"})
                continue
            with path.open("rb") as handle:
                raw = handle.read(config.max_file_bytes + 1)
            if len(raw) > config.max_file_bytes:
                skipped.append({"path": relative, "reason": "file grew beyond size limit"})
                continue
            source = raw.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            skipped.append({"path": relative, "reason": "unreadable or non-UTF-8"})
            continue
        try:
            tree = ast.parse(source, filename=relative)
        except SyntaxError as exc:
            skipped.append({"path": relative, "reason": f"syntax error at line {exc.lineno or 0}"})
            continue

        name = module_name(path)
        digest = _sha256(raw)
        nodes[relative] = {"path": relative, "module": name, "sha256": digest}
        adjacency.setdefault(relative, set())
        for node in ast.walk(tree):
            candidates: list[str] = []
            module_text = ""
            is_relative = False
            line = getattr(node, "lineno", 1)
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_text = alias.name
                    candidates = [module_text]
                    target = next((module_index[item] for item in candidates if item in module_index), None)
                    if target is not None:
                        adjacency[relative].add(reader.relative(target))
                    else:
                        external_imports.append({"path": relative, "line": line, "module": module_text})
            elif isinstance(node, ast.ImportFrom):
                module_text = "." * node.level + (node.module or "")
                is_relative = node.level > 0
                resolved_module = relative_module(path, node.module or "", node.level)
                # Prefer a matching submodule for forms such as
                # "from package import child". Resolving the package itself
                # first hides the dependency edge when child is a local module.
                child_modules = [
                    f"{resolved_module}.{alias.name}"
                    for alias in node.names
                    if alias.name != "*" and resolved_module
                ]
                candidates = child_modules + ([resolved_module] if resolved_module else [])
                target = next((module_index[item] for item in candidates if item in module_index), None)
                if target is not None:
                    adjacency[relative].add(reader.relative(target))
                elif is_relative:
                    unresolved_relative.append({"path": relative, "line": line, "module": module_text})
                else:
                    external_imports.append({"path": relative, "line": line, "module": module_text})

    # Kosaraju SCC: iterative traversal avoids recursion limits on large trees.
    graph = {node: {target for target in targets if target in nodes} for node, targets in adjacency.items()}
    reverse: dict[str, set[str]] = {node: set() for node in graph}
    for node, targets in graph.items():
        for target in targets:
            reverse.setdefault(target, set()).add(node)
    seen: set[str] = set()
    order: list[str] = []
    for start in sorted(graph):
        if start in seen:
            continue
        stack: list[tuple[str, bool]] = [(start, False)]
        while stack:
            node, expanded = stack.pop()
            if expanded:
                order.append(node)
                continue
            if node in seen:
                continue
            seen.add(node)
            stack.append((node, True))
            for neighbor in sorted(graph.get(node, ()), reverse=True):
                if neighbor not in seen:
                    stack.append((neighbor, False))
    assigned: set[str] = set()
    cycles: list[list[str]] = []
    for start in reversed(order):
        if start in assigned:
            continue
        component: list[str] = []
        stack = [start]
        assigned.add(start)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbor in sorted(reverse.get(node, ()), reverse=True):
                if neighbor not in assigned:
                    assigned.add(neighbor)
                    stack.append(neighbor)
        if len(component) > 1 or (component and component[0] in graph.get(component[0], set())):
            cycles.append(sorted(component))

    edges = [
        {"from": node, "to": target}
        for node in sorted(graph) for target in sorted(graph[node])
    ]
    incomplete = truncated or bool(skipped) or bool(unresolved_relative) or len(nodes) < len(python_paths)
    return {
        "target_path": config.target_path,
        "nodes": [nodes[key] for key in sorted(nodes)],
        "edges": edges,
        "external_imports": sorted(external_imports, key=lambda x: (x["path"], x["line"], x["module"])),
        "unresolved_relative_imports": unresolved_relative,
        "cycles": cycles,
        "summary": {
            "python_modules": len(nodes), "internal_edges": len(edges),
            "external_imports": len(external_imports), "cycle_groups": len(cycles),
        },
        "scan": {
            "truncated": truncated, "skipped": skipped,
            "complete": not incomplete, "read_only": True, "network_access": False,
        },
        "note": (
            "Static Python import map limited to the selected path subtree. "
            "Dynamic imports, plugin loading and runtime dependency injection may be missed. "
            "For from-package imports, a matching local child module is preferred over a package-level symbol. "
            "External imports are labels only and are never fetched or installed."
        ),
    }


HANDLERS: dict[str, Callable[[WorkspaceReader, RunConfig], dict[str, Any]]] = {
    "C001": _repository_map,
    "C003": _entrypoint_trace,
    "C006": _compare_inventory_snapshots,
    "C007": _feature_history,
    "C008": _duplicate_implementations,
    "C009": _python_dependency_map,
    "C002": _instruction_documents,
    "C004": _symbol_provenance,
    "C005": _symbol_impact,
}


class CapabilityRunner:
    """Executes only the allowlisted offline/read-only capability subset."""

    def run(self, config: RunConfig) -> RunReceipt:
        started = datetime.now(timezone.utc)
        output = HANDLERS[config.capability_id](
            WorkspaceReader(config.workspace, config.max_files, config.max_file_bytes),
            config,
        )
        finished = datetime.now(timezone.utc)
        serialized = json.dumps(output, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        artifact = ArtifactReceipt(
            artifact_id=f"artifact_{uuid.uuid4().hex}",
            media_type="application/json",
            sha256=_sha256(serialized),
            byte_length=len(serialized),
        )
        incomplete = bool(output.get("truncated")) or bool(output.get("skipped")) or bool(
            output.get("skipped_unreadable_or_large_files")
            or output.get("match_limit_reached")
            or output.get("scan", {}).get("skipped")
            or output.get("scan", {}).get("complete") is False
            or output.get("scan", {}).get("truncated")
            or output.get("scan", {}).get("skipped_file_count")
            or output.get("scan", {}).get("match_limit_reached")
            or output.get("scan", {}).get("per_file_match_limit_reached")
            or output.get("scan", {}).get("file_result_limit_reached")
        )
        return RunReceipt(
            run_id=f"run_{uuid.uuid4().hex}",
            capability_id=config.capability_id,
            status=RunStatus.NEEDS_REVIEW if incomplete else RunStatus.PASS,
            started_at=started.isoformat(),
            finished_at=finished.isoformat(),
            output=output,
            artifact=artifact,
            resources={"network_calls": 0, "subprocesses": 0, "gpu_seconds": 0, "workspace_writes": 0},
            limitations=(
                "Read-only local execution only.",
                "No network, shell, subprocess, GPU, provider or external side effect.",
                "A PASS means the deterministic inspection completed, not that a downstream code change is approved.",
            ),
        )
