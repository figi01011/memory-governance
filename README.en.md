# memory-governance

[![audit](https://github.com/figi01011/memory-governance/actions/workflows/audit.yml/badge.svg)](https://github.com/figi01011/memory-governance/actions/workflows/audit.yml)
[![python](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/downloads/)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[中文](README.md) · **English**

> A file-based memory governance skill for AI coding assistants. Turns "memory piles up and gets messier, every handover reads more" into a process you can measure, verify, and reproduce.

Does your AI assistant behave like this: it reads a pile of `MEMORY.md` files and logs at the start of every session, burns 40KB of context, and still cannot find the decision you made last week? Logs grow without bound, `MEMORY.md` is about to hit its cap, the same fact lives in three files and drifts in two of them.

This is not "not remembering enough". **The information is stored at the wrong layer.** That is what this skill fixes.

![Audit output against a project that has not been governed](assets/audit-fail.png)

## What problem it solves

| Symptom | Root cause | What this skill does |
|---|---|---|
| `MEMORY.md` approaches its hard cap | Lookup facts were stuffed into the always-injected board | Board-ification: keep only red lines and pointers, push facts down to `PROJECT-FACTS.md` |
| Troubleshooting doc is 40KB, one read fills the context | A single file with no topic layering | Split into an index page + topic files, **section numbers unchanged** so existing `§N` references keep working |
| Logs duplicate the changelog, handovers re-read the same details | No single source of truth | Version details live in `CHANGELOG.md`; logs keep only a timeline and pointers |
| Different tools report different capacity verdicts | Thresholds defined in several places | Designate one acceptance command, mark the rest as "reference only" |
| Six entry docs (AGENTS/CLAUDE/README/cursor…) each say something different | Structure changed, entries not synced | The auditor batch-checks rule numbering and stale conventions |
| Memory in an `automations/` subdirectory is invisible to other AIs | The sync script only globs top-level `*.md` | The auditor reports orphans and rescues shareable facts |

## Core judgement

**Move information from the hot path to the cold path instead of deleting it.**

Splitting reduces *how much one read costs* and *the single-file peak*. It does **not** reduce total size — total size is absorbed by rolling the logs. The skill states this boundary explicitly rather than promising more than it delivers.

## Two scripts, both zero-dependency pure stdlib

### `scripts/memory_audit.py` — one-shot health check

```bash
python scripts/memory_audit.py --path /path/to/project
```

```
============================================================
记忆审计：/path/to/project/.workbuddy/memory
------------------------------------------------------------
文件数 11  总量 63.6KB  峰值 TROUBLE-BACKEND.md 8.0KB
MEMORY.md 4.3KB  余量 3837 B
首读 22.3KB  AI-RULES.md 13390B + MEMORY.md 4355B + 2026-12-12.md 5048B
      warn ≥28.0KB / error ≥32.0KB
节号 定义 20 / 引用 25 / 不可达 0
子目录孤儿 0  旧约定命中 0
镜像一致：True
  [warn] total 63.6KB >= 20.0KB (soft,滚动日志消化)
============================================================
PASS
```

Seven metrics, all produced automatically:

| Metric | Meaning |
|---|---|
| `first_read_bytes` | **Handover cost** (rules doc + board + latest log). Decays as logs are rolled. Has warn/error thresholds. |
| `memory_md_headroom_bytes` | How much room the board has left before the hard cap |
| `peak_bytes` | Largest single file — will one read blow up the context? |
| `orphan_files` | Memory in subdirectories the sync script never reaches |
| `sections_unreachable` | Broken `§N` references |
| `stale_hits` | Old conventions still living in entry docs |
| `mirror` | Whether the local source of truth matches the repo mirror |

Supports `--json`, `--baseline` / `--baseline-save` for before/after comparison. Exit codes `0` pass / `1` blocking issue / `2` path error — drop it straight into CI.

### `scripts/atomic_replace.py` — assertion-based atomic replacement

Write a multi-file edit as a rules file. **All assertions must match before anything is written.** If one fails, the run aborts and no file changes.

```bash
python scripts/atomic_replace.py rules.json --root /path/to/project --dry-run
```

This avoids two real failures: multiple edits to the same file on Windows must be serialized, and Markdown backticks inside shell double quotes get eaten as command substitution.

## Configuration: set once, then just pass `--path`

Drop `.memory-audit.json` in the project root:

```json
{
  "skip_logs": true,
  "ignore_sections": ["21"],
  "allow_orphan": ["automations/"],
  "stale_patterns": ["读完\\s*`memory/`"],
  "max_first_read_warn_kb": 28.0,
  "max_first_read_error_kb": 32.0
}
```

CLI flags take precedence. Three common false positives are handled by **explicit exemption**, not by loosening thresholds to hide them — exemptions are recorded in `exempted_orphans`, never silently skipped.

## The seven-step process

1. **Inventory** — measure before you judge; record four baselines
2. **Rescue orphans** — write into the source of truth and grep-verify *first*, compress the original *second* (reversed order loses data permanently)
3. **Relocate and split** — version details to `CHANGELOG`; board-ify; split troubleshooting by topic, section numbers unchanged
4. **Unify verdicts** — read the source to confirm real thresholds, designate one acceptance command
5. **Atomic repair** — assert, then write atomically
6. **Verify and lock in** — report real numbers, write the convention into the entry docs
7. **Rolling distillation** — a 30-day window plus a gate checklist, so no one can claim "integration complete" after reading only the latest file

Full criteria and commands: [`references/workflow.md`](references/workflow.md).

## Real results (four governance rounds on the same project)

| Metric | Before | After | Change |
|---|---|---|---|
| Handover first read | 37,901 B | 22,543 B | **-40.5%** |
| `MEMORY.md` | 8,091 B | 4,355 B | **-46.2%** |
| Hard-cap headroom | 101 B | 3,837 B | Risk eliminated |
| Single-file peak | 41,024 B | 8,105 B | **-80.2%** |
| Stale conventions | 5 | 0 | Eliminated |
| Capacity acceptance commands | 3 | 1 | Ambiguity removed |

> These numbers come from four rounds on a real project. The full case, including five traps and their fixes, is in [`references/campuscare-case.md`](references/campuscare-case.md). **Honest boundary**: total size usually grows slightly after governance (index pages and file headers cost bytes). This project does not claim a total-size reduction.

## Install

**Requirements**: Python 3.8+ (both scripts are pure stdlib, no third-party dependencies; syntax verified on 3.8, developed on 3.14).

As a user-level skill for Claude Code / WorkBuddy / any assistant that supports `SKILL.md`:

```bash
git clone git@github.com:figi01011/memory-governance.git \
  ~/.workbuddy/skills/memory-governance
```

Or just copy the directory into `~/.workbuddy/skills/`. No hardcoded paths — it works on any machine.

**Verify the install** (run from your project root, one line):

```bash
python ~/.workbuddy/skills/memory-governance/scripts/memory_audit.py --path .
```

Seeing `PASS` or `FAIL` plus a metric table means it installed correctly. `FAIL` does not mean the install is broken — it means your memory system has real problems worth fixing (board over cap, broken section refs, subdirectory orphans). That is exactly what this skill is for.

![Audit output against a project that has been governed](assets/audit-pass.png)

### Try it without touching your own project

Two runnable fixtures ship with the repo:

```bash
git clone https://github.com/figi01011/memory-governance.git
cd memory-governance

# a project that has not been governed — expect FAIL, exit code 1
python scripts/memory_audit.py --path examples/messy-project

# the same project after governance — expect PASS, exit code 0
python scripts/memory_audit.py --path examples/demo-project
```

Both fixtures are deliberately small but contain every class of defect the auditor detects: board over the hard cap, single-file peak over the soft cap, an unreachable `§N` reference, a stale convention, an orphaned file under `automations/`, and mirror drift.

**Directory structure**:

```
memory-governance/
├── SKILL.md                    # Skill description and the seven-step workflow
├── scripts/
│   ├── memory_audit.py         # Seven-metric audit, exit codes 0/1/2
│   └── atomic_replace.py       # Assertion-based atomic replacement
├── references/
│   ├── workflow.md             # Process detail and rollback
│   └── campuscare-case.md      # A real four-round governance case
├── examples/
│   ├── messy-project/          # Deliberately broken, expect FAIL
│   └── demo-project/           # Same project after governance, expect PASS
└── .memory-audit.json          # Optional: put in your project root to avoid passing flags
```

**Platform note**: on Windows, if Python times out reaching GitHub it is because the proxy is not applied — this project's practice is to call `curl` through the system proxy. The audit and replace scripts make no network calls at all, so they are unaffected.

## When it fits, when it does not

**Fits**: multi-AI projects using `MEMORY.md` + dated logs + a repo mirror; projects whose memory has started to bloat and whose handover cost keeps rising; teams that need to pin governance results down as a convention rather than a one-off cleanup.

**Does not fit**: single-session toy projects (no memory governance problem exists); anyone hoping to solve context problems with vector retrieval (that is a runtime framework concern, a different layer from this skill).

## How it compares

An honest premise first: **among "similar" projects only two are genuinely at the top** — `claude-mem` (~123k stars) and `Basic Memory` (~4.9k). Other projects sharing the name sit between 0 and 683 stars. This project is newly published with 0 stars, so the comparison below **does not compare stars, only capability dimensions**. Data snapshot 2026-12-12, all from each project's official README or repo page.

### Three technical routes — separate them before comparing

| Route | Examples | Approach | Relation to this skill |
|---|---|---|---|
| **Compression injection** | claude-mem | A second agent compresses work into observations while you work, stores them in SQLite + vectors, injects only an index next time | **Different layer**: it relies on extra model calls; this skill never touches the model, only rearranges files |
| **File structure engineering** | Basic Memory, memory-architecture, dream-rem | No model involvement, only rearranges "what stays resident vs. what is read on demand" | **Same layer**, directly comparable |
| **Prefix slimming / diagnostics** | `claude-token-optimizer`, `token-doctor` | Shrink the startup prefix, shrink noisy output, provide measuring instruments | **Complementary**: they manage the token bill, this skill manages memory structure |

### Compared with same-layer projects

| Capability | memory-governance | Basic Memory | memory-architecture | dream-rem |
|---|---|---|---|---|
| Form factor | Skill (SKILL.md + scripts) | Standalone app (MCP server) | Skill | Skill |
| Dependencies | **Zero, pure stdlib** | Python + SQLite / embedding model | Docs only | Docs only |
| Retrieval | None (grep + index pages) | Full-text + vectors + optional rerank | None (pointer index) | None (pointer index) |
| Executable auditor | **Yes — 7 metrics + exit codes** | No | No | No |
| External reference reachability check | **Yes, automatic** | No | No | No |
| Entry-doc consistency check | **Yes, automatic** | No | No | No |
| Rolling distillation gate | Yes (Step 7) | No | 14-day pruning | **Yes — originated there, borrowed here** |
| Board size constraint | By bytes (8KB) | No | 200 lines | 200 lines / 25KB |
| Measured quantitative results | **Yes — four rounds with baselines** | No token claims | No | No |

### Strengths (only where there is evidence)

1. **The only one treating "handover first-read bytes" as a first-class, automatically measurable metric.** Peers advocate "context hygiene" without numbers; claude-mem's own docs state its "90% saving" is a *single-record size ratio, not end-to-end savings*.
2. **The only file-based governance skill with an executable auditor.** Seven metrics plus exit codes `0/1/2`, wired straight into CI gates; peers are prose rules only.
3. **Section numbers survive splitting.** Over 30 external `§N` references keep working with zero edits — a constraint forced by real usage that peer docs do not have.
4. **Zero dependencies.** No vector DB, no embedding model, no Node runtime. One Python interpreter.

### Weaknesses (listed plainly)

- **No retrieval intelligence**: Basic Memory has vectors + reranking + a graph; claude-mem has semantic search. This skill relies on grep and index pages, so it is worse at "I remember discussing this but forgot where".
- **No runtime capture**: they record sessions automatically; this skill only governs the files you already have.
- **Scale and ecosystem**: 0 stars, no community, no MCP integration, no non-Chinese docs beyond this README. No design choice can compensate for that — only time and usage can.
- **Not a token-bill tool**: to see what each call costs, use a diagnostic like `token-doctor`.

### One-line positioning

**If you want a runtime that remembers everything automatically, use claude-mem. If you want your own memory files cleaned up and verifiable, use this.** They do not conflict; they can be used together.

## Design trade-offs

- **Never renumber sections**: real projects have 30+ cross-file `§N` references; renumbering risk far outweighs the benefit, so new techniques always get appended numbers
- **Never create a second changelog**: an existing `CHANGELOG` is the version authority; a second one will inevitably drift
- **Do not chase total-size targets**: soft warnings do not block; the 30-day rolling window absorbs the rest
- **Source code wins conflicts**: when docs say 20KB and the source says 640KB, fix the docs, not the source
- **Compare capability, not stars**: peer comparison cites only sourced data and lists weaknesses as they are

## Contributing

Issues and PRs are welcome, especially: audit rules for failure modes not yet covered, config presets for other ecosystems (Cursor, Copilot, Aider), and reports of false positives — please include the metric output so the rule can be tightened rather than the threshold loosened.

## License

MIT
