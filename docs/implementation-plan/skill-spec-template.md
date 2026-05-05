# Skill 规范：约束、边界、结果验证与使用方式

> 每个 Skill 需包含的要素。实现 T-002～T-005 时按此规范编写。

---

## 一、Skill 通用结构

每个 Skill 文件（`skills/P1.x-xxx.md`）需包含：

| 章节 | 说明 |
|------|------|
| **约束** | 必须满足的条件，不满足则拒绝执行 |
| **边界** | 不做的事、超出范围的处理 |
| **输入** | 明确格式与必填项 |
| **输出** | 格式、字段、存放位置 |
| **结果验证** | 如何判定输出是否合格 |
| **使用方式** | 在 Cursor Chat 中如何调用 |

---

## 二、各 Skill 规范

### P1.0 Immunefi 抓取 Skill (`skills/P1.0-immunefi-fetch.md`)

#### 约束
- 使用 mcp_web_fetch 抓取 https://immunefi.com/explore/
- 仅解析 Immunefi 官方页面
- 输出符合 projects.csv 格式

#### 边界
- 单次获取首屏项目；不爬取多页
- 链信息根据项目推断，不保证 100% 准确
- 页面结构变化可能导致解析失败

#### 输入
- 无

#### 输出
- `projects/projects.csv`（name, url, chain, notes）

#### 结果验证
- [ ] 含表头，至少 1 个项目
- [ ] URL 有效
- [ ] CSV 格式正确

#### 使用方式
```
请执行 P1.0 Immunefi 抓取。从 https://immunefi.com/explore/ 抓取 bounty 项目列表，
生成 projects/projects.csv 并写入文件。
```

---

### P1.1 选型 Skill (`skills/P1.1-project-selection.md`)

#### 约束
- 输入必须为 CSV 格式，且含 `name,url,chain` 列
- 仅评估 Immunefi 平台上的 bounty 项目
- 评分维度必须全部覆盖（5 维）

#### 边界
- 若 CSV 行为空或格式错误，提示用户修正
- 知识匹配度需用户自评或提供，AI 不猜测
- **可访问 Immunefi**：可 fetch bounty 页面获取赏金、TVL 等以提升评分准确性

#### 输入
- `projects/projects.csv` 内容，或用户粘贴的 CSV 文本

#### 输出
- Markdown 表格：项目名、5 维度评分（1-5）、总分、理由、推荐优先级（1-N）
- 可追加写入 `projects/selection-result.md`

#### 结果验证
- [ ] 输出表格行数 = 输入 CSV 项目数
- [ ] 每行含 5 个维度评分
- [ ] 有排序（按总分或优先级）
- [ ] 每项有简短理由

#### 使用方式
```
在 Cursor Chat 中粘贴：

请执行 P1.1 选型。输入文件：projects/projects.csv（或下方粘贴 CSV）。
按 5 维度评分并排序，输出到 projects/selection-result.md。
```

---

### P1.2 立项采集 Skill (`skills/P1.2-project-intake.md`)

#### 约束
- 输入必须包含目标项目 Immunefi URL 或粘贴的页面/文档内容
- 每条关键信息必须标注 source_url 或来源
- 代码版本必须含 commit hash / tag / 部署区块

#### 边界
- 不自动爬取多页；不拉取 git 仓库
- 若用户仅提供 URL 无内容，提示「请粘贴页面内容或提供文档」
- 冲突信息必须标记「待人工确认」

#### 输入
- 项目 Immunefi URL
- 用户粘贴的：bounty 页面、scope、赏金规则、文档片段等

#### 输出
- `projects/<project-id>/project-intake.md`
- `projects/<project-id>/source-inventory.csv`
- `projects/<project-id>/contract-map.json`

#### 结果验证
- [ ] project-intake.md 含：项目摘要、scope、定级、赏金、关键链接
- [ ] 每条关键信息有 source 标注
- [ ] source-inventory.csv 含 url, type, version/hash, collected_at
- [ ] contract-map.json 含 address, chain, repo_path, version（若无可为空数组）

#### 使用方式
```
在 Cursor Chat 中粘贴：

请执行 P1.2 立项采集。项目：[项目名]，URL：[Immunefi URL]。
[粘贴 bounty 页面、scope、赏金规则等内容]
输出到 projects/<project-id>/ 下。
```

---

### P1.3 Claims 提取 Skill (`skills/P1.3-claims-extraction.md`)

#### 约束
- 输入必须为项目文档、白皮书、README 或合约注释
- 仅提取「设计声明」类陈述，不提取实现细节

#### 边界
- 不编造 Claims；若文档中无明确声明，输出「未发现」
- 不解析二进制或非文本文件

#### 输入
- `projects/<project-id>/` 下的文档路径，或用户粘贴的文本

#### 输出
- `projects/<project-id>/design-claims.md`，格式：`Claim #N: 描述`

#### 结果验证
- [ ] 每条 Claim 可追溯到来源文档/段落
- [ ] 格式为 Claim #1, #2, ...
- [ ] 无重复或可合并的 Claim

#### 使用方式
```
请执行 P1.3 Claims 提取。输入：projects/<project-id>/ 下的文档，或下方粘贴内容。
输出到 projects/<project-id>/design-claims.md。
```

---

### P1.4 路径建模 Skill (`skills/P1.4-path-modeling.md`)

#### 约束
- 输入必须含协议材料（立项包、Claims、合约/文档）
- 输出需覆盖：正常路径、边界路径、状态转移、资产流

#### 边界
- 不执行合约、不跑 Fork
- 图可用 Mermaid 或结构化文本，不强制图形化工具

#### 输入
- `projects/<project-id>/` 的立项包、design-claims.md、合约代码片段

#### 输出
- `projects/<project-id>/behavior-paths.md`：正常/边界路径、状态转移、资产流
- `projects/<project-id>/glossary.md`：术语表（角色、资产、权限、关键状态）
- `projects/<project-id>/relations.md`：关系图（模块、调用、资产）

#### 结果验证
- [ ] 含至少 1 条正常路径、1 条边界路径
- [ ] 状态转移可读
- [ ] 术语表含关键角色与资产
- [ ] 关系图含模块/调用关系

#### 使用方式
```
请执行 P1.4 路径建模。输入：projects/<project-id>/ 的立项包与 design-claims。
输出 behavior-paths.md、glossary.md、relations.md。
```

---

### P1.5 Guarantees 建模 Skill (`skills/P1.5-guarantees.md`)

#### 约束
- 输入必须为 design-claims.md
- 每条 Hard Guarantee 需有可测试形式（invariant 或条件）

#### 边界
- 不编造 Guarantee；仅从 Claims 推导
- 若 Claim 无法转为可测试形式，标注「需人工细化」

#### 输入
- `projects/<project-id>/design-claims.md`

#### 输出
- `projects/<project-id>/hard-guarantees.md`：Guarantee、可测试形式、对应 Claim

#### 结果验证
- [ ] 每条 Guarantee 有可测试条件（如 `totalAssets >= totalLiabilities`）
- [ ] 可追溯到源 Claim
- [ ] 格式统一

#### 使用方式
```
请执行 P1.5 Guarantees 建模。输入：projects/<project-id>/design-claims.md。
输出 projects/<project-id>/hard-guarantees.md。
```

---

### P1.6 Gate Review Skill (`skills/P1.6-gate-review.md`)

#### 约束
- 输入必须为 `projects/<project-id>/` 下的完整交付件
- 8 项必须逐项检查

#### 边界
- 不自动补全缺失项；仅标注通过/不通过及缺失内容
- 来源可追溯的判定：project-intake 中关键信息是否有 source

#### 输入
- `projects/<project-id>/` 路径，或用户指定交付件列表

#### 输出
- 检查报告：8 项逐项通过/不通过、缺失项、建议
- 可写入 `projects/<project-id>/gate-review-result.md`

#### 结果验证
- [ ] 8 项均有明确通过/不通过
- [ ] 不通过项有具体缺失内容说明
- [ ] 全部通过时可标注「可进入执行阶段」

#### 使用方式
```
请执行 P1.6 Gate Review。检查 projects/<project-id>/ 下的交付件。
输出 8 项检查结果，写入 gate-review-result.md。
```

---

## 三、Skill 文件存放位置

| Skill | 文件路径 |
|-------|----------|
| P1.0 Immunefi 抓取 | `skills/P1.0-immunefi-fetch.md` |
| P1.1 选型 | `skills/P1.1-project-selection.md` |
| P1.2 立项采集 | `skills/P1.2-project-intake.md` |
| P1.3 Claims | `skills/P1.3-claims-extraction.md` |
| P1.4 路径建模 | `skills/P1.4-path-modeling.md` |
| P1.5 Guarantees | `skills/P1.5-guarantees.md` |
| P1.6 Gate Review | `skills/P1.6-gate-review.md` |

---

## 四、调用约定

- 用户可在 Cursor Chat 中直接引用 Skill 名称或文件路径
- 格式：`请执行 P1.x [Skill 名]。输入：... 输出：...`
- AI 读取对应 `skills/P1.x-xxx.md` 获取完整规范后执行
