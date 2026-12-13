#!/usr/bin/env python3
"""Memory governance auditor. Zero hardcoded project paths.

Usage:
    python memory_audit.py --path <project-root> [--json]
    python memory_audit.py --path <project-root> --baseline-save baseline.json
    python memory_audit.py --path <project-root> --baseline baseline.json

Configuration:
    Reads <project-root>/.memory-audit.json if present. Keys:
      skip_logs, ignore_sections, allow_orphan, stale_patterns,
      entry_docs, first_read_rules_doc,
      max_memory_kb, max_total_kb, max_file_kb,
      max_first_read_warn_kb, max_first_read_error_kb
    Explicit CLI flags override config values. Unknown keys are ignored.

Exit codes:
    0 = no blocking issue (soft warnings allowed)
    1 = blocking issue found
    2 = path error
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SECTION_DEF = re.compile(r"^#{2,4}\s+(\d+(?:\.\d+)*)\.\s", re.M)
SECTION_REF = re.compile(r"§\s*(\d+(?:\.\d+)*)")
LOG_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")

DEFAULTS = {
    "entry_docs": "AI-RULES.md,AGENTS.md,CLAUDE.md,README.md,.cursorrules,.github/copilot-instructions.md",
    "first_read_rules_doc": "AI-RULES.md",
    "skip_logs": False,
    "ignore_sections": [],
    "allow_orphan": [],
    "stale_patterns": [],
    "max_memory_kb": 8.0,
    "max_total_kb": 20.0,
    "max_file_kb": 10.0,
    "max_first_read_warn_kb": 28.0,
    "max_first_read_error_kb": 32.0,
}
LIST_KEYS = {"ignore_sections", "allow_orphan", "stale_patterns"}
NUM_KEYS = {k for k, v in DEFAULTS.items() if isinstance(v, float)}


def sha(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def load_config(root: Path, config_arg: str) -> dict:
    """Load project config, keeping only known keys with correct types."""
    cfg = dict(DEFAULTS)
    p = Path(config_arg)
    if not p.is_absolute():
        p = root / p
    if not p.is_file():
        return cfg
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"WARN: cannot parse config {p}: {exc}", file=sys.stderr)
        return cfg
    if not isinstance(raw, dict):
        print(f"WARN: config must be a JSON object: {p}", file=sys.stderr)
        return cfg
    for key, value in raw.items():
        if key not in cfg:
            continue
        if key in LIST_KEYS and isinstance(value, list):
            cfg[key] = [str(v) for v in value]
        elif key in NUM_KEYS and isinstance(value, (int, float)):
            cfg[key] = float(value)
        elif isinstance(value, bool) and isinstance(cfg[key], bool):
            cfg[key] = value
        elif isinstance(value, str) and isinstance(cfg[key], str):
            cfg[key] = value
    return cfg


def collect(directory: Path):
    """Return (top_level_files, orphan_files_in_subdirs)."""
    if not directory.is_dir():
        return [], []
    top = sorted(directory.glob("*.md"), key=lambda p: p.name)
    all_md = sorted(directory.rglob("*.md"), key=lambda p: str(p))
    orphans = [p for p in all_md if p.parent != directory]
    return top, orphans


def section_analysis(files):
    defined, referenced = set(), set()
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        defined.update(SECTION_DEF.findall(text))
        referenced.update(SECTION_REF.findall(text))
    unreachable = []
    for ref in sorted(referenced):
        parts = ref.split(".")
        candidates = [".".join(parts[:i]) for i in range(len(parts), 0, -1)]
        if not any(c in defined for c in candidates):
            unreachable.append(ref)
    return sorted(defined), sorted(referenced), unreachable


def mirror_check(local_dir: Path, repo_dir: Path):
    if not repo_dir.is_dir():
        return {"available": False, "consistent": None, "diff": []}
    local_top, _ = collect(local_dir)
    repo_top, _ = collect(repo_dir)
    lmap = {p.name: sha(p) for p in local_top}
    rmap = {p.name: sha(p) for p in repo_top}
    diff = [name for name in sorted(set(lmap) | set(rmap)) if lmap.get(name) != rmap.get(name)]
    return {"available": True, "consistent": not diff, "diff": diff}


def first_read_analysis(root: Path, mem: Path, entry_files, rules_doc: str) -> dict:
    """Bytes a fresh AI must read: rules doc + board + most recent dated log."""
    rules = root / rules_doc
    if not rules.is_file() and entry_files:
        rules = entry_files[0]
    board = mem / "MEMORY.md"
    logs = sorted((p for p in mem.glob("*.md") if LOG_NAME.match(p.name)),
                  key=lambda p: p.name)
    log = logs[-1] if logs else None
    parts = [p for p in (rules, board, log) if p and p.is_file()]
    return {
        "bytes": sum(p.stat().st_size for p in parts),
        "parts": [{"file": p.name, "bytes": p.stat().st_size} for p in parts],
        "log_name": log.name if log else None,
    }


def num(value, suffix="KB"):
    return f"{value / 1024:.1f}{suffix}"


def main():
    ap = argparse.ArgumentParser(description="Audit a project's file-based memory system.")
    ap.add_argument("--path", required=True, help="Project root directory.")
    ap.add_argument("--config", default=".memory-audit.json",
                    help="Config file (default: <root>/.memory-audit.json).")
    ap.add_argument("--memory-dir", default=None, help="Local memory dir (default: <root>/.workbuddy/memory).")
    ap.add_argument("--repo-dir", default=None, help="Repo mirror dir (default: <root>/memory).")
    ap.add_argument("--entry-docs", default=None, help="Comma-separated entry docs to scan.")
    ap.add_argument("--first-read-rules-doc", default=None, help="Rules doc counted in first-read (default: AI-RULES.md).")
    ap.add_argument("--stale-pattern", action="append", default=[],
                    help="Regex of stale convention; repeatable. Overrides config list.")
    ap.add_argument("--skip-logs", action="store_true", default=None,
                    help="Exclude dated logs from stale-convention scan.")
    ap.add_argument("--ignore-sections", default=None,
                    help="Comma-separated section numbers to exempt from reachability.")
    ap.add_argument("--allow-orphan", action="append", default=[],
                    help="Subdir path fragment to exempt from orphan check; repeatable.")
    ap.add_argument("--max-memory-kb", type=float, default=None)
    ap.add_argument("--max-total-kb", type=float, default=None)
    ap.add_argument("--max-file-kb", type=float, default=None)
    ap.add_argument("--max-first-read-warn-kb", type=float, default=None)
    ap.add_argument("--max-first-read-error-kb", type=float, default=None)
    ap.add_argument("--json", action="store_true", help="Emit JSON only.")
    ap.add_argument("--baseline", default=None, help="Baseline JSON to compare against.")
    ap.add_argument("--baseline-save", default=None, help="Write current metrics as a baseline JSON.")
    args = ap.parse_args()

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"ERROR: project root not found: {root}", file=sys.stderr)
        return 2
    cfg = load_config(root, args.config)
    for key in ("entry_docs", "first_read_rules_doc", "ignore_sections",
                "max_memory_kb", "max_total_kb", "max_file_kb",
                "max_first_read_warn_kb", "max_first_read_error_kb"):
        value = getattr(args, key)
        if value is not None:
            cfg[key] = [s.strip() for s in str(value).split(",") if s.strip()] \
                if key == "ignore_sections" else value
    if args.skip_logs:
        cfg["skip_logs"] = True
    if args.stale_pattern:
        cfg["stale_patterns"] = args.stale_pattern
    if args.allow_orphan:
        cfg["allow_orphan"] = args.allow_orphan

    mem = Path(args.memory_dir).resolve() if args.memory_dir else root / ".workbuddy" / "memory"
    repo = Path(args.repo_dir).resolve() if args.repo_dir else root / "memory"
    if not mem.is_dir():
        print(f"ERROR: memory dir not found: {mem}", file=sys.stderr)
        return 2

    files, orphans = collect(mem)
    exempt_orphans = [p for p in orphans if any(
        frag.replace("\\", "/") in str(p.relative_to(mem)).replace("\\", "/")
        for frag in cfg["allow_orphan"])]
    orphans = [p for p in orphans if p not in exempt_orphans]
    entry_files = [root / n.strip() for n in cfg["entry_docs"].split(",") if n.strip()]
    entry_files = [p for p in entry_files if p.is_file()]
    audit_files = files + entry_files

    sizes = {p.name: p.stat().st_size for p in files}
    total = sum(sizes.values())
    peak_name, peak = max(sizes.items(), key=lambda kv: kv[1]) if sizes else ("-", 0)
    memmd = sizes.get("MEMORY.md", 0)
    first_read = first_read_analysis(root, mem, entry_files, cfg["first_read_rules_doc"])

    defined, referenced, unreachable = section_analysis(audit_files)
    ignored_sections = {s.strip() for s in cfg["ignore_sections"] if str(s).strip()}
    unreachable = [r for r in unreachable if r not in ignored_sections]

    stale_files = audit_files
    if cfg["skip_logs"]:
        stale_files = [p for p in audit_files
                       if not LOG_NAME.match(p.name) and p.name != "2026-sync-log.md"]
    stale_hits = []
    for pattern in cfg["stale_patterns"]:
        rx = re.compile(pattern)
        for p in stale_files:
            for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if rx.search(line):
                    stale_hits.append(f"{p.name}:{i}: {line.strip()[:110]}")

    errors, warnings = [], []
    if memmd >= cfg["max_memory_kb"] * 1024:
        errors.append(f"MEMORY.md {num(memmd)} >= {cfg['max_memory_kb']}KB (hard cap)")
    if peak >= cfg["max_file_kb"] * 1024:
        warnings.append(f"peak file {peak_name} {num(peak)} >= {cfg['max_file_kb']}KB")
    if total >= cfg["max_total_kb"] * 1024:
        warnings.append(f"total {num(total)} >= {cfg['max_total_kb']}KB (soft,滚动日志消化)")
    if first_read["bytes"] >= cfg["max_first_read_error_kb"] * 1024:
        errors.append(f"first-read {num(first_read['bytes'])} >= {cfg['max_first_read_error_kb']}KB (regression)")
    elif first_read["bytes"] >= cfg["max_first_read_warn_kb"] * 1024:
        warnings.append(f"first-read {num(first_read['bytes'])} >= {cfg['max_first_read_warn_kb']}KB (soft,check additions)")
    if orphans:
        errors.append(f"{len(orphans)} orphan file(s) in subdirectories (sync script glob('*.md') misses them)")
    if unreachable:
        errors.append(f"unreachable section refs: {', '.join(unreachable)}")
    if stale_hits:
        errors.append(f"{len(stale_hits)} stale convention hit(s)")
    mirror = mirror_check(mem, repo)
    if mirror["available"] and not mirror["consistent"]:
        errors.append(f"local/repo mirror drift: {', '.join(mirror['diff'])}")

    metrics = {
        "memory_dir": str(mem),
        "file_count": len(files),
        "total_bytes": total,
        "peak_name": peak_name,
        "peak_bytes": peak,
        "memory_md_bytes": memmd,
        "memory_md_headroom_bytes": int(cfg["max_memory_kb"] * 1024) - memmd,
        "first_read_bytes": first_read["bytes"],
        "first_read_parts": first_read["parts"],
        "first_read_log": first_read["log_name"],
        "first_read_warn_kb": cfg["max_first_read_warn_kb"],
        "first_read_error_kb": cfg["max_first_read_error_kb"],
        "orphan_files": [str(p.relative_to(mem)) for p in orphans],
        "exempted_orphans": [str(p.relative_to(mem)) for p in exempt_orphans],
        "sections_defined_count": len(defined),
        "sections_referenced_count": len(referenced),
        "sections_unreachable": unreachable,
        "stale_hits": stale_hits,
        "mirror": mirror,
        "errors": errors,
        "warnings": warnings,
        "ok": not errors,
    }

    if args.baseline:
        b = Path(args.baseline)
        if b.is_file():
            old = json.loads(b.read_text(encoding="utf-8"))
            metrics["delta"] = {
                "total_bytes": total - old.get("total_bytes", total),
                "peak_bytes": peak - old.get("peak_bytes", peak),
                "memory_md_bytes": memmd - old.get("memory_md_bytes", memmd),
                "first_read_bytes": first_read["bytes"] - old.get("first_read_bytes", first_read["bytes"]),
            }
        else:
            metrics["delta_error"] = f"baseline not found: {b}"

    if args.baseline_save:
        with open(args.baseline_save, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(metrics, ensure_ascii=False, indent=2))

    if args.json:
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
    else:
        print("=" * 60)
        print(f"记忆审计：{mem}")
        print("-" * 60)
        print(f"文件数 {len(files)}  总量 {num(total)}  峰值 {peak_name} {num(peak)}")
        print(f"MEMORY.md {num(memmd)}  余量 {metrics['memory_md_headroom_bytes']} B")
        parts = " + ".join(f"{p['file']} {p['bytes']}B" for p in first_read["parts"])
        print(f"首读 {num(first_read['bytes'])}  {parts}")
        print(f"      warn ≥{cfg['max_first_read_warn_kb']}KB / error ≥{cfg['max_first_read_error_kb']}KB")
        print(f"节号 定义 {len(defined)} / 引用 {len(referenced)} / 不可达 {len(unreachable)}")
        print(f"子目录孤儿 {len(orphans)}  旧约定命中 {len(stale_hits)}")
        print(f"镜像一致：{mirror['consistent'] if mirror['available'] else 'N/A'}")
        for w in warnings:
            print(f"  [warn] {w}")
        for e in errors:
            print(f"  [ERROR] {e}")
        print("=" * 60)
        print("PASS" if not errors else "FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
