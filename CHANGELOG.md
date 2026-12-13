# Changelog

All notable changes to this project are documented here.

## [v0.1.0] - 2026-12-13

First tagged release. Everything below is the state of the repository at this tag.

### Added

- `scripts/memory_audit.py` — seven-metric auditor: handover first-read bytes, board headroom, single-file peak, subdirectory orphans, `§N` reachability, stale conventions, local/repo mirror consistency. Supports `--json`, `--baseline` / `--baseline-save`, and a project-level `.memory-audit.json`. Exit codes `0` pass / `1` blocking issue / `2` path error.
- `scripts/atomic_replace.py` — assertion-based multi-file replacement. Every rule must match its expected occurrence count before any file is written; a single miss aborts the whole run with nothing changed. `--dry-run` supported.
- `SKILL.md` — the seven-step governance workflow (inventory → rescue orphans → relocate and split → unify verdicts → atomic repair → verify and lock in → rolling distillation).
- `references/workflow.md` — process detail, criteria, and rollback.
- `references/campuscare-case.md` — a real four-round governance case including five traps and their fixes.
- `examples/messy-project/` and `examples/demo-project/` — two runnable fixtures that form the regression suite: the first must exit `1`, the second must exit `0`. Between them they cover every class of defect the auditor detects.
- `.github/workflows/audit.yml` — CI that asserts exit codes on both fixtures, validates JSON output, round-trips baselines, and asserts atomic-replace behaviour on Python 3.8 / 3.10 / 3.12.
- `.github/ISSUE_TEMPLATE/` — bug report and feature request forms.
- `README.en.md` — English README, with a language switch on both READMEs.
- `assets/audit-fail.png`, `assets/audit-pass.png`, `assets/og-image.png` — rendered from real command output by `docs/render_screenshots.py`; the raw captures are kept alongside them as `.txt`.

### Fixed

- `memory_audit.py --baseline-save` used `Path.write_text(..., newline=...)`, which only exists on Python 3.10+. It now opens the file explicitly, so the documented Python 3.8+ support is real at runtime and not just at the syntax level.

### Known limitations

- No retrieval intelligence: this is grep plus index pages, not semantic search.
- No runtime capture: it governs memory files you already have, it does not record sessions for you.
- The `mirror` metric only compares top-level `*.md` files between the local memory directory and the repo mirror.
