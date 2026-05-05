# Implementation Plan: Immunefi Bug Hunter MVP — Phase 2 (T-006 to T-010)

**版本**: v1.0  
**创建日期**: 2026-02-28  
**状态**: 待执行  
**前置条件**: Phase 1 已完成，Gate Review 通过

**相关文档**：
- Phase 1：见 [MVP-Phase1-T001-T005.md](./MVP-Phase1-T001-T005.md)
- PRD 执行阶段：见 [PRD-Immunefi-Bug-Hunter.md](../PRD-Immunefi-Bug-Hunter.md) 第二节
- 需求拆分：见 [04-task-breakdown.md](../requirements-analysis/04-task-breakdown.md)

---

## 一、Requirements Restatement

基于 `docs/requirements-analysis/` 与 PRD，执行阶段（T-006～T-010）需实现：

| 任务 | 需求来源 | 核心产出 |
|------|----------|----------|
| T-006 | P2.1 | 攻击点识别 Skill：输入保证+模型，输出攻击点列表（7 类分类） |
| T-007 | P2.2 | 假设生成 Skill：输入攻击点+保证+路径，输出 Hypothesis Backlog（6 字段、P0/P1/P2） |
| T-008 | P2.3 | Fork 验证：Cursor 内 AI 生成 PoC + forge test + 迭代修复 |
| T-009 | P2.4 | 影响证明 Skill：3 问必答，收益计算、状态破坏说明 |
| T-010 | P2.5 | 提交草稿 Skill：AI 草稿 + 人工审批流程、Reward_Threshold(20 USD/h) |

**约束**：AI Skills 为主；P2.3 需 Foundry；提交必须人工确认。

---

## 二、Implementation Phases

### Phase 2.1: P2.1 攻击点识别 (T-006)

**复杂度**: Medium  
**预估**: 0.5 天  
**依赖**: P1.6 Gate Review 通过

| 步骤 | 动作 | 产出 |
|------|------|------|
| 6.1 | 定义攻击点 7 类分类 | 权限绕过、精度损失、状态顺序、经济模型错配、Oracle 依赖、Reentrancy、Cross-function |
| 6.2 | 定义输入输出格式 | 输入：hard-guarantees.md、behavior-paths.md、relations.md；输出：attack-points.md |
| 6.3 | 编写 Skill Prompt | 针对每条 Guarantee 和边界路径识别攻击点 |
| 6.4 | 创建 Skill 文件 | `skills/P2.1-attack-identification.md` |

**输出格式**：`projects/<project-id>/attack-points.md`

---

### Phase 2.2: P2.2 假设生成与优先级 (T-007)

**复杂度**: Medium  
**预估**: 0.5 天  
**依赖**: T-006

| 步骤 | 动作 | 产出 |
|------|------|------|
| 7.1 | 定义 Hypothesis 6 字段 | ID、Preconditions、Trigger Path、Broken Guarantee、Impact、Priority |
| 7.2 | 定义 P0/P1/P2 优先级规则 | P0：核心资产+低成本复现+可量化；P1/P2：局部/强假设 |
| 7.3 | 编写 Skill Prompt | 输入攻击点，输出假设列表并排序 |
| 7.4 | 创建 Skill 文件 | `skills/P2.2-hypothesis-generation.md` |

**输出格式**：`projects/<project-id>/hypothesis-backlog.md`

---

### Phase 2.3: P2.3 Fork 验证 (T-008)

**复杂度**: High  
**预估**: 1 天  
**依赖**: T-007

| 步骤 | 动作 | 产出 |
|------|------|------|
| 8.1 | 定义 PoC 目录结构 | `poc/<protocol>-<issue>-<severity>/` |
| 8.2 | 定义 Foundry 测试模板 | test/*.t.sol，支持 mainnet fork |
| 8.3 | 编写 Skill Prompt | AI 生成 PoC 脚手架，执行 forge test，迭代修复 |
| 8.4 | 创建 Skill 文件 | `skills/P2.3-fork-verification.md` |

**边界**：MVP 仅 Cursor 内运行；需 Foundry 环境。

---

### Phase 2.4: P2.4 影响证明 (T-009)

**复杂度**: Medium  
**预估**: 0.5 天  
**依赖**: T-008（或手动验证结果）

| 步骤 | 动作 | 产出 |
|------|------|------|
| 9.1 | 定义 3 问必答 | 资产损失？破坏核心保证？可量化收益？ |
| 9.2 | 定义输出格式 | 收益计算、状态破坏说明、风险等级 |
| 9.3 | 创建 Skill 文件 | `skills/P2.4-impact-proof.md` |

**输出格式**：`projects/<project-id>/impact-proofs/<hypothesis-id>.md`

---

### Phase 2.5: P2.5 提交草稿 (T-010)

**复杂度**: Medium  
**预估**: 0.5 天  
**依赖**: T-009

| 步骤 | 动作 | 产出 |
|------|------|------|
| 10.1 | 定义 Reward_Threshold | 基准 20 USD/h，AI 可调整 |
| 10.2 | 定义提交三条件 | 可复现 + 有经济影响 + 在 scope + 业务场景分析（攻击者≠受害者） |
| 10.3 | 定义报告草稿模板 | Immunefi 对齐的英文报告结构 |
| 10.4 | 创建 Skill 文件 | `skills/P2.5-submission-draft.md` |

**边界**：提交动作必须人工；AI 仅生成草稿与检查清单。

---

## 三、Dependencies

```
T-006 (P2.1 攻击点识别)
  └── T-007 (P2.2 假设生成)
        └── T-008 (P2.3 Fork 验证)
              └── T-009 (P2.4 影响证明)
                    └── T-010 (P2.5 提交草稿)
```

**数据流**：
```
projects/<project-id>/
├── hard-guarantees.md      → P2.1
├── behavior-paths.md      → P2.1
├── relations.md           → P2.1
├── attack-points.md       ← P2.1 → P2.2
├── hypothesis-backlog.md  ← P2.2 → P2.3
├── verification-results.md ← P2.3（每次验证后更新）
├── impact-proofs/         ← P2.4
└── submission-drafts/     ← P2.5

poc/<protocol>-<issue>-<severity>/  ← P2.3
```

---

## 四、执行顺序与 Prompt 指引

| 步骤 | Skill | 用户 Prompt 示例 |
|------|-------|------------------|
| 1 | P2.1 | `请执行 P2.1 攻击点识别。输入：projects/<project-id>/。输出到 projects/<project-id>/attack-points.md。` |
| 2 | P2.2 | `请执行 P2.2 假设生成。输入：projects/<project-id>/attack-points.md。输出到 projects/<project-id>/hypothesis-backlog.md。` |
| 3 | P2.3 | `请执行 P2.3 Fork 验证。假设 ID：H1。项目：<project-id>。生成 PoC 并运行 forge test。` |
| 4 | P2.4 | `请执行 P2.4 影响证明。假设 H1 验证通过，生成影响证明到 projects/<project-id>/impact-proofs/H1.md。` |
| 5 | P2.5 | `请执行 P2.5 提交草稿。假设 H1 影响证明完成，生成 Immunefi 报告草稿。` |

---

## 五、Out of Scope (本阶段不做)

- P2.6 循环执行编排引擎
- P2.7 放弃决策自动化
- P2.8 时间上限自动触发
- OpenClaw 集成
- 独立 Python/Node 脚本（除 Foundry 外）

---

## 六、Risks & Mitigation

| 风险 | 等级 | 缓解措施 |
|------|------|----------|
| Foundry 未安装 | High | 文档明确前置条件；P2.3 可跳过，手动验证后走 P2.4 |
| PoC 生成失败/不通过 | Medium | AI 迭代修复；人工辅助修改 |
| 假设过多导致验证分散 | Medium | P2.2 严格按 P0 优先，限制每轮验证数量 |

---

## 七、Confirmation

- [ ] T-006～T-010 任务定义清晰
- [ ] 输入输出格式与 P1 交付物衔接
- [ ] Skill 结构符合 skill-spec-template
- [ ] 执行顺序 T-006 → T-007 → T-008 → T-009 → T-010

**状态**：待执行。完成 T-006～T-010 后，Phase 2 可进入端到端验证。
