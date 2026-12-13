# X（Twitter）发布文案，三档长度

## 单条（推荐首发这条）

Your AI coding assistant reads 37KB of memory files at every handover and still can't find last week's decision?

I built memory-governance: an auditor for file-based memory systems.

7 metrics, exit codes 0/1/2, zero dependencies (pure stdlib Python):

• first-read bytes (the real handover cost)
• board headroom before the hard cap
• peak file size
• subdirectory orphans
• broken §N references
• stale conventions in entry docs
• local/repo mirror drift

Measured on 4 governance rounds of a real project:

first-read -40.5%
peak file -80.2%
stale conventions 5 → 0

Runnable fixtures included — two commands, see FAIL then PASS:

python scripts/memory_audit.py --path examples/messy-project
python scripts/memory_audit.py --path examples/demo-project

MIT. https://github.com/figi01011/memory-governance

## 短版（转发用）

An auditor for your AI assistant's memory files: 7 metrics, exit codes, zero dependencies.

first-read -40.5%, peak file -80.2% after 4 real governance rounds.

Two runnable fixtures included:
python scripts/memory_audit.py --path examples/messy-project  # FAIL
python scripts/memory_audit.py --path examples/demo-project   # PASS

https://github.com/figi01011/memory-governance

## 跟评（自己楼里补一条，提高展开率）

Honest boundary, from the README: splitting does NOT reduce total memory size. It reduces how much one read costs and the single-file peak. Total size is absorbed by rolling the logs. If a tool claims "90% less context" end-to-end, read the fine print — that number is usually a single-record ratio.
