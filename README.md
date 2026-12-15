# memory-governance

[![audit](https://github.com/figi01011/memory-governance/actions/workflows/audit.yml/badge.svg)](https://github.com/figi01011/memory-governance/actions/workflows/audit.yml)
[![python](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/downloads/)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**中文** · [English](README.en.md)

> 给 AI 编程助手用的文件式记忆治理技能。把「记忆越攒越乱、接手越读越多」变成一套能测量、能验证、能复现的流程。

你的 AI 助手是不是这样：每次接手先读一堆 `MEMORY.md` 和日志，读了 40KB，还是找不到上次那个决策；日志越写越长，`MEMORY.md` 快撑爆上限；同一个问题在三份文件里重复，改了一处另两处漂移。

这不是「记得不够多」，而是**信息放错了层**。这个 skill 就是治这个的。

![治理前：审计器抓出看板超限、节号断链、孤儿文件、镜像漂移](assets/audit-fail.png)

## 它解决什么

| 症状 | 根因 | 本 skill 的做法 |
|---|---|---|
| `MEMORY.md` 逼近上限，随时可能被硬拦 | 把查表事实塞进了每次必读的看板 | 看板化：只留红线与指针，事实下沉 `PROJECT-FACTS.md` |
| 排障手册 40KB，一次读取就撑满上下文 | 单文件没有按主题分层 | 拆索引页 + 主题文件，**节号不变**，旧引用零修改生效 |
| 日志与版本日志重复，接手反复读同样细节 | 没有唯一权威源 | 版本细节归 `CHANGELOG.md`，日志只留时间轴与指针 |
| 多个工具报不同容量结论，不知道听谁的 | 阈值口径不统一 | 指定唯一验收命令，其余标注「仅参考」 |
| 6 份入口文档（AGENTS/CLAUDE/README…）各说一套 | 结构变了但入口没同步 | 审计器批量核对铁律编号与旧约定残留 |
| 自动化子目录里的记忆，其他 AI 继承不到 | 同步脚本只 glob 顶层 `*.md` | 审计器报孤儿 + 收编可共享事实 |

## 核心判断

**优先把信息从高频读取路径移到低频读取路径，而不是删除信息。**

拆分降低的是「一次读多少」和「单文件峰值」，**不降低总容量**——总量靠日志滚动消化。这个边界 skill 里写得很明确，不会给你虚假承诺。

## 两个脚本，都是零依赖纯标准库

### `scripts/memory_audit.py` — 一键体检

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

七项指标全部自动产出：

| 指标 | 含义 |
|---|---|
| `first_read_bytes` | **接手首读成本**（规则文件 + 看板 + 最近日志），会随日常追加衰减，设 warn/error 双阈值 |
| `memory_md_headroom_bytes` | 看板离硬拦还剩多少 |
| `peak_bytes` | 单文件峰值，一次读取会不会太大 |
| `orphan_files` | 子目录里同步不到的记忆 |
| `sections_unreachable` | `§N` 引用有没有断链 |
| `stale_hits` | 入口文档里的旧约定残留 |
| `mirror` | 本地权威源与仓库镜像是否一致 |

支持 `--json`、`--baseline` / `--baseline-save` 做治理前后对比，退出码 `0` 通过 / `1` 有阻断问题 / `2` 路径错误，可直接接 CI。

### `scripts/atomic_replace.py` — 断言式原子替换

多处文档修改写成规则文件，**全部命中断言通过才统一落盘**，任一处不命中即中止且不改任何文件。

```bash
python scripts/atomic_replace.py rules.json --root /path/to/project --dry-run
```

规避两个真实踩过的坑：Windows 上同文件多处编辑必须串行、shell 双引号里的 Markdown 反引号会被当命令替换吞掉。

## 配置文件：一次设置，日常只需 `--path`

项目根放 `.memory-audit.json`：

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

命令行参数优先于配置文件。三类常见误报用**显式豁免**处理，而不是放宽阈值掩盖——豁免在输出的 `exempted_orphans` 里留痕，不静默跳过。

## 七步流程

1. **盘点** — 先测量不凭感觉，记录四项基线
2. **抢救孤儿** — 先写进权威源并 grep 验证，再压缩原文（顺序反了会永久丢失）
3. **归位与拆分** — 版本细节进 CHANGELOG；看板化；排障按主题切文件，节号不变
4. **统一口径** — 读源码确认真实阈值，指定唯一验收命令
5. **原子修补** — 断言 + 原子落盘
6. **验证与固化** — 报出真实数字，把约定写进入口文档
7. **滚动提炼** — 30 天窗口 + Gate 清单，防止「只读最新一份就宣称整合完成」的假整合

详细判据与命令见 [`references/workflow.md`](references/workflow.md)。

## 真实效果（同一项目四轮治理实测）

| 指标 | 治理前 | 治理后 | 变化 |
|---|---|---|---|
| 接手首读 | 37,901 B | 22,543 B | **-40.5%** |
| `MEMORY.md` | 8,091 B | 4,355 B | **-46.2%** |
| 硬拦余量 | 101 B | 3,837 B | 风险归零 |
| 单文件峰值 | 41,024 B | 8,105 B | **-80.2%** |
| 旧约定残留 | 5 处 | 0 处 | 归零 |
| 容量验收口径 | 3 套 | 1 套 | 扯皮消除 |

> 这些数字来自真实项目的四轮治理，案例全过程（含踩过的 5 个坑与修法）在 [`references/campuscare-case.md`](references/campuscare-case.md)。**诚实边界**：治理后总量通常略增（索引页与文件头开销），不宣称降总量。

## 安装

**要求**：Python 3.8+（两个脚本都是纯标准库，无第三方依赖；已在 3.8 语法层面验证兼容，实际开发环境为 3.14）。

作为 Claude Code / WorkBuddy 等支持 SKILL.md 的助手的用户级技能：

```bash
git clone git@github.com:figi01011/memory-governance.git \
  ~/.workbuddy/skills/memory-governance
```

或直接把目录拷进 `~/.workbuddy/skills/`。零硬编码路径，拷到任何机器都能用。

**装完验证**（在你的项目根目录跑，只需一行）：

```bash
python ~/.workbuddy/skills/memory-governance/scripts/memory_audit.py --path .
```

看到 `PASS` 或 `FAIL` 加一张指标表即安装成功。`FAIL` 不代表装错，而是你的记忆系统确实有该修的问题（如看板超限、节号断链、子目录孤儿），正是这个 skill 要帮你发现的。

![治理后：同一项目七项指标全部合规](assets/audit-pass.png)

### 不想动自己的项目？先拿内置样例试

仓库自带两个可运行样例，直接跑就知道这工具在做什么：

```bash
git clone https://github.com/figi01011/memory-governance.git
cd memory-governance

# 治理前的项目——预期 FAIL，退出码 1
python scripts/memory_audit.py --path examples/messy-project

# 治理后的同一项目——预期 PASS，退出码 0
python scripts/memory_audit.py --path examples/demo-project
```

两个样例故意做得很小，但每一类缺陷都齐了：看板超硬拦、单文件超软上限、`§N` 断链、旧约定残留、`automations/` 下的孤儿文件、本地与镜像漂移。

**目录结构**：

```
memory-governance/
├── SKILL.md                    # 技能说明与七步工作流
├── scripts/
│   ├── memory_audit.py         # 七指标审计，退出码 0/1/2
│   └── atomic_replace.py       # 断言式原子替换
├── references/
│   ├── workflow.md             # 流程详解与风险回退
│   └── campuscare-case.md      # 真实四轮治理案例
├── examples/
│   ├── messy-project/          # 故意违规，预期 FAIL
│   └── demo-project/           # 治理后，预期 PASS
└── .memory-audit.json          # 可选：放到你的项目根，免去每次传参
```

**平台说明**：Windows 上若 Python 直连 GitHub 超时，是代理未生效所致——本项目的实践是用 `curl` 走系统代理；审计与替换脚本本身不联网，无此问题。

## 参与贡献

欢迎 issue 与 PR，尤其欢迎三类：审计器还没覆盖的失败模式、其他生态（Cursor / Copilot / Aider）的配置预设、误报报告。报误报时请附上指标输出，这样能收紧规则，而不是放宽阈值。

## 适用与不适用

**适用**：采用 `MEMORY.md` + 日期日志 + 仓库镜像的多 AI 协作项目；记忆已开始膨胀、接手成本变高的项目；需要把治理结果固定成约定而非一次性操作。

**不适用**：单次会话的小项目（没有记忆治理需求）；想靠向量检索解决上下文问题的场景（那是运行时框架的事，与本 skill 不同层）。

## 与同类项目的异同

先说一个诚实的前提：**“同类”里真正的头部只有两个**——`claude-mem`（约 12.3 万 star）与 `Basic Memory`（约 4.9k）。其余同名项目多在 0–683 star 之间。本项目刚发布，star 为 0，所以下面**不比 star，只比能力维度**。数据快照日 2026-12-12，均来自各项目官方 README/仓库页。

### 三条技术路线，先分清再比

| 路线 | 代表 | 做法 | 与本 skill 的关系 |
|---|---|---|---|
| **压缩式注入** | claude-mem | 第二个 Agent 边干活边压缩成 observation，存 SQLite+向量，下次只注入索引 | **不同层**：它靠额外模型调用，本 skill 不动模型、只重排文件 |
| **文件结构工程** | Basic Memory、memory-architecture、dream-rem | 不碰模型，只重排「哪些常驻、哪些按需读」 | **同一层**，可直接比 |
| **前缀瘦身/诊断** | `claude-token-optimizer`、`token-doctor` | 压小启动前缀、压噪声输出、给测量仪表 | **互补**：它们管 token 账单，本 skill 管记忆结构 |

### 与同层项目的对比

| 能力 | memory-governance | Basic Memory | memory-architecture | dream-rem |
|---|---|---|---|---|
| 形态 | Skill（SKILL.md + 脚本） | 独立应用（MCP 服务） | Skill | Skill |
| 依赖 | **零依赖，纯标准库** | Python + SQLite/向量模型 | 纯文档 | 纯文档 |
| 检索能力 | 无（靠 grep + 索引页） | 全文 + 向量 + 可选重排 | 无（指针索引） | 无（指针索引） |
| 可执行审计器 | **✅ 七指标 + 退出码** | 无 | 无 | 无 |
| 外部引用可达性检查 | **✅ 自动** | 无 | 无 | 无 |
| 入口文档一致性核对 | **✅ 自动** | 无 | 无 | 无 |
| 滚动提炼 Gate 清单 | ✅（Step 7） | 无 | 14 天剪除 | **✅ 首创，本 skill 借鉴自它** |
| 看板行数硬约束 | 按字节（8KB） | 无 | 200 行 | 200 行 / 25KB |
| 真实量化效果 | **✅ 实测四轮，有基线** | 无 token 宣称 | 无 | 无 |

### 优势（只在有证据的地方说）

1. **唯一把“接手首读字节数”当成一等指标并可自动测量**。同类多主张“上下文卫生”却不给数字；claude-mem 的“省 90%”官方自己已声明是**单条记录大小之比，不是端到端节省**。
2. **唯一带可执行审计器的文件式治理 skill**。七项指标（首读、峰值、看板余量、孤儿、节号可达、旧约定、镜像一致）+ 退出码 0/1/2，可直接接 CI 门禁；同类是纯文档规则。
3. **拆分时保留节号**。外部 30+ 处 `§N` 引用零修改生效——这是实战逼出来的约束，同类文档里没有这个设计。
4. **零依赖**。不需要向量库、嵌入模型或 Node 运行时，一个 Python 解释器即可。

### 短板（如实列出）

- **无检索智能**：Basic Memory 有向量 + 重排 + 图谱，claude-mem 有语义检索；本 skill 只能靠 grep 与索引页，面对“我记得聊过但忘了在哪”这类模糊查询不如它们。
- **无运行时记忆**：它们能自动捕获会话内容；本 skill 只治理你已有的文件，不替你记录。
- **scale 与生态**：star 0、无社区、无 MCP 集成、无多语言文档。这一点无法用设计弥补，只能靠时间和使用。
- **token 账单不归它管**：想看每次调用花多少，用 token-doctor 那类诊断工具。

### 一句话定位

**如果你要的是一个能自动记住一切的运行时，用 claude-mem；如果你想把自己的记忆文件整理干净并且能验证，用这个。** 两者不冲突，可以一起用。

## 设计取舍

- **不重排节号**：实战项目有 30+ 处 `§N` 跨文件引用，重编号风险远大于收益，新手法一律往上编
- **不新建第二份日志**：已有的 `CHANGELOG` 就是版本权威，再建一份必然漂移
- **不追总容量指标**：软警告不阻断，靠 30 天滚动自然消化
- **冲突以源码为准**：文档说阈值 20KB 而源码是 640KB 时，改文档不改源码
- **不比 star 比能力**：同类比较只写有出处的数据，短板照实列

## License

MIT