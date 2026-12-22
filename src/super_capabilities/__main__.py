"""CLI for offline repo inspection and explicit local media conversions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .contracts import ConfigurationError, RunConfig
from .media import FFmpegMediaAdapter, MediaAdapterError, MediaJob, MediaOperation
from .runner import CapabilityRunner


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run an allowlisted local SUPER capability")
    parser.add_argument("--workspace", required=True, type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--capability", choices=("C001", "C002", "C003", "C004", "C005", "C006", "C007", "C008", "C009"))
    modes.add_argument("--media-operation", choices=tuple(item.value for item in MediaOperation))
    parser.add_argument("--target", default=".")
    parser.add_argument("--symbol")
    parser.add_argument("--max-files", type=int, default=1_000)
    parser.add_argument("--max-file-bytes", type=int, default=1_000_000)
    parser.add_argument("--input")
    parser.add_argument("--output")
    parser.add_argument("--start-seconds", type=float)
    parser.add_argument("--end-seconds", type=float)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--timeout-seconds", type=int, default=1800)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.capability:
            if args.input or args.output or args.start_seconds is not None or args.end_seconds is not None or args.overwrite:
                parser.error("media arguments cannot be combined with --capability")
            config = RunConfig(
                capability_id=args.capability,
                workspace=args.workspace,
                target_path=args.target,
                symbol=args.symbol,
                max_files=args.max_files,
                max_file_bytes=args.max_file_bytes,
            )
            receipt = CapabilityRunner().run(config)
            result = receipt.to_dict()
        else:
            if not args.input or not args.output:
                parser.error("--media-operation requires --input and --output")
            operation = MediaOperation(args.media_operation)
            job = MediaJob(
                workspace=args.workspace,
                input_path=args.input,
                output_path=args.output,
                operation=operation,
                start_seconds=args.start_seconds,
                end_seconds=args.end_seconds,
                overwrite=args.overwrite,
                timeout_seconds=args.timeout_seconds,
            )
            result = FFmpegMediaAdapter().run(job).to_dict()
    except (ConfigurationError, MediaAdapterError, OSError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
