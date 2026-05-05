---
name: p1-high-hit-selector
description: Profit-first Immunefi project selector. Hard-excludes over-audited blue-chips and exhausted targets, scores remaining candidates with a freshness-weighted 100-point model, outputs recommended_mode and budget to selection-result.md for the P0 orchestrator. Use when selecting bounty targets or refreshing the project queue.
---

# P1 高命中率选题器

> 利润优先的 Immunefi 项目筛选器。先硬排除高审计密度/老蓝筹/已挖透项目，
> 再对剩余候选用新鲜度优先的 100 分模型评分，输出带 `recommended_mode` 和
> `max_hours/max_hypotheses` 预算的 `selection-result.md`，直接供 P0 编排器消费。
>
> 替代旧版 `P1-project-selection.md`（已废除）。

---

## 约束

- 输入为以下之一：无（抓取 Immunefi Explore）或 CSV（含 name,url,chain,notes 及可选扩展列）
- 评分步骤**必须先做数据采集 → 硬排除判定 → 分段打分**
- 输出文件格式必须包含 `recommended_mode`、`max_hours`、`max_hypotheses` 列
- 打分中不使用赏金金额作为主要排序指标；提交友好度优先于赏金上限
- **维度上限硬封顶**：每个维度含 bonus 后不得超过该维度权重值（见第二步）

---

## 第零步：数据采集

在排除和评分之前，AI 必须为每个候选项目收集以下元数据：

### 采集来源

| 数据 | 来源 | 方法 |
|------|------|------|
| 赏金范围、impact 定义、known issues、scope | Immunefi 项目页面 | `web_fetch` 抓取 |
| 最近 commit 日期、新模块、代码变更 | GitHub 仓库 | `web_fetch` 抓取 releases / commits 页面 |
| 审计报告数量、审计时间 | Immunefi 项目页面 或 项目文档 | 从 scope 页解析 |
| total_paid | Immunefi Explore 列表页 | 从列表页解析 |
| 已完成项目 ID | `config/scheduler-state.json` | 本地读取 |

### 采集输出

对每个候选填充以下字段（供排除和评分使用）：

```
name, url, chain,
audit_count, latest_audit_months_ago,
code_change_days, new_module (bool),
total_paid_usd, new_on_immunefi_months,
known_issues_count, core_age_years,
no_new_module_months
```

**无法确认的字段**用保守默认值，并在评分理由中标注「基于有限信息」。

---

## 第一步：硬排除判定

运行 `python3 scripts/check-exclusion.py` 或手动对每个候选执行以下规则。

### 直接排除（auto-watch，不进评分）

满足以下**任意一条**，直接设 `recommended_mode = watch`，不进入评分：

| 排除规则 | 说明 |
|---------|------|
| E1：老蓝筹 + 多轮深度审计 | ≥3 家审计机构，且最新审计 < 6 个月，且最近 90 天无结构性代码变更 |
| E2：核心代码长期冻结 | 核心合约上线 ≥ 2 年，且最近 12 个月无新模块、无新链部署、无结构变更 |
| E3：Known Issues 封死攻击面 | Immunefi 页面的 known issues 或 out-of-scope ≥ 10 条，且项目无新代码 |
| E4：已挖透信号 | `total_paid > $2M` 且无最近 6 个月的重大版本更新（非 hotfix） |
| E5：已完成 | 在 `config/scheduler-state.json` 的 `completed_projects` 中 |
| E6：已知老蓝筹无新代码 | 属于已知蓝筹协议列表（Aave/Compound/Uniswap/MakerDAO/Curve/Lido 等），且最近 90 天无新代码且无新模块 |

> 排除不等于永远跳过。记录到 watchlist；若之后出现新版本/新模块/赏金提升，重新评估。

---

## 第二步：分段评分（100 分制）

**权重分配（利润优先）**：

| 维度 | 权重（即上限） | 核心理由 |
|------|--------------|---------|
| 代码新鲜度 | **30** | 新 bug 最容易出在新代码里 |
| 审计缺口 | **25** | 无审计覆盖 = 最高赔率窗口 |
| 集成复杂度 | **20** | 复杂边界 = 更大组合漏洞空间 |
| 提交友好度 | **15** | 比赏金高低更重要，但不是第一 |
| 竞争强度 | **10** | 新鲜/缺口优先，竞争次之 |

> **硬封顶**：每个维度的最终分数（基础分 + bonus）不得超过该维度的权重值。例如代码新鲜度含 bonus 后最高 30，不能到 31。

---

### 代码新鲜度（0–30，含 bonus 封顶 30）

**高分（20–30）**：
- 最近 30 天有新合约模块上线
- 新链部署（未见于审计范围）
- 结算/清算/奖励/签名/跨链路径重构
- 新 router / adapter / helper / bulker / governance upgrade

**中分（10–19）**：
- 最近 60 天有功能性 PR（非文档/测试）
- 新参数或新角色引入
- 有版本 tag 但变更范围中等

**低分（0–9）**：
- 核心代码 90 天内无结构性变化
- 仅改文档、配置、脚本、测试

**Bonus（叠加后受 30 封顶）**：
- 新上 Immunefi < 3 个月：`+8`
- 最近提高了赏金上限：`+5`
- 赏金从 0 新启动（首发）：`+10`

---

### 审计缺口（0–25，封顶 25）

**高分（18–25）**：
- 新模块完全无审计
- 只有 1 家审计，时间早于当前主版本
- 审计报告 commit tag 与当前 HEAD 差异 ≥ 3 个月 + 功能性变更

**中分（9–17）**：
- 2 家审计，但覆盖不含新链/新模块
- 审计较老（> 6 个月），有功能性更新未补审

**低分（0–8）**：
- ≥ 3 家审计，覆盖最新版本
- 补充审计时间距今 < 3 个月

---

### 集成复杂度（0–20，含 bonus 封顶 20）

**高分（14–20）**：
- 跨链消息 / bridge / relay / proof 验证
- 多角色权限切换 + 时间锁 + 治理
- 奖励 index / snapshot / accrual / vesting
- 借贷清算 + share price + debt accounting
- 异步队列 / 状态机 / 延迟结算

**中分（7–13）**：
- 多合约互调，但核心逻辑单一
- 有奖励模块，但机制简单

**低分（0–6）**：
- 单一 vault 无复杂交互
- 无跨模块依赖

**Bonus（叠加后受 20 封顶）**：
- Fork 了其他协议但有修改：`+5`（改的地方最危险）
- 自研数学/会计逻辑（非 SafeMath 标准库）：`+5`
- 非主流 oracle 或自建喂价：`+3`

---

### 提交友好度（0–15，封顶 15）

**高分（11–15）**：
- Immunefi impact 表项目清晰具体
- Known issues 少（< 5 条），无"所有性能问题"通配符
- 历史提交风格偏重实际影响，而非 informational
- Critical/High 有明确赔付上限和下限

**中分（5–10）**：
- Impact 定义中等，部分模糊
- Known issues 中等数量

**低分（0–4）**：
- 大量模糊项或通配 out-of-scope
- 项目偏好把设计问题归为 informational
- Known issues 已封死主要攻击方向

---

### 竞争强度（0–10，封顶 10）

**高分（7–10）**：
- 非头部明星协议，研究者少
- 项目 TVL 中等，total_paid < $200k
- 新上 Immunefi 且无公开审计报告讨论

**中分（4–6）**：
- 有一定热度，但不是持续关注焦点
- total_paid $200k–$1M

**低分（0–3）**：
- 长期被顶级猎手覆盖（Euler/Compound/Aave 级别）
- total_paid > $1M
- 安全社区高频讨论对象

---

## 第三步：分级决策

| 总分 | 等级 | recommended_mode | max_hours | max_hypotheses |
|------|------|-----------------|-----------|----------------|
| 80–100 | 优先进攻 | `full_p0` | 48 | 20 |
| 70–79 | 完整执行 | `full_p0` | 36 | 15 |
| 55–69 | 轻量扫描 | `light_scan` | 8 | 5 |
| 40–54 | 观察等待 | `watch` | 0 | 0 |
| < 40 | 跳过 | `watch` | 0 | 0 |

> 硬排除的项目直接设为 `watch`，不进入评分。

---

## 第四步：输出格式

写入 `projects/selection-result.md`，包含以下三个区域：

### 4a. 主评分表

```markdown
# 项目选型结果

**生成时间**：YYYY-MM-DD
**评分模型**：高命中率选题器 v2（新鲜度 30 + 审计缺口 25 + 集成复杂度 20 + 提交友好度 15 + 竞争强度 10 = 100）

## 主评分表

| 项目名 | 新鲜度 | 审计缺口 | 集成复杂度 | 提交友好度 | 竞争强度 | 总分 | recommended_mode | 理由 |
|--------|--------|---------|-----------|----------|---------|------|-----------------|------|
| ...    | 25     | 22      | 18        | 12       | 8       | 85   | full_p0         | ... |
```

### 4b. 本轮执行批次表（编排器直接消费）

```markdown
## 本轮 N 个赚钱项目

| 项目名 | 建议动作 | max_hours | max_hypotheses |
|--------|----------|-----------|----------------|
| ProjectA | 完整 P0 | 48 | 20 |
| ProjectB | 轻量扫描 | 8  | 5  |
```

- 仅包含 `recommended_mode ≠ watch` 的项目
- 按总分降序，`full_p0` 排在 `light_scan` 前
- 数量：默认 5，可由用户指定

### 4c. 首笔优先推荐表

```markdown
## 首笔优先推荐（放松赏金，优先赚到第一笔）

| 项目名 | 建议动作 | max_hours | max_hypotheses | 首笔优先理由 |
|--------|----------|-----------|----------------|-------------|
| ...    | 完整 P0  | 36        | 15             | 新上线3个月，audit gap 高 |
```

- 赏金 Medium $5k+ 即纳入
- 优先：新上 Immunefi、低 total_paid、大 audit gap、clear impact
- 3–8 条

---

## 第五步：验证清单

执行后自检：

- [ ] 第零步数据采集已完成，缺失字段已标注
- [ ] 所有候选都经过了硬排除判定（E1–E6）
- [ ] 已排除项目在输出中标注 `~~项目名~~` 或加 watch 列
- [ ] 每个维度分数未超过其权重上限（硬封顶）
- [ ] 评分覆盖全部 5 维度
- [ ] 主表按总分降序
- [ ] 包含本轮执行批次表（含 max_hours/max_hypotheses）
- [ ] 包含首笔优先推荐表
- [ ] `recommended_mode` 分配与分数区间一致

---

## 使用方式（Prompt 模板）

### 标准选型

```
请执行 P1 高命中率选题。从 Immunefi Explore 抓取列表，先采集元数据，再做硬排除，
再用新鲜度优先评分模型打分，输出到 projects/selection-result.md。
包含本轮 5 个赚钱项目执行表（含 recommended_mode、max_hours、max_hypotheses）
和首笔优先推荐表。
```

### 指定数量

```
请执行 P1 高命中率选题。同上，但本轮执行批次改为 10 个项目。
```

### 基于 CSV

```
请执行 P1 高命中率选题。输入文件：projects/projects.csv。
先补充采集元数据，再做硬排除和打分，输出到 projects/selection-result.md。
```

---

## 与编排器的衔接

`selection-result.md` 输出后，编排器直接读取：

```bash
python3 scripts/orchestrator.py plan --no-resume
# 从 "本轮 N 个赚钱项目" 表取第一个，mode/max_hours/max_hypotheses 绑定执行
```

---

## 附：漏洞簇优先级（辅助假设生成 P2.2 参考）

选题命中后，P2 应优先验证以下漏洞簇：

| 优先级 | 漏洞簇 | 触发条件 |
|--------|--------|---------|
| P0 | 升级/初始化/权限接管 | 有新模块或 proxy 升级 |
| P0 | 会计错配 / share-price / debt-accounting | 有借贷或奖励模块 |
| P0 | 跨链消息 / replay / queue / finalize | 有桥或跨链组件 |
| P1 | 奖励分发 / index / accrual / snapshot | 有 staking 或收益模块 |
| P1 | 签名 / permit / EIP712 / nonce / domain | 有链下签名路径 |
| P1 | 清算 / oracle / stale price / TWAP | 有价格依赖逻辑 |
| P2 | 新增 router / helper / bulker / adapter | 有新辅助合约 |

---

## 参考文档

- 评分标准详解：`docs/high-hit-target-selection-standard.md`
