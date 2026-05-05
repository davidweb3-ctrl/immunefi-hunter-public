# P0 总调度 Skill

> 自主执行完整的漏洞挖掘流程：从项目选型到验证结果，按 P1→P2 顺序串联所有 Skill，自主判断分支、循环和终止条件。

---

## 约束

- 必须按本 Skill 定义的流程顺序执行，不得跳步
- 每完成一个步骤，必须立即更新 `projects/<project-id>/state.json`
- 遇到人工门禁（提交 Immunefi）时必须停止，不得自行提交
- 单个假设的 PoC 迭代修复不超过 3 轮
- 全部假设验证完毕或达到终止条件时，必须生成运行摘要后退出
- 模型选择参考 `config/model-config.json`（见下方「模型选择」章节）

---

## 边界

- **不自动提交 Immunefi**：发现可提交漏洞时，生成草稿并停止，等待人工确认
- **不修改已有 Skill**：调用现有 P1～P2.5 Skill 时，按其原始定义执行
- **不超出 Immunefi scope**：仅在目标项目的 in-scope 范围内操作
- **仅 local fork 测试**：禁止 mainnet 或 public testnet 测试

---

## 执行模式

P0 支持三种执行模式，由 `projects/selection-result.md` 的 `recommended_mode` 或 `建议动作` 列决定：

| 模式 | 触发条件 | 预算默认 | 产物 |
|------|----------|----------|------|
| `full_p0` | 总分 70+ 或轻量扫描升级 | 48h / 20 假设 | 完整 P1+P2 产物 |
| `light_scan` | 总分 55-69 | 8h / 5 假设 | light-scan-result.md + upgrade_decision |
| `watch` | 总分 <55 | 0 | watch-note.md（仅快照） |

> 模式由 `state.json` 的 `execution_mode` 字段记录，预算上限由 `budget.max_hours` 和 `budget.max_hypotheses` 记录。

---

## 选题器

P0 使用 **P1 高命中率选题器**（`skills/P1-high-hit-selector.md`）驱动项目选型：

1. 先运行硬排除（`scripts/check-exclusion.py`），排除高审计密度/老蓝筹/已挖透项目
2. 剩余候选用新鲜度优先 100 分模型打分（权重：新鲜度 30、审计缺口 25、集成复杂度 20、提交友好度 15、竞争强度 10）
3. 分级决策：80+ → `full_p0 48h/20`，70-79 → `full_p0 36h/15`，55-69 → `light_scan 8h/5`，<55 → `watch`

选型结果写入 `projects/selection-result.md`，P0 编排器从该文件的「本轮 N 个赚钱项目」表按序执行。

---

## 输入

### 方式 A：新一轮（默认）

无输入，从 **P1 高命中率选题**（`skills/P1-high-hit-selector.md`）开始。

### 方式 B：指定项目

- project-id（如 `<project-id>`）或 Immunefi URL
- 可选：从哪个阶段开始（默认从 P1.2 立项采集开始，跳过选型）
  - `--phase P1`：从 P1 选型开始（将指定项目纳入评估）
  - `--phase P1.2`：从立项采集开始（默认，直接研究该项目）
  - `--phase P2`：从执行阶段开始（准备阶段已完成）

### 方式 C：断点恢复

- 读取 `projects/<project-id>/state.json`，从 `current_step` 继续执行

### 方式 D：轻量扫描

- 仅执行 P1.2 + P1.3 + 近期变更分析 + acceptability 初筛
- 完成后输出 `projects/<project-id>/light-scan-result.md`
- 在 state.json 写入 `upgrade_decision`（`upgrade_to_full_p0` / `add_to_watchlist` / `skip`）
- 若 upgrade，继续执行完整 P0；否则退出

---

## 模型选择

每个步骤对 AI 模型的要求不同。详细配置见 `config/model-config.json`，核心原则：

| 步骤 | 主用模型 | 备用模型 | 选择理由 |
|------|----------|----------|----------|
| P1.1 选型 | Gemini 3 Flash | Claude 4.5 Haiku | 简单评分，用最快最便宜的 |
| P1.2 采集 | Claude 4.6 Sonnet | Gemini 3 Pro | 需要工具调用，Sonnet 稳定 |
| P1.3 Claims | Claude 4.6 Sonnet | Gemini 3 Pro | 文档理解，Sonnet 性价比最优 |
| P1.4 路径建模 | Claude 4.6 Sonnet | Gemini 3 Pro | 结构化输出，Sonnet 指令遵循好 |
| **P1.5 Guarantees** | **Claude 4.6 Opus** | Claude 4.6 Sonnet | 需深度理解协议经济模型 |
| P1.6 Gate Review | Claude 4.6 Sonnet | Claude 4.5 Haiku | 文件检查，不需深度推理 |
| **P2.1 攻击识别** | **Claude 4.6 Opus** | GPT-5.2 | 核心：安全推理+创造性，Opus ARC-AGI 领先 |
| **P2.2 假设生成** | **Claude 4.6 Opus** | GPT-5.2 | 核心：精确性+创造性，Opus agentic 最强 |
| **P2.3 Fork 验证** | **Claude 4.6 Opus** | Claude 4.6 Sonnet | 核心：代码生成+调试，Opus Terminal-Bench 领先 |
| **P2.4 影响证明** | **Claude 4.6 Opus** | GPT-5.2 | 数学推理+链上分析，GPT-5.2 数学强 |
| P2.5 提交草稿 | Claude 4.6 Sonnet | GPT-5.2 | 英文写作，Sonnet 质量好且便宜 |

**三种运行模式**：

- `max_quality`：全程 Claude 4.6 Opus（追求最高命中率）
- `balanced`：P1 用 Sonnet，P2 核心步骤用 Opus（推荐）
- `budget`：全程 Sonnet（成本最低）

> 注意：当通过 `./scripts/run.sh --model <name>` 指定模型时，全程使用该模型，覆盖上述配置。
> 在 Cursor Chat 手动执行时，可在每个步骤前手动切换模型。

---

## 执行流程

### 阶段 0：初始化

1. 检查是否存在 `config/scheduler-state.json`，不存在则创建
2. 检查输入方式：
   - 方式 A：执行 P1 选型
   - 方式 B：跳到指定阶段
   - 方式 C：读取 state.json，从断点继续
3. 初始化或更新 `projects/<project-id>/state.json`
4. **Inbox 检查**：扫描 `projects/<project-id>/inbox/` 是否有未处理的 `.md` 文件
   - 若有，优先执行 P2.3E 外部验证（处理所有 inbox 文件后再继续正常流程）
   - 若无，跳过

### 阶段 0.5：轻量扫描（light_scan 模式专用）

若 `execution_mode == light_scan`，在进入完整 P1 前执行：

```
步骤 L1 → P1.2 立项采集（仅 Immunefi 页面 + scope）
           ↓
步骤 L2 → P1.3 Claims 提取（仅 top-10 claims）
           ↓
步骤 L3 → 近期变更分析（检查 GitHub commits 最近 90 天、新模块、审计报告日期 vs 当前代码）
           ↓
步骤 L4 → Acceptability 初筛（对照 immunefi-acceptability-review-checklist 快速过滤）
           ↓
步骤 L5 → 升级门禁决策（见下方）
```

**升级门禁（Upgrade Gate）**：

命中以下至少 2 项时，将 `upgrade_decision = upgrade_to_full_p0`，继续执行完整 P0；否则按条件分流：

| 强信号 | 说明 |
|--------|------|
| 最近 90 天重大代码变更 | 新模块/新链/新合约部署 |
| 新增代码无匹配审计 | 审计报告早于当前版本，或新功能未被覆盖 |
| 明确 in-scope 且 impact 可证明 | 不模糊，不会被 out-of-scope |
| 竞争较低 | 非头部明星协议，非长期被大量猎手覆盖 |
| 系统边界复杂 | 跨链/多角色/奖励/升级/签名/清算 |

| 结果 | 条件 | 动作 |
|------|------|------|
| 升级完整 P0 | 命中 ≥2 个强信号 | 继续执行完整 P0 流程 |
| 加入 watchlist | 命中 1 个强信号，其余待观察 | 写入 watchlist，退出本项目，切换下一个 |
| 跳过 | 无强信号，或有 ≥3 个反信号 | 记录 skip 理由，退出本项目，切换下一个 |

输出文件：`projects/<id>/light-scan-result.md`（含升级建议、强/弱/反信号汇总）

---

### 阶段 1：准备阶段（P1）

按以下顺序执行，每步完成后更新 state.json：

```
步骤 1 → P1 高命中率选题（skills/P1-high-hit-selector.md）
         ↓ 硬排除 → 100 分打分 → 取「本轮 N 个赚钱项目」表中首位
步骤 2 → P1.2 立项采集
         ↓
步骤 3 → P1.3 Claims 提取
         ↓
步骤 4 → P1.4 路径建模（与 P1.5 无依赖，可按顺序执行）
         ↓
步骤 5 → P1.5 Guarantees 建模
         ↓
步骤 6 → P1.6 Gate Review
         ↓ 判断结果
```

**Gate Review 决策**：

读取 `gate-review-result.md`，判断结果：

| 情况 | 动作 |
|------|------|
| 8/8 通过 | 深挖门禁（见下方），通过则进入 P2 执行阶段 |
| 6-7/8 通过 | 重新执行不通过项对应的 Skill（最多重试 1 次） |
| <6/8 通过 | 重新执行 P1.2 采集（最多重试 1 次） |
| 重试后仍不通过 | 放弃该项目，记录原因到 state.json，切换下一个项目 |

**深挖门禁（Deep-Dive Gate）**：

Gate Review 8/8 通过后，在进入 P2 前做一次 ROI 判断：

必须满足以下至少 1 项，才进入完整 P2 验证循环：
1. P2.1 能识别出 ≥1 个有**具体攻击路径**的攻击点（不仅是通用分类）
2. 存在代码变更 diff 或审计缺口支持的强攻击假设
3. 至少 1 个假设的 acceptability 初评为 LIKELY_VALID

若以上均不满足：
- 保留 P1 产物（立项、claims、guarantees）作为知识库
- 在 state.json 记录 `exit_reason: "gate_passed_but_no_strong_attack_surface"`
- 更新 scheduler（`watchlist_add=true`，理由：「P1 完成，P2 攻击面不足，待代码更新后复审」）
- 切换下一个项目

### 阶段 2：执行阶段（P2）

```
步骤 7  → P2.1 攻击点识别
          ↓
步骤 8  → P2.2 假设生成
          ↓ 获取假设列表，按优先级排序（P0 > P1 > P2）
步骤 9  → 进入假设验证循环
```

**假设验证循环**：

```
对每个假设（按优先级从高到低）：
│
├─ [Inbox 检查] 扫描 inbox/ 是否有新文件
│   └─ 若有 → 执行 P2.3E 外部验证（处理完毕后继续循环）
│
├─ 执行 P2.3 Fork 验证
│   ├─ forge test 通过 + 漏洞成立 → 执行 P2.4 影响证明
│   │                                  ├─ 影响达标 → 提交门禁 → 执行 P2.5 提交草稿 → 写 pending-review.md → 停止等人工
│   │                                  └─ 影响不达标 → 记录结果，继续下一假设
│   ├─ forge test 通过 + 漏洞不成立 → 记录「不成立」，继续下一假设
│   └─ forge test 失败 → 迭代修复（最多 3 轮）
│       ├─ 修复后通过 → 同上判断
│       └─ 3 轮后仍失败 → 记录「验证失败」，继续下一假设
│
├─ 更新 state.json（hypotheses.verified++, current = 下一个）
│
└─ 检查终止条件（见下方）
```

**提交门禁（Submission Gate）**：

在执行 P2.5 之前，对已验证的假设做最终 acceptability 审查，防止无效提交。
参考 `docs/immunefi-acceptability-review-checklist.md` 回答以下 5 个问题：

| 问题 | 必须回答「是」 |
|------|---------------|
| 合约、链、版本都在 scope 内？ | ✓ |
| 能明确写出对应的 Immunefi impact？ | ✓ |
| 攻击者路径现实、闭环、可执行？ | ✓ |
| 存在明确损失或可归责影响？ | ✓ |
| 当前链或合理历史区块能复现？ | ✓ |

若有任意 2 项无法确定答「是」：
- 不进入 P2.5，记录为 `LOW_CONFIDENCE_SUBMISSION`
- 在 verification-results.md 备注原因
- 继续下一假设

三类直接不提交的情况：
1. 高 gas revert / 输入校验缺失且无明确资金损失路径
2. 仅为设计权衡，未违反 Guarantees
3. 已知/文档化限制（Known Issues / Out-of-Scope）

**终止条件**（满足任一则退出循环）：

1. 所有假设已验证完毕
2. 发现可提交漏洞（进入人工门禁，停止）
3. 所有 P0/P1 假设均失败，且已验证 >80% 假设
4. state.json 中 `started_at` 距今超过 48 小时且无 P0 假设成立

**早停优化**：

- 如果前 5 个假设全部因同一原因失败（如「access control 正确」），降低同类假设优先级，优先验证不同类型的假设
- 如果连续 3 个假设的 PoC 编译失败，暂停并在 state.json 记录异常

### 阶段 3：收尾与反馈回环

1. 生成运行摘要（`logs/run-summary-YYYY-MM-DD-<project-id>.md`）
2. **更新 scheduler state**（调用 `python3 scripts/orchestrator.py update` 或直接写文件）：

```bash
python3 scripts/orchestrator.py update \
  --project <project-id> \
  --exit-reason <exit_reason> \
  --confirmed <N> \
  --hypotheses <total> \
  [--pending-human-review]   # 若有候选漏洞待人工审阅
  [--watchlist]              # 若建议后续回看
  [--watchlist-reason "..."]
```

3. **反馈规则**（AI 根据以下规则更新 scheduler）：

| 条件 | 动作 |
|------|------|
| `confirmed > 0` | `consecutive_zero_findings = 0` |
| `confirmed == 0` | `consecutive_zero_findings += 1` |
| `consecutive_zero_findings >= 5` | 在运行摘要警告：「建议暂停，重新审视选题策略，优先新上线/新变更项目」 |
| `consecutive_zero_findings >= 10` | 自动在 selection-result.md 注记：「连续 N 个零发现，建议切换为纯轻量扫描模式筛选新目标」 |
| exit_reason = `gate_passed_but_no_strong_attack_surface` | 加入 watchlist，不计入 consecutive_zero |
| exit_reason = `light_scan_no_upgrade` | 加入 watchlist，不计入 consecutive_zero |
| `pending_human_review == true` | 项目进入 `human_review_pending`，调度器**不暂停**，继续下一个轻量扫描目标 |

4. **队列推进规则**：
- 若 `project_queue` 非空且 `human_review_pending` 中无阻断项，自动取下一个项目
- 若 `project_queue` 为空，在摘要中提示：「运行 P1 选型刷新 selection-result.md」
- 所有项目完成后输出最终汇总建议

---

## state.json 更新规范

每完成一个步骤后，AI 必须更新 `projects/<project-id>/state.json`：

```json
{
  "project_id": "<project-id>",
  "execution_mode": "full_p0 | light_scan | watch",
  "current_phase": "P1 | P2 | done",
  "current_step": "P1.3 | P2.3 | light_scan | ...",
  "steps_completed": ["P1.2", "P1.3", "..."],
  "gate_review": {
    "status": "PASS | FAIL | pending",
    "passed": 8,
    "total": 8,
    "retries": 0
  },
  "hypotheses": {
    "total": 0,
    "current": "H1",
    "verified": 0,
    "confirmed": 0,
    "failed": 0,
    "remaining": 0
  },
  "budget": {
    "max_hours": 48,
    "max_hypotheses": 20,
    "max_poc_attempts": 9,
    "poc_attempts": 0,
    "consecutive_poc_failures": 0
  },
  "upgrade_decision": "upgrade_to_full_p0 | add_to_watchlist | skip | null",
  "started_at": "ISO8601",
  "updated_at": "ISO8601",
  "pending_human_review": false,
  "exit_reason": null
}
```

**新增字段说明**：

| 字段 | 说明 |
|------|------|
| `execution_mode` | 当前执行模式（full_p0 / light_scan / watch） |
| `budget` | 预算上限；`poc_attempts` 和 `consecutive_poc_failures` 运行时更新 |
| `upgrade_decision` | 轻量扫描后的决策结果；full_p0 模式下为 null |

**更新时机**：
- 每个 P1.x / P2.x 步骤完成后
- Gate Review 判定后
- 每个假设验证完成后
- 遇到终止条件时
- 遇到异常时

---

## 运行摘要格式

每轮结束后生成 `logs/run-summary-YYYY-MM-DD.md`：

```markdown
# 运行摘要

**日期**：YYYY-MM-DD
**项目**：<project-id>
**耗时**：X 小时 Y 分钟

## 执行结果

| 阶段 | 状态 | 说明 |
|------|------|------|
| P1 准备 | ✅ 完成 | Gate Review 8/8 通过 |
| P2 执行 | ✅ 完成 | 验证 12 个假设 |

## 假设验证汇总

| 假设 ID | 优先级 | 结论 | 说明 |
|---------|--------|------|------|
| H1 | P0 | ❌ 不成立 | access control 正确 |
| H2 | P0 | ✅ 成立 | 发现 proof 长度未校验 |
| ... | ... | ... | ... |

## 关键发现

- （若有可提交漏洞，列出）
- （若无，说明原因）

## 退出原因

所有假设验证完毕 / 发现可提交漏洞 / 超时 / ...
```

---

## 人工门禁处理

当 AI 判断发现可提交漏洞时：

1. 执行 P2.5 生成提交草稿
2. 写入 `projects/<project-id>/pending-review.md`：

```markdown
# 待人工审阅

**假设**：H2
**严重性**：Medium
**草稿路径**：projects/<project-id>/submission-drafts/H2.md
**PoC 路径**：poc/<protocol>-<issue>-<severity>/
**预估奖励**：$5,000

请审阅后：
1. 修改 state.json 中 pending_human_review 为 false
2. 运行 ./scripts/run.sh --resume 继续
```

3. 更新 state.json：`pending_human_review = true`
4. 停止执行

---

## 项目切换

当项目被放弃或完成时：

1. 在 state.json 记录 `exit_reason`
2. 执行阶段 3 的反馈回环（更新 scheduler-state.json）
3. 若队列非空，直接切换下一个项目
4. 若有 `pending_human_review`，调度器**不停机**，继续跑下一个项目；待人工确认后再处理候选提交

**特殊 exit_reason 说明**：

| exit_reason | 含义 | scheduler 动作 |
|-------------|------|----------------|
| `all_hypotheses_exhausted_no_submittable_findings` | 所有假设跑完，无命中 | consecutive++ |
| `gate_review_failed` | P1.6 未通过 | consecutive++ |
| `budget_exceeded` | 超时或假设数超限 | consecutive++，加 watchlist |
| `gate_passed_but_no_strong_attack_surface` | P1 完成，P2 攻击面不足 | 加 watchlist，不计 consecutive |
| `light_scan_no_upgrade` | 轻量扫描无强信号 | 加 watchlist，不计 consecutive |

---

## 使用方式

### 新一轮（从高命中率选题开始）

```
请执行 P0 总调度。启动新一轮漏洞挖掘，从 P1 高命中率选题（skills/P1-high-hit-selector.md）
开始：先做硬排除，再用新鲜度优先模型打分，输出 projects/selection-result.md，
然后按流程自主执行到完成。每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。
```

### 指定项目（完整 P0）

```
请执行 P0 总调度。目标项目：lombard。从 P1.2 立项采集开始，按流程自主执行到完成。
每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。
```

### 指定项目（轻量扫描）

```
请执行 P0 轻量扫描。目标项目：beefy。仅执行 P1.2 立项采集、P1.3 Claims、
近期变更分析和 acceptability 初筛。时间预算：8 小时。完成后输出
projects/beefy/light-scan-result.md，记录 upgrade_decision，并更新 state.json。
若发现 ≥2 个强信号，升级为完整 P0 并继续执行；否则记录 watchlist 理由后退出。
```

### 断点恢复

```
请执行 P0 总调度。读取 projects/lombard/state.json，从断点继续执行。
每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。
```

### 依次执行 N 个项目（核心多项目流水线用法）

**用法**：每次发送下面同一条 Prompt，自动执行「下一个」项目（轻量扫描或完整 P0 由选型表决定）；
发 N 次即依次跑完 N 个项目。发现候选漏洞时该项目停下等人工，调度器继续下一个。

**Prompt（复制即用）**：

```
请按「依次执行」跑 P0 流程：
1. 先运行 `python3 scripts/orchestrator.py plan --no-resume` 获取本次要执行的项目、模式与 prompt
2. 从 stdout 解析 JSON，取出 project_id、mode 与 prompt 字段
3. 按该 prompt 执行对应模式的 P0（light_scan 或 full_p0），每步更新 state.json
4. 本轮完成后运行 `python3 scripts/orchestrator.py update --project <id> --exit-reason <reason> --confirmed <N> --hypotheses <total>`
5. 遇到可提交漏洞时：停止该项目，写 pending-review.md；若队列非空则继续下一个项目
```

**AI 执行步骤**（遵循本 Skill 时）：

1. `python3 scripts/orchestrator.py plan --no-resume` → 取 `project_id`、`mode`、`prompt`
2. 按 `prompt` 执行 P0（`light_scan` 或 `full_p0`）
3. 完成后 `python3 scripts/orchestrator.py update ...` 更新 scheduler
4. 如有候选漏洞：写 `pending-review.md`，state.json 设 `pending_human_review=true`，scheduler `human_review_pending` 记录该项目
5. 继续下一个项目（同一条 Prompt 再发一次）

**可配置目标数量**：

```bash
python3 scripts/orchestrator.py plan --no-resume --target-count 10
```

**前置**：`projects/selection-result.md` 中已有「本轮 N 个赚钱项目」表（含 `max_hours` / `max_hypotheses` 列），
或 `config/scheduler-state.json` 的 `project_queue` 非空。

---

## 结果验证

执行后自检：

- [ ] state.json 已更新到最终状态
- [ ] 所有执行过的步骤在 steps_completed 中有记录
- [ ] verification-results.md 已更新（若进入 P2）
- [ ] 运行摘要已生成到 logs/
- [ ] 若发现可提交漏洞，pending-review.md 已写入
- [ ] 若放弃项目，exit_reason 已记录
