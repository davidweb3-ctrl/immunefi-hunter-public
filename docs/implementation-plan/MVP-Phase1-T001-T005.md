# Implementation Plan: Immunefi Bug Hunter MVP — Phase 1 (T-001 to T-005)

**版本**: v1.3  
**创建日期**: 2026-02-27  
**状态**: Phase 1 已完成（T-001～T-005）

**相关文档**：
- 目录结构：见下文 Phase 1「目录结构」
- 选型条件：见下文「选型需求条件」
- P1.0/P1.1 合并设计：见 [P1.0-P1.1-boundary-analysis.md](./P1.0-P1.1-boundary-analysis.md)
- Skill 约束/边界/验证/使用：见 [skill-spec-template.md](./skill-spec-template.md)

---

## 一、Requirements Restatement

基于 `docs/requirements-analysis/` 的需求文档，准备阶段（T-001～T-005）需实现：

| 任务 | 需求来源 | 核心产出 |
|------|----------|----------|
| T-001 | 基础设施 | 项目脚手架：目录结构、docs/、poc/、.env.example、README |
| T-002 | P1 选型 | P1 项目选型 Skill：抓取 Explore 或接受 CSV，5 维评分，输出 selection-result.md |
| T-003 | P1.2 | 采集 Skill：人工 URL + AI 解析，输出 project-intake.md 等 |
| T-004 | P1.3～P1.5 | 建模 Skills：Claims 提取、路径图、Guarantees |
| T-005 | P1.6 | Gate Review：8 项检查清单、通过/不通过判定 |

**约束**：AI Skills 为主、最小化代码。

**更新（v1.2）**：P1.0 与 P1.1 已合并为 **P1 项目选型**（`skills/P1-project-selection.md`）。无输入时抓取 Immunefi Explore；有 CSV 时直接评分，支持多平台来源。

**更新（v1.3）**：T-001～T-005 全部完成。P1.2 含扩展抓取；P1.3～P1.6 Skills 已创建。

---

## 二、Implementation Phases

### Phase 1: 项目脚手架 (T-001) ✅ 已完成

**复杂度**: Low  
**预估**: 0.5 天

| 步骤 | 动作 | 产出 |
|------|------|------|
| 1.1 | 创建根目录结构 | `docs/`, `poc/`, `skills/`, `projects/` |
| 1.2 | 创建 projects 占位 | `projects/projects.csv`（模板）、`projects/<project-id>/` |
| 1.3 | 创建 skills 目录 | `skills/` 用于存放 SKILL.md 或 Prompt 文件 |
| 1.4 | 创建 .env.example | `RPC_URL`, `MAINNET_RPC_URL` 等占位 |
| 1.5 | 更新 README.md | 项目说明、目录结构、使用方式、前置条件 |

**目录结构**（查看位置：本文件 Phase 1，或项目根目录创建后）:
```
immunefi-hunter-2/
├── docs/                    # 已有
│   ├── PRD-Immunefi-Bug-Hunter.md
│   ├── requirements-analysis/
│   └── implementation-plan/
├── poc/                     # PoC 输出目录（T-008 用）
│   └── .gitkeep
├── projects/                # 项目数据
│   ├── projects.csv        # 手动维护的项目列表
│   └── <project-id>/       # 各项目立项包
├── skills/                  # AI Skills / Prompts
│   ├── P1-project-selection.md  # P1 项目选型（合并抓取+评分）
│   ├── P1.2-project-intake.md
│   ├── P1.3-claims-extraction.md
│   ├── P1.4-path-modeling.md
│   ├── P1.5-guarantees.md
│   └── P1.6-gate-review.md
├── .env.example
├── .gitignore
└── README.md
```

---

### Phase 2: P1 项目选型 (T-002) ✅ 已完成

**选型需求条件**（来自 PRD P1.1，5 维度）:

| 维度 | 评估方法 |
|------|----------|
| 赏金吸引力 | 赏金上限、Critical/High 奖励金额 |
| 竞争程度 | 项目上线时长、已知提交量、猎人关注度 |
| 协议复杂度 | 合约数量、交互深度、经济模型复杂度 |
| 自身知识匹配度 | 是否有同类协议经验（AMM/借贷/桥/稳定币等） |
| 历史漏洞密度 | 双效应：可挖性信号（同类协议历史漏洞多=可挖）+ 竞争/饱和（该项目历史漏洞多=可能已挖透）；综合给分 |

**产出**：`skills/P1-project-selection.md`。无输入时抓取 Immunefi Explore；有 CSV 时直接评分。输出 `projects/selection-result.md`。

**CSV 格式**：`name,url,chain,notes`（扩展列 tvl,max_bounty,total_paid,last_updated 可选）。支持多平台来源（Immunefi、HackerOne 等）。

---

### Phase 3: P1.2 立项采集 Skill (T-003) ✅ 已完成

**复杂度**: Medium  
**预估**: 1 天  
**依赖**: T-001

| 步骤 | 动作 | 产出 |
|------|------|------|
| 3.1 | 定义 project-intake.md 模板 | 项目摘要、Immunefi 信息、scope、定级、赏金、关键链接 |
| 3.2 | 定义 source-inventory.csv 格式 | url, type, version/hash, collected_at |
| 3.3 | 定义 contract-map.json 格式 | address, chain, repo_path, version |
| 3.4 | 编写采集 Prompt | 输入：URL 或粘贴的页面内容；输出：填充上述三文件 |
| 3.5 | 创建 Skill 文件 | `skills/P1.2-project-intake.md` |
| 3.6 | 创建 projects/<id>/ 目录约定 | 立项包存放位置 |

**质量门禁**: 每条关键信息需 source_url；代码版本需 commit hash/tag。

**扩展**：P1.2 含扩展抓取（默认开启，上限 6 个扩展 URL），按资料完备清单有界抓取。

---

### Phase 4: P1.3～P1.5 建模 Skills (T-004) ✅ 已完成

**复杂度**: Medium  
**预估**: 1 天  
**依赖**: T-003

| 步骤 | 动作 | 产出 |
|------|------|------|
| 4.1 | P1.3 Claims 提取 Prompt | 输入：白皮书/文档/注释；输出：Claim #1, #2, ... |
| 4.2 | P1.4 路径建模 Prompt | 输入：协议材料；输出：Mermaid 或文本描述的正常/边界路径、状态转移、资产流 |
| 4.3 | P1.5 Guarantees 建模 Prompt | 输入：Claims；输出：Hard Guarantees、Invariant 列表、可测试形式 |
| 4.4 | 创建 Skill 文件 | `skills/P1.3-claims-extraction.md`, `P1.4-path-modeling.md`, `P1.5-guarantees.md` |
| 4.5 | 定义输出文件约定 | `design-claims.md`, `behavior-paths.md`, `hard-guarantees.md` |

**可合并**: 三个 Skill 可放在一个 `skills/P1-modeling.md` 中，分章节调用。

---

### Phase 5: P1.6 Gate Review (T-005) ✅ 已完成

**复杂度**: Low  
**预估**: 0.5 天  
**依赖**: T-004

| 步骤 | 动作 | 产出 |
|------|------|------|
| 5.1 | 定义 8 项检查清单 | 与 PRD P1.6 一致 |
| 5.2 | 编写检查 Prompt | 输入：交付件路径或内容；输出：逐项通过/不通过 + 缺失项 |
| 5.3 | 创建 Skill 文件 | `skills/P1.6-gate-review.md` |

**8 项清单**:
- [ ] project-intake.md（来源可追溯）
- [ ] source-inventory.csv
- [ ] contract-map.json
- [ ] Design Claims 清单
- [ ] 行为路径图（核心/边界路径）
- [ ] 术语表（角色、资产、权限、关键状态）
- [ ] 关系图（模块关系、调用关系、资产关系）
- [ ] Hard Guarantees 列表（含可测试形式）

---

## 三、Dependencies

```
T-001 (脚手架) ✅
  ├── T-002 (P1 选型) ✅ ──────────────────────────────────┐
  └── T-003 (采集) ✅ ────────────────→ T-004 (建模) ✅ ──→ T-005 (Gate Review) ✅
```

| 依赖 | 说明 |
|------|------|
| T-001 | 脚手架：目录、.env.example、README |
| T-002 | P1 项目选型；无输入时抓取 Explore，有 CSV 时直接评分 |
| T-003 | P1.2 立项采集；含扩展抓取 |
| T-004 | P1.3～P1.5 建模；Claims、路径、Guarantees |
| T-005 | P1.6 Gate Review；8 项检查清单 |

**执行顺序**: T-001 → T-002（选型）→ T-003（采集）→ T-004 → T-005 — 全部完成

---

## 四、Risks & Mitigation

| 风险 | 等级 | 缓解措施 |
|------|------|----------|
| AI 解析 Immunefi 页面格式变化 | Medium | 人工提供粘贴内容；后续可加简单解析脚本 |
| Skill 输出格式不稳定 | Low | 明确模板与示例；人工复核 |
| 立项包与建模产出格式不统一 | Low | 在 T-003、T-004 中定义固定模板 |
| 无代码导致难以自动化测试 | Low | MVP 接受人工验收；后续可加简单脚本校验 |

---

## 五、Complexity Assessment

| 任务 | 复杂度 | 理由 |
|------|--------|------|
| T-001 | Low | 纯目录与配置文件 |
| T-002 | Low | 单 Prompt + CSV 格式 |
| T-003 | Medium | 多输出格式、质量门禁 |
| T-004 | Medium | 三个子模块、输出格式多样 |
| T-005 | Low | 检查清单 + Prompt |

**总预估**: 3.5 天（与 04-task-breakdown 一致）

---

## 六、Out of Scope (本阶段不做)

- 多页爬虫、自动获取 Immunefi 全量项目列表（当前单次 fetch 首屏）
- Python/Node 独立脚本（除 .env.example 外）
- Foundry 配置、PoC 生成（T-006～T-010）
- OpenClaw 集成
- CI/CD、自动化测试

---

## 七、Confirmation

- [x] 目录结构（Phase 1）— 见上文
- [x] 选型条件 — 5 维度，见 Phase 2
- [x] Skill 以 Markdown 形式存放 `skills/`，含约束/边界/验证/使用 — 见 [skill-spec-template.md](./skill-spec-template.md)
- [x] 执行顺序 T-001 → T-002 → T-003 → T-004 → T-005 — 已采纳

**状态**：Phase 1 已完成。可进行端到端验证或进入 P2 执行阶段规划。
