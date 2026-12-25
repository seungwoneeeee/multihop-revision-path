#!/usr/bin/env python3
"""Validate submitted aggregates and regenerate their public CSV tables."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from answer_revision_analysis.canonical import (  # noqa: E402
    ValidationError,
    build_csv_tables,
    load_config,
    validate_config,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=REPOSITORY_ROOT / "configs" / "submitted_main.json",
        help="canonical JSON aggregate file",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPOSITORY_ROOT / "results",
        help="directory in which to write the five CSV files",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate only; do not rewrite CSV files",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_config(args.config)
        summary = validate_config(config)
        if not args.check:
            written = build_csv_tables(config, args.output_dir)
            summary["written"] = [str(path) for path in written]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except ValidationError as error:
        print(f"validation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
