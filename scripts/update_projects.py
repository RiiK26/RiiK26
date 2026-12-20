#!/usr/bin/env python3

"""Update README.md and dark SVG cards with the most recently pushed public GitHub repos."""

from __future__ import annotations

import html
import json
import os
import re
import sys
import textwrap
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
CARDS_DIR = ROOT / "assets" / "projects"
START_MARKER = "<!-- PROJECTS:START -->"
END_MARKER = "<!-- PROJECTS:END -->"

# GitHub Linguist colors for common languages.
LANG_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "Go": "#00ADD8",
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "PowerShell": "#012456",
    "QML": "#44a51c",
    "Java": "#b07219",
    "Kotlin": "#A97BFF",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Lua": "#000080",
    "Assembly": "#6E4C13",
    "CMake": "#DA3434",
}

DARK_THEME = {
    "bg": "#0d1117",
    "border": "#30363d",
    "title": "#58a6ff",
    "text": "#8b949e",
    "muted": "#6e7681",
    "icon": "#8b949e",
}

CARD_WIDTH = 420
CARD_HEIGHT = 128

REPO_ICON_PATH = (
    "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75"
    "h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05"
    "A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 "
    "4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 "
    "0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"
)

STAR_ICON_PATH = (
    "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279"
    "l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 "
    "0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327"
    ".668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 "
    "2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 "
    "0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 "
    "0 0 1-.564-.41L8 2.694Z"
)


def fetch_repos(username: str, token: str | None) -> list[dict]:
    url = f"https://api.github.com/users/{username}/repos?type=public&sort=pushed&per_page=30"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{username}-profile-updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API error {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Network error contacting GitHub API: {exc.reason}"
        ) from exc
    except (TimeoutError, OSError) as exc:
        raise RuntimeError(
            f"Network timeout/error reading GitHub API response: {exc}"
        ) from exc

    if not isinstance(data, list):
        raise RuntimeError(f"Unexpected GitHub API response: {data!r}")
    return data


def truncate_text(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def wrap_description(
    description: str, width: int = 56, max_lines: int = 2
) -> list[str]:
    cleaned = " ".join(description.split())
    if not cleaned:
        return []
    lines = textwrap.wrap(
        cleaned, width=width, break_long_words=True, break_on_hyphens=False
    )
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = truncate_text(lines[-1], width - 1)
    return lines


def format_pushed_date(iso_ts: str | None) -> str:
    if not iso_ts:
        return ""
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
        return dt.strftime("Updated %b %-d, %Y")
    except ValueError:
        return ""


def render_card_svg(repo: dict) -> str:
    c = DARK_THEME
    name = truncate_text(repo["name"], 38)
    desc_lines = wrap_description(repo.get("description") or "")
    language = (repo.get("language") or "").strip()
    lang_color = LANG_COLORS.get(language, "#8b949e")
    stars = int(repo.get("stargazers_count") or 0)
    updated_label = format_pushed_date(repo.get("pushed_at"))

    desc_svg_parts: list[str] = []
    if desc_lines:
        for idx, line in enumerate(desc_lines):
            y = 58 + idx * 18
            desc_svg_parts.append(
                f'  <text x="20" y="{y}" class="desc">{html.escape(line)}</text>'
            )
    else:
        desc_svg_parts.append(
            '  <text x="20" y="58" class="desc-empty">No description provided</text>'
        )

    footer_parts: list[str] = []
    cursor_x = 20.0
    if language:
        footer_parts.append(
            f'  <circle cx="{cursor_x + 5:.1f}" cy="103" r="5" fill="{lang_color}" />'
        )
        footer_parts.append(
            f'  <text x="{cursor_x + 15:.1f}" y="107" class="meta">{html.escape(language)}</text>'
        )
        cursor_x += 15 + len(language) * 6.8 + 18

    if stars > 0:
        footer_parts.append(
            f'  <g transform="translate({cursor_x:.1f}, 96) scale(0.875)">'
            f'<path fill="{c["icon"]}" d="{STAR_ICON_PATH}" /></g>'
        )
        footer_parts.append(
            f'  <text x="{cursor_x + 18:.1f}" y="107" class="meta">{stars}</text>'
        )

    if updated_label:
        footer_parts.append(
            f'  <text x="{CARD_WIDTH - 20}" y="107" text-anchor="end" class="updated">'
            f"{html.escape(updated_label)}</text>"
        )

    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
            f'viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" '
            f'aria-label="{html.escape(repo["name"])}">',
            "  <style>",
            '    text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }',
            f'    .title {{ font-size: 15px; font-weight: 600; fill: {c["title"]}; }}',
            f'    .desc {{ font-size: 12.5px; font-weight: 400; fill: {c["text"]}; }}',
            f'    .desc-empty {{ font-size: 12.5px; font-style: italic; fill: {c["muted"]}; }}',
            f'    .meta {{ font-size: 12px; font-weight: 400; fill: {c["text"]}; }}',
            f'    .updated {{ font-size: 11.5px; font-weight: 400; fill: {c["muted"]}; }}',
            "  </style>",
            f'  <rect x="0.5" y="0.5" width="{CARD_WIDTH - 1}" height="{CARD_HEIGHT - 1}" '
            f'rx="8" fill="{c["bg"]}" stroke="{c["border"]}" stroke-width="1" />',
            f'  <g transform="translate(20, 19) scale(0.95)">'
            f'<path fill="{c["icon"]}" d="{REPO_ICON_PATH}" /></g>',
            f'  <text x="41" y="32" class="title">{html.escape(name)}</text>',
            *desc_svg_parts,
            *footer_parts,
            "</svg>",
            "",
        ]
    )


def sync_cards(repos: list[dict]) -> list[str]:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    expected: set[str] = set()
    changed: list[str] = []

    for idx, repo in enumerate(repos, start=1):
        filename = f"project-{idx}.svg"
        expected.add(filename)
        path = CARDS_DIR / filename
        svg = render_card_svg(repo)
        if not path.is_file() or path.read_text(encoding="utf-8") != svg:
            path.write_text(svg, encoding="utf-8")
            changed.append(filename)

    for existing in CARDS_DIR.glob("project-*.svg"):
        if existing.name not in expected:
            existing.unlink()
            changed.append(f"deleted {existing.name}")

    return changed


def format_card_link(idx: int, repo: dict) -> str:
    url = html.escape(repo["html_url"], quote=True)
    alt = html.escape(repo["name"], quote=True)
    src = f"./assets/projects/project-{idx}.svg"
    return f'  <a href="{url}">' f'<img alt="{alt}" src="{src}" width="400" />' "</a>"


def format_projects_grid(repos: list[dict]) -> str:
    rows: list[str] = []
    for i in range(0, len(repos), 2):
        chunk = repos[i : i + 2]
        if len(chunk) == 2:
            row = (
                format_card_link(i + 1, chunk[0])
                + "\n  &nbsp;\n"
                + format_card_link(i + 2, chunk[1])
            )
        else:
            row = format_card_link(i + 1, chunk[0])
        rows.append(row)
    return '<p align="center">\n' + "\n  <br />\n".join(rows) + "\n</p>"


def select_projects(repos: list[dict], username: str, limit: int) -> list[dict]:
    owner_lower = username.lower()
    filtered = [
        repo
        for repo in repos
        if not repo.get("fork")
        and not repo.get("archived")
        and not repo.get("private")
        and repo.get("name", "").lower() != owner_lower
    ]
    filtered.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    return filtered[:limit]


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


def update_projects() -> bool:
    username = os.environ.get("GITHUB_USERNAME", "RiiK26").strip()
    token = os.environ.get("GITHUB_TOKEN") or None
    limit_raw = os.environ.get("MAX_PROJECTS", "4").strip()
    try:
        limit = int(limit_raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid MAX_PROJECTS value: {limit_raw!r}") from exc
    if limit < 1:
        raise RuntimeError("MAX_PROJECTS must be >= 1")

    if not README_PATH.is_file():
        raise RuntimeError(f"README not found at {README_PATH}")

    repos = fetch_repos(username, token)
    projects = select_projects(repos, username, limit)

    card_changes = sync_cards(projects)
    rendered = format_projects_grid(projects)

    current = README_PATH.read_text(encoding="utf-8")
    updated = replace_section(current, rendered)
    readme_changed = updated != current
    if readme_changed:
        README_PATH.write_text(updated, encoding="utf-8")

    if not readme_changed and not card_changes:
        print("Projects section is already up to date.")
        return False

    print(
        f"Updated {len(projects)} project cards "
        f"({', '.join(card_changes) or 'no SVG changes'})."
    )
    if readme_changed:
        print("Updated README.md project grid.")
    return True


def main() -> int:
    update_projects()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
