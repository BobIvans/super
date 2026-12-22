"""Command-line entry point for offline capability runs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .contracts import ConfigurationError, RunConfig
from .runner import CapabilityRunner


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run an allowlisted read-only SUPER capability")
    parser.add_argument("--capability", required=True, choices=("C001", "C002", "C004"))
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--target", default=".")
    parser.add_argument("--symbol")
    parser.add_argument("--max-files", type=int, default=1_000)
    parser.add_argument("--max-file-bytes", type=int, default=1_000_000)
    args = parser.parse_args(argv)
    try:
        config = RunConfig(
            capability_id=args.capability,
            workspace=args.workspace,
            target_path=args.target,
            symbol=args.symbol,
            max_files=args.max_files,
            max_file_bytes=args.max_file_bytes,
        )
        receipt = CapabilityRunner().run(config)
    except (ConfigurationError, OSError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(receipt.to_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
