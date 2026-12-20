#!/usr/bin/env python3

"""Wrapper script to update Current Projects and/or Daily Random Cats in README.md."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from update_cat import update_cat
from update_projects import update_projects


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Update GitHub profile README sections."
    )
    parser.add_argument(
        "--mode",
        choices=("all", "projects", "cat"),
        default="all",
        help="Which section(s) to update (default: all).",
    )
    args = parser.parse_args()

    changed = False
    if args.mode in ("all", "projects"):
        changed = update_projects() or changed
    if args.mode in ("all", "cat"):
        changed = update_cat() or changed

    if not changed:
        print("Everything is already up to date.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
