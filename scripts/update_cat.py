#!/usr/bin/env python3

"""Update the Daily Random Cats section in README.md from assets/cats/."""

from __future__ import annotations

import hashlib
import html
import random
import re
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
CATS_DIR = ROOT / "assets" / "cats"
CAT_EXTENSIONS = {".gif", ".png", ".jpg", ".jpeg", ".webp"}
CAT_IMAGE_WIDTH = 100
START_MARKER = "<!-- CAT:START -->"
END_MARKER = "<!-- CAT:END -->"


def format_daily_cat() -> str | None:
    if not CATS_DIR.is_dir():
        return None
    images = sorted(
        p
        for p in CATS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in CAT_EXTENSIONS
    )
    if not images:
        return None
    day_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    seed = int.from_bytes(hashlib.sha256(day_key.encode("utf-8")).digest()[:8], "big")
    chosen = random.Random(seed).choice(images)
    alt = html.escape(chosen.stem.replace("-", " ").replace("_", " "), quote=True)
    src = f"./assets/cats/{urllib.parse.quote(chosen.name)}"
    return f'<img src="{src}" width="{CAT_IMAGE_WIDTH}" alt="{alt}" />'


def replace_section(content: str, block: str) -> str:
    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)({re.escape(END_MARKER)})",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(
            f"Missing {START_MARKER} / {END_MARKER} markers in {README_PATH}"
        )
    return pattern.sub(
        lambda m: f"{m.group(1)}\n{block}\n{m.group(3)}", content, count=1
    )


def update_cat() -> bool:
    if not README_PATH.is_file():
        raise RuntimeError(f"README not found at {README_PATH}")

    cat_block = format_daily_cat()
    if cat_block is None:
        print("No cat images found in assets/cats/; skipping.")
        return False

    current = README_PATH.read_text(encoding="utf-8")
    updated = replace_section(current, cat_block)
    if updated == current:
        print("Daily cat section is already up to date.")
        return False

    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Updated daily cat: {cat_block}")
    return True


def main() -> int:
    update_cat()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
