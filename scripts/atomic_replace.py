#!/usr/bin/env python3
"""Atomic multi-file replacement with match-count assertions.

All assertions must pass before ANY file is written. Avoids the Windows
"multiple Edits on one file must be serial" limitation and the shell
backtick command-substitution trap.

Usage:
    python atomic_replace.py rules.json --root <project-root> [--dry-run]
    python atomic_replace.py --help

rules.json format (list):
    [
      {"path": "AI-RULES.md", "old": "旧文本", "new": "新文本", "count": 1},
      {"path": "memory/TROUBLESHOOTING.md", "old": "A", "new": "B"}
    ]
  - path   : relative to --root
  - count  : expected number of occurrences (default 1); 0 means "assert absent"

Exit codes:
    0 = all replacements applied (or dry-run succeeded)
    1 = assertion failed, nothing written
    2 = bad arguments / malformed rules
"""
import argparse
import json
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Atomic replacement with match assertions.")
    ap.add_argument("rules", help="Path to JSON rules file.")
    ap.add_argument("--root", required=True, help="Project root; rule paths are relative to it.")
    ap.add_argument("--dry-run", action="store_true", help="Check assertions only, do not write.")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    rf = Path(args.rules).resolve()
    if not root.is_dir():
        print(f"ERROR: root not found: {root}", file=sys.stderr)
        return 2
    if not rf.is_file():
        print(f"ERROR: rules not found: {rf}", file=sys.stderr)
        return 2
    try:
        rules = json.loads(rf.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: invalid JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(rules, list) or not rules:
        print("ERROR: rules must be a non-empty JSON list", file=sys.stderr)
        return 2

    staged = {}
    errors = []
    for i, rule in enumerate(rules, 1):
        try:
            rel, old, new = rule["path"], rule["old"], rule["new"]
            want = int(rule.get("count", 1))
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"rule #{i}: malformed ({exc})")
            continue
        p = (root / rel).resolve()
        if root not in p.parents:
            errors.append(f"rule #{i}: path escapes root: {rel}")
            continue
        if not p.is_file():
            errors.append(f"rule #{i}: file not found: {rel}")
            continue
        text = staged.get(p)
        if text is None:
            text = p.read_text(encoding="utf-8")
        got = text.count(old)
        if got != want:
            errors.append(
                f"rule #{i} [{rel}]: expected {want} occurrence(s), got {got}. old={old[:90]!r}")
            continue
        staged[p] = text.replace(old, new)

    if errors:
        print("❌ ASSERTION FAILED — nothing written:", file=sys.stderr)
        for e in errors:
            print("  " + e, file=sys.stderr)
        return 1

    for p, text in staged.items():
        before = p.stat().st_size
        print(f"  {p.relative_to(root)}: {before}B -> {len(text.encode('utf-8'))}B")
        if not args.dry_run:
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    print(("DRY-RUN OK" if args.dry_run else "✅ ATOMIC WRITE OK") + f" — {len(staged)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
