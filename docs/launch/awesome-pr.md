# awesome 清单收录计划与 PR 文案

## 第一步：选清单，按门槛排序

不要一次性全投。按以下顺序，每投一个观察 7 天：

1. **awesome-claude-code**（Claude Code 用户聚集地，受众最准）
2. **awesome-ai-agents**（体量大，但要求条目有明确定位）
3. **awesome-claude-skills** / awesome 类 skill 清单（如有活跃版本）
4. **awesome-context-engineering** 类清单（主题高度匹配，先搜再投）

投之前先做三件事，缺一个都可能被拒：

- 有 Release（已完成：tag v0.1.0，需在 GitHub 网页上点 "Draft a new release" 生成正式 Release 页）
- README 首屏有截图（已完成）
- 仓库地址、协议、运行命令齐全（已完成）

## 第二步：PR 文案模板

标题：`Add memory-governance — an auditor for file-based AI memory systems`

正文：

Hi, thanks for maintaining this list.

I'd like to add **memory-governance** under the Memory / Context section:

- **Repo**: https://github.com/figi01011/memory-governance
- **What it is**: a file-based memory governance skill for AI coding assistants, with an executable auditor (`memory_audit.py`) that reports seven metrics — handover first-read bytes, board headroom before the hard cap, single-file peak, subdirectory orphans, `§N` reference reachability, stale conventions in entry docs, and local/repo mirror drift. Exit codes 0/1/2, CI-ready.
- **Zero dependencies**: pure Python stdlib, Python 3.8+.
- **Runnable fixtures**: two projects ship with the repo, one deliberately broken (exits 1), one governed (exits 0) — so reviewers can verify the claim in two commands without touching their own project.
- **License**: MIT
- **Screenshot**: https://raw.githubusercontent.com/figi01011/memory-governance/main/assets/audit-fail.png

Happy to move it to a different section, or to adjust the entry wording to match this list's format. Let me know what fits.

## 第三步：提交流程

1. fork 目标清单仓库
2. 按该清单条目格式（多数是一行 `- [项目名](链接) — 一句话说明`）插入到合适分区
3. 开 PR，标题与正文用上面的模板
4. 如果 14 天没有响应，先在该清单的 issue 区礼貌提醒一次，不要重复开 PR

## 第四步：投稿后的验证

用 GitHub 的 Insights → Traffic 看 Referrer，哪个渠道真带来流量就把资源压到哪个。
