"""Create GitHub issues from the Backlog section of docs/TODO.md.

Usage:  python .github/scripts/todo_to_issues.py [--dry-run] [--file docs/TODO.md]
Needs the `gh` CLI and GH_TOKEN / GH_REPO env vars when not in dry-run mode.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ITEM = re.compile(r"^\s*-\s*\[ \]\s+(?P<title>.+?)\s*$")


def parse_backlog(text: str) -> list[tuple[str, str]]:
    """Return [(group, title)] for unchecked items under '## Backlog' (group = the ### heading)."""
    out: list[tuple[str, str]] = []
    in_backlog = False
    group = "general"
    for line in text.splitlines():
        if line.startswith("## "):
            in_backlog = "backlog" in line[3:].strip().lower()
            group = "general"
        elif in_backlog and line.startswith("### "):
            group = line[4:].strip().lower()
        elif in_backlog:
            m = ITEM.match(line)
            if m:
                out.append((group, m.group("title")))
    return out


def existing_titles() -> set[str]:
    res = subprocess.run(["gh", "issue", "list", "--state", "all", "--limit", "500", "--json", "title"],
                         capture_output=True, text=True, check=True)
    return {i["title"] for i in json.loads(res.stdout)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="docs/TODO.md")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    dry = args.dry_run or os.environ.get("DRY_RUN", "").lower() == "true"

    items = parse_backlog(Path(args.file).read_text(encoding="utf-8"))
    if not items:
        print("No unchecked backlog items found.")
        return 0
    have = set() if dry else existing_titles()
    created = 0
    for group, title in items:
        if title in have:
            print(f"skip (exists): {title}")
            continue
        if dry:
            print(f"[dry run] would create [{group}] {title}")
            continue
        body = f"From `docs/TODO.md` (backlog / {group}).\n\nTick the box in the file when this is done."
        subprocess.run(["gh", "issue", "create", "--title", title, "--body", body], check=True)
        created += 1
    print(f"Done. {created} issue(s) created.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
