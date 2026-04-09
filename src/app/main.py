"""Command-line entry point for the scheduler."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.errors import SchedulerError
from app.service import solve
from app.utils import read_json, to_pretty_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Schedule AI Agent tasks from a JSON input file.")
    parser.add_argument("--input", required=True, type=Path, help="Path to the JSON input file.")
    return parser


def run(input_path: Path) -> dict[str, object]:
    payload = read_json(input_path)
    return solve(payload)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        result = run(args.input)
    except (SchedulerError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(to_pretty_json(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
