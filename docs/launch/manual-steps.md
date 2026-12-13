# 需要你在 GitHub 网页上手动完成的两步（API 做不了）

## 1. 把 v0.1.0 发布成正式 Release

tag 已推到 GitHub，但 Release 页需要网页或 token 创建。

步骤：
1. 打开 https://github.com/figi01011/memory-governance/releases/new
2. 「Choose a tag」里选 `v0.1.0`（已存在）
3. 标题填 `v0.1.0`
4. 描述内容：把仓库根 `CHANGELOG.md` 里 `## [v0.1.0] - 2026-12-13` 那一段整段粘进去
5. 点「Publish release」

完成后仓库右侧会出现「Releases」区块，第三方清单和依赖工具才能识别版本。

## 2. 上传社交预览图

API 不支持，必须网页上传。

1. 打开 https://github.com/figi01011/memory-governance/settings
2. General 页往下拉到「Social preview」
3. 点 Edit → Upload a new image，选择仓库里的 `assets/og-image.png`
4. 保存

做完后，链接分享到微信 / X / Slack 时显示的是这张图，而不是 GitHub 默认的灰色 README 截图。

## 3. 补全账号资料（可选但建议）

https://github.com/settings/profile

- Name：顾方
- Bio：`Building AI coding-assistant tooling. Memory governance, skill engineering.`（中文也可：`给 AI 编程助手做工程化工具：记忆治理、技能设计`）
- 头像：如果你已有头像就跳过

一个讲「治理」的仓库，作者资料空着会削弱可信度。
