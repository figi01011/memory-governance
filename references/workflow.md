# 治理流程详解

## Step 1 — 盘点基线

**命令**

```bash
python scripts/memory_audit.py --path <项目根> --json --baseline-save baseline.json
```

项目根 `.memory-audit.json` 一次配置豁免，日常只需 `--path`：

```json
{
  "skip_logs": true,
  "ignore_sections": ["21"],
  "allow_orphan": ["automations/"],
  "stale_patterns": ["读完\\s*`memory/`"]
}
```

若出现误报，用**显式豁免**而非放宽阈值：
- `skip_logs` — 当日日志/同步日志会历史性地引用旧约定，不算残留
- `ignore_sections` — 索引页里「§21…」是描述性示例，不是真指针
- `allow_orphan` — 已标注私有边界的子目录记忆

CLI 参数优先于配置文件；豁免要在验证输出里留痕（`exempted_orphans` 字段），不能静默跳过。

**必须记录的五项基线**（全部由审计脚本自动产出，不需手工 `wc`）

| 指标 | 取法 | 意义 |
|---|---|---|
| 接手首读字节数 | 脚本 `first_read_bytes`（规则文件 + `MEMORY.md` + 最近日期日志） | 铁律「接手先读」的真实成本，warn≥28KB / error≥32KB |
| MEMORY.md 余量 | 脚本 `memory_md_headroom_bytes` | 离硬拦多远 |
| 单文件峰值 | 脚本 `peak_bytes` | 一次读取会不会太大 |
| 子目录孤儿 | 脚本 `orphan_files` | 其他 AI 继不继承得到 |
| 节号引用可达率 | 脚本 `sections_unreachable` | 指针断没断 |

⚠️ 注意首读是**会衰减的指标**：本项目治理后从 22,543B 涨到 26,929B（约定与日志追加所致）。每次治理后要对照基线，超 warn 线就查是不是把查表事实写回了看板。

**入口文档一致性人工核对表**

| 文件 | 必查项 |
|---|---|
| `AI-RULES.md` | 权威源：铁律编号、必读顺序、容量口径 |
| `AGENTS.md` | 编号是否与权威一致；是否仍写「读 memory/ 全部」 |
| `CLAUDE.md` | 同上 |
| `README.md` | 顶部摘要 + 正文铁律表 + 标准动作注释，三处口径是否一致 |
| `.cursorrules` | 同上 |
| `.github/copilot-instructions.md` | 同上 |

> 实战教训：6 份入口文档中 4 份铁律编号错位（③敏感/⑥容量），AI 读不同入口会得到不同的「铁律三」含义。**必须逐份 grep 核对，不能假设同步过。**

## Step 2 — 抢救孤儿

**判据**：某结论只在将被精简的文件中出现，在 `MEMORY.md` / `PROJECT-FACTS.md` / `TROUBLE-*.md` / `CHANGELOG.md` 全部零命中 → 孤儿。

```bash
for k in "<锚点1>" "<锚点2>"; do
  echo "[$k] $(grep -rlF "$k" memory/*.md CHANGELOG.md | tr '\n' ',')"
done
```

**动作顺序（不可颠倒）**

1. 把孤儿写进目标权威源
2. grep 验证新位置命中
3. 才能从原文件删除/压缩

子目录私有记忆（如 `automations/<uuid>/memory.md`）的处理：
- 可共享事实（映射表、编码规则、查数口径）→ 收编进顶层主题文件，新增节号（如 §19.6），不重排旧号
- 执行状态、逐日数值 → 保留本地，在文件头写明「私有，不作权威，共享事实已迁至 X」

## Step 3 — 归位与拆分

### 日志指针化

原文结构：`时间 + 详细修复过程 + 部署表 + 结论`
改为：`时间 + 一行结论 + 版本指针 + 独有事实`

```markdown
- 02:30 外库同步：学生 27,552 / 匹配 12,639（数值见 2026-sync-log.md）
- 10:40 v1.18.0 住宿情况上线，验证 33/33 → 细节 grep CHANGELOG `[1.18.0]`
```

### MEMORY.md 看板化

逐行核对无损：从 git HEAD 取旧版，逐条检查每个信息行至少在新看板或事实库中逐字命中。语义重组（改指针、拆句）允许的，但要在验证输出里单列，不能静默略过。

### 排障手册拆分

1. 写切分脚本：按 `^## (\d+)\. ` 分节，各节归入主题文件
2. 断言 `rebuilt == raw`（逐字节无损）
3. 原文件改写为索引页：节号 → 文件表 + 场景速查 + 维护约定
4. 验证所有外部 `§N` 引用可达（审计脚本自动做）

**为什么不重编号**：实战项目有 30+ 处 `§N` 跨文件引用。重编号要改 30+ 处，风险远大于收益。新手法一律往上编（§21…）。

## Step 4 — 统一口径

1. 读源码确认真实阈值（不要信文档里的转述）
2. 在权威规则文件写裁决表：哪个命令是唯一验收，其余标注「仅参考」
3. 同步到全部入口文档
4. 修掉文档中的错误陈述（如「compressor 阈值 20KB」实为 640KB）

## Step 5 — 原子修补

把多处编辑写成 rules.json，用 `scripts/atomic_replace.py` 执行。优势：
- 每处 `count` 断言，命中数不对立即中止，**不改任何文件**
- 全部通过才统一写盘，避免中途失败留下半成品
- 写文件显式 `newline="\n"`，符合 Windows 换行纪律
- 不在 shell 里写反引号，避免被当命令替换

```bash
python scripts/atomic_replace.py rules.json --root <项目根> --dry-run   # 先空跑
python scripts/atomic_replace.py rules.json --root <项目根>             # 再落盘
```

## Step 6 — 验证与固化

```bash
python scripts/memory_audit.py --path <项目根> --json --baseline /tmp/mem-baseline.json
python <同步脚本> --check
git status -sb
```

**必须报出的数字**（示例格式见 `campuscare-case.md`）：
- 接手首读：37,901 B → 22,543 B（-40.5%）
- 看板余量：101 B → 3,837 B
- 单文件峰值：41,024 B → 8,149 B（-80.2%）
- 锚点可达率：7/7 → 100%
- 旧约定残留：5 处 → 0 处

**诚实边界**：拆分后总量通常略增（索引页 + 文件头）。如实报告，不要宣称降总量。

**固化**：把「谁读什么、写到哪里、怎么验收」写进入口文档。否则下次治理又要重新发现结构。

## Step 7 — 滚动提炼（30 天窗口）

满 30 天的日期日志要提炼归并，否则总量持续膨胀。核心风险是**假整合**：AI 只读最新一份就宣称"已归档其余"。

**Gate 清单（写进当日日志，逐项留痕）**

1. **已扫描文件清单**：逐文件名列出，不许写"若干日志"
2. **逐条去向**：合并进 `PROJECT-FACTS.md` / 晋升 `TROUBLE-*.md`（新节号往上编）/ 进 `CHANGELOG.md` / 丢弃（注明理由）
3. **孤儿复核**：删除前 grep 确认结论已在权威源命中（Step 2 顺序，不可颠倒）
4. **首读复验**：`memory_audit.py --baseline <治理前基线>`，看 `delta.first_read_bytes` 应为负或 0；变正说明有事实写回看板

**保留规则**：`2026-sync-log.md` 的跨日数值表格不删，只滚动最新 N 条；版本细节永远在 CHANGELOG，不进日志。

## 风险与回退

| 风险 | 防线 |
|---|---|
| 先删后补导致孤儿永久丢失 | Step 2 顺序不可颠倒；grep 验证后才删 |
| 编辑仓库镜像被同步覆盖 | 只改 `.workbuddy/memory/`，改完立即 sync；改仓库副本必被覆盖 |
| 子目录新文件静默漏同步 | 审计脚本 `orphan_files` 检查；新文件一律顶层 |
| 节号重排断链 | 旧号不变，新号往上编 |
| 多处 Edit 留下半成品 | atomic_replace 断言 + 原子落盘 |
| 三套阈值扯皮 | 单一裁决命令写进所有入口文档 |
| 首读收益被日常追加侵蚀 | 审计脚本 `first_read_bytes` + warn 28KB / error 32KB，`baseline` delta 逐次对照 |
| 滚动时只读最新日志造成假整合 | Step 7 Gate 清单：逐文件列出已扫描 + 逐条去向 |
| 配置文件 JSON 转义错误被静默回退 | 用 Write 工具写 `\\s`（heredoc 易吞转义）；解析失败时脚本会打 WARN 到 stderr |
