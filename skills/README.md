# Immunefi Bug Hunter — Skill 索引

AI Skills 的调用顺序、依赖关系与 Prompt 模板。

---

## 一、Skill 列表

### 总调度（P0）

| Skill | 文件 | 输入 | 输出 |
|-------|------|------|------|
| P0 总调度 | P0-orchestrator.md | 无 / project-id / state.json | state.json, 运行摘要 |

P0 是全流程的自动编排 Skill，自主串联 P1～P2.5 所有步骤，负责决策（Gate 判断、假设优先级、放弃条件）和状态管理。可通过 `./scripts/run.sh` 自动触发，也可手动在 Cursor Chat 中执行。

### 准备阶段（P1）

| Skill | 文件 | 输入 | 输出 |
|-------|------|------|------|
| P1 项目选型 | P1-project-selection.md | projects.csv 或 Immunefi Explore | selection-result.md |
| P1.2 立项采集 | P1.2-project-intake.md | URL + 页面内容 | project-intake.md, source-inventory.csv, contract-map.json |
| P1.3 Claims 提取 | P1.3-claims-extraction.md | 立项包、文档 | design-claims.md |
| P1.4 路径建模 | P1.4-path-modeling.md | design-claims、协议材料 | behavior-paths.md, glossary.md, relations.md |
| P1.5 Guarantees 建模 | P1.5-guarantees.md | design-claims.md | hard-guarantees.md |
| P1.6 Gate Review | P1.6-gate-review.md | projects/<id>/ | gate-review-result.md |

### 执行阶段（P2）

| Skill | 文件 | 输入 | 输出 |
|-------|------|------|------|
| P2.1 攻击点识别 | P2.1-attack-identification.md | hard-guarantees, behavior-paths, relations | attack-points.md |
| P2.2 假设生成 | P2.2-hypothesis-generation.md | attack-points.md | hypothesis-backlog.md |
| P2.3 Fork 验证 | P2.3-fork-verification.md | hypothesis ID, project-id | poc/, verification-results.md |
| P2.3E 外部验证 | P2.3E-external-verification.md | inbox/*.md | EXT-*-verdict.md, verification-results.md |
| P2.4 影响证明 | P2.4-impact-proof.md | 验证通过的假设 | impact-proofs/<id>.md |
| P2.5 提交草稿 | P2.5-submission-draft.md | 影响证明 | submission-drafts/<id>.md |

---

## 二、调用顺序

### 自动模式（P0 总调度）

```
./scripts/run.sh 或 手动执行 P0
    ↓
P0 总调度（AI 自主串联以下全部步骤）
    ├─ P1 选型 → P1.2 采集 → P1.3 → P1.4 → P1.5 → P1.6 Gate Review
    │                                                    ↓ AI 判断
    │                                          [PASS → 继续 / FAIL → 重试或放弃]
    │                                                    ↓
    ├─ P2.1 攻击识别 → P2.2 假设生成 → 假设验证循环：
    │      [检查 inbox/] → P2.3E 外部验证（若有新文件）
    │           ↓
    │      P2.3 Fork 验证 → P2.4 影响证明 → P2.5 提交草稿
    │           ↓                                    ↓
    │      [下一假设]                        [停止，等人工确认]
    │
    └─ 生成运行摘要 → 退出
```

### 手动模式（逐步执行）

```
P1 选型 → P1.2 采集 → P1.3 → P1.4 → P1.5 → P1.6 Gate Review
                                              ↓
                                    [Gate Review 通过]
                                              ↓
P2.1 攻击点识别 → P2.2 假设生成 → P2.3 Fork 验证 → P2.4 影响证明 → P2.5 提交草稿
                                                          ↓
                                                    [人工确认后提交]
```

---

## 三、Prompt 模板

### P0 自动模式

```
# 新一轮（从选型开始）
请执行 P0 总调度。启动新一轮漏洞挖掘，从 P1 项目选型开始，按流程自主执行到完成。
每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。

# 指定项目（完整 P0）
请执行 P0 总调度。目标项目：<project-id>。从 P1.2 立项采集开始执行。
每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。

# 指定项目（轻量扫描）
请执行 P0 轻量扫描。目标项目：<project-id>。仅执行 P1.2 立项采集、P1.3 Claims、近期变更分析和 acceptability 初筛。
时间预算：8 小时。完成后输出 light-scan-result.md，记录 upgrade_decision，更新 state.json。
若发现 ≥2 个强信号，升级为完整 P0 并继续执行；否则记录 watchlist 理由后退出。

# 断点恢复
请执行 P0 总调度。读取 projects/<project-id>/state.json，从断点继续执行。
每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。

# 依次执行（利润优先多项目流水线，核心用法）
请按「依次执行」跑 P0 流程：
1. 先运行 `python3 scripts/orchestrator.py plan --no-resume` 获取本次要执行的项目、模式与 prompt
2. 从 stdout 解析 JSON，取出 project_id、mode 与 prompt 字段
3. 按该 prompt 执行对应模式的 P0（light_scan 或 full_p0），每步更新 state.json
4. 本轮完成后运行 `python3 scripts/orchestrator.py update --project <id> --exit-reason <reason> --confirmed <N> --hypotheses <total>`
5. 遇到可提交漏洞时：停止该项目，写 pending-review.md；若队列非空则继续下一个项目
```
（同一条 Prompt 多次发送 = 依次执行第 1、2、3… 个项目，无需改内容。）

**可配置目标数量**：
```bash
python3 scripts/orchestrator.py plan --no-resume --target-count 10
```

**记录项目完成结果**：
```bash
python3 scripts/orchestrator.py update --project <project-id> \
  --exit-reason all_hypotheses_exhausted_no_submittable_findings \
  --confirmed 0 --hypotheses 18

# 候选漏洞待人工审阅（不停止队列）
python3 scripts/orchestrator.py update --project <project-id> \
  --exit-reason pending_human_review --confirmed 1 --hypotheses 12 \
  --pending-human-review

# 轻量扫描无强信号，加入 watchlist
python3 scripts/orchestrator.py update --project <project-id> \
  --exit-reason light_scan_no_upgrade --confirmed 0 --hypotheses 3 \
  --watchlist --watchlist-reason "强信号不足，待代码更新"
```

或通过脚本触发：

```bash
./scripts/run.sh                          # 新一轮（有断点则先恢复）
./scripts/run.sh --no-resume              # 按「本轮 N 个赚钱项目」或队列依次执行（跳过断点）
./scripts/run.sh --project <project-id>   # 指定项目
./scripts/run.sh --resume                 # 断点恢复
```

**多项目依次执行**：在 `projects/selection-result.md` 中写好「## 本轮 5 个赚钱项目」表（项目名 + 建议动作 + max_hours + max_hypotheses），运行 `python3 scripts/orchestrator.py plan --no-resume`。编排器会先跑第 1 个，完成后下次运行自动跑第 2 个，以此类推；每个项目按 `recommended_mode` 决定执行深度（轻量扫描或完整 P0）。

### P1 准备阶段

```
# 选型
请执行 P1 项目选型。输入：projects/projects.csv。输出到 projects/selection-result.md。

# 选型（首笔优先：放松赏金，优先赚到第一笔）
请执行 P1 项目选型。目标：优先赚到第一笔赏金。放松赏金条件，输出到 projects/selection-result.md，并务必包含「首笔优先推荐」表。

# 立项采集
请执行 P1.2 立项采集。目标：<project-name>，URL：<bounty-url>。输出到 projects/<project-id>/。

# Claims
请执行 P1.3 Claims 提取。输入：projects/<project-id>/。输出到 projects/<project-id>/design-claims.md。

# 路径建模
请执行 P1.4 路径建模。输入：projects/<project-id>/design-claims.md。输出到 projects/<project-id>/。

# Guarantees
请执行 P1.5 Guarantees 建模。输入：projects/<project-id>/design-claims.md。输出到 projects/<project-id>/hard-guarantees.md。

# Gate Review
请执行 P1.6 Gate Review。输入：projects/<project-id>/。输出到 projects/<project-id>/gate-review-result.md。
```

### P2 执行阶段

```
# 攻击点识别
请执行 P2.1 攻击点识别。输入：projects/<project-id>/。输出到 projects/<project-id>/attack-points.md。

# 假设生成
请执行 P2.2 假设生成。输入：projects/<project-id>/attack-points.md。输出到 projects/<project-id>/hypothesis-backlog.md。

# Fork 验证
请执行 P2.3 Fork 验证。假设 ID：H1。项目：<project-id>。生成 PoC 并运行 forge test，更新 verification-results.md。

# 外部报告自动验证（全部）
请执行 P2.3E 外部验证。项目：<project-id>。扫描 inbox 目录，自动验证所有外部提交的漏洞报告。

# 外部报告自动验证（指定文件）
请执行 P2.3E 外部验证。项目：<project-id>。文件：inbox/example-report.md。

# 影响证明
请执行 P2.4 影响证明。假设 H1 验证通过，生成到 projects/<project-id>/impact-proofs/H1.md。

# 提交草稿
请执行 P2.5 提交草稿。假设 H1 影响证明完成，生成 Immunefi 报告草稿。
```

---

## 四、前置条件

| 阶段 | 前置条件 |
|------|----------|
| P0 | 无（自动串联所有步骤） |
| P1.2 | P1 选型完成（可选） |
| P1.3 | P1.2 立项采集完成 |
| P1.4 | P1.3 Claims 完成 |
| P1.5 | P1.3 Claims 完成 |
| P1.6 | P1.2～P1.5 全部完成 |
| P2.1 | P1.6 Gate Review 通过 |
| P2.2 | P2.1 攻击点识别完成 |
| P2.3 | P2.2 假设生成完成，需 Foundry |
| P2.3E | P1 阶段完成（需 hard-guarantees.md），inbox/ 有 .md 文件，需 Foundry |
| P2.4 | P2.3 Fork 验证通过 |
| P2.5 | P2.4 影响证明完成 |

---

## 五、相关文档

- [自动化调度设计](../docs/design-automation-scheduler.md)
- [Phase 1 实现计划](../docs/implementation-plan/MVP-Phase1-T001-T005.md)
- [Phase 2 实现计划](../docs/implementation-plan/MVP-Phase2-T006-T010.md)
- [Skill 规范](../docs/implementation-plan/skill-spec-template.md)
