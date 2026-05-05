# 架构评审报告

**评审对象**: Immunefi Bug Hunter MVP  
**评审日期**: 2026-02-27  
**评审角色**: Architect  
**输入**: docs/implementation-plan/, docs/requirements-analysis/

---

## 一、评审结论

| 维度 | 结论 | 说明 |
|------|------|------|
| 目录结构 | ✅ 通过，建议微调 | 结构清晰，建议补充 config/ 与 knowledge/ |
| Skill 模块划分 | ✅ 通过 | 与 PRD 三阶段对齐，边界清晰 |
| 数据流 | ⚠️ 需补充 | 接口格式已部分定义，建议增加 schema 约束 |
| OpenClaw 集成路径 | ⚠️ 需明确 | 当前为 Cursor 优先，OpenClaw 集成路径待细化 |

**总体**：架构设计合理，满足 MVP 目标。建议采纳下述改进项后再推进 T-002～T-005。

---

## 二、目录结构评审

### 2.1 当前设计

```
immunefi-hunter-2/
├── docs/
├── poc/
├── projects/
│   ├── projects.csv
│   └── <project-id>/
├── skills/
├── .env.example
└── README.md
```

### 2.2 优点

- **职责清晰**：docs 文档、poc 验证、projects 数据、skills 能力分离
- **可扩展**：`projects/<project-id>/` 支持多项目
- **与 PRD 一致**：符合「AI Skills 为主、最小化代码」决策

### 2.3 建议补充

| 建议 | 理由 |
|------|------|
| 增加 `config/` | 存放 Reward_Threshold、默认 RPC 等配置，便于后续 AI 调整 |
| 增加 `knowledge/` | P3.2 知识沉淀的存储目录，与 projects 分离 |
| 增加 `skills/README.md` | 说明各 Skill 的调用顺序与依赖 |

### 2.4 建议的完整目录结构

```
immunefi-hunter-2/
├── docs/
├── config/                  # 新增：配置
│   └── default.json        # Reward_Threshold、RPC 默认值等
├── knowledge/               # 新增：知识库（P3.2）
│   └── .gitkeep
├── poc/
├── projects/
├── skills/
│   └── README.md           # 新增：Skill 索引与调用顺序
├── .env.example
└── README.md
```

**决策**：config/ 与 knowledge/ 可在 T-005 完成后、进入执行阶段前补充，不阻塞当前 MVP。

---

## 三、Skill 模块划分评审

### 3.1 模块与 PRD 映射

| Skill | PRD 需求 | 输入 | 输出 | 依赖 |
|-------|----------|------|------|------|
| P1.1 | P1.1 选型 | projects.csv | selection-result.md | 无 |
| P1.2 | P1.2 采集 | URL + 粘贴内容 | project-intake, source-inventory, contract-map | 无 |
| P1.3 | P1.3 Claims | 立项包、文档 | design-claims.md | P1.2 |
| P1.4 | P1.4 路径 | 立项包、Claims | behavior-paths, glossary, relations | P1.3 |
| P1.5 | P1.5 Guarantees | design-claims | hard-guarantees.md | P1.3 |
| P1.6 | P1.6 Gate Review | 全部交付件 | gate-review-result.md | P1.4, P1.5 |

### 3.2 优点

- **单一职责**：每个 Skill 对应一个 PRD 需求
- **依赖明确**：P1.3～P1.6 形成线性链，P1.1、P1.2 可并行
- **约束/边界/验证**：skill-spec-template 已定义，可执行

### 3.3 风险与缓解

| 风险 | 缓解 |
|------|------|
| P1.4 输出 3 个文件，可能遗漏 | 在 Skill 内明确「必须输出 3 个文件」的约束 |
| P1.2 project-id 命名不统一 | 约定：`<protocol>-<chain>` 小写+连字符，如 `uniswap-ethereum` |
| Skill 间数据格式不一致 | 在 05-dependencies 中补充 JSON schema 或模板 |

### 3.4 建议

- 在 `projects/README.md` 中补充 **project-id 命名规范**
- 在 T-003 中定义 **project-intake.md 的 YAML frontmatter 或固定章节**，便于后续解析

---

## 四、数据流评审

### 4.1 当前数据流

```
projects.csv ──→ P1.1 ──→ selection-result.md
                              │
URL + 内容 ──→ P1.2 ──→ project-intake, source-inventory, contract-map
                              │
                              ├──→ P1.3 ──→ design-claims.md
                              │                  │
                              │                  ├──→ P1.4 ──→ behavior-paths, glossary, relations
                              │                  │
                              │                  └──→ P1.5 ──→ hard-guarantees.md
                              │
                              └──→ P1.6 ←── 全部交付件 ──→ gate-review-result.md
```

### 4.2 接口格式建议

**project-intake.md** 建议增加可解析结构，便于 P1.3～P1.5 消费：

```yaml
---
project_id: uniswap-ethereum
immunefi_url: https://...
scope_summary: ""
bounty_summary: ""
sources: []
---
# 项目摘要
...
```

**hard-guarantees.md** 建议固定格式，便于 P2.1 消费：

```markdown
## Guarantee #1
- 描述: ...
- 可测试形式: totalAssets >= totalLiabilities
- 来源: Claim #3
```

### 4.3 缺失的数据流

- **P1.1 → P1.2**：selection-result 中的「推荐项目」如何传递给 P1.2？建议：用户手动选择，或 selection-result 含 URL 便于复制
- **P1.6 → P2.1**：Gate Review 通过后，执行阶段如何获取立项包？建议：约定 `projects/<project-id>/` 为唯一入口，P2.1 读取该目录

---

## 五、OpenClaw 集成路径评审

### 5.1 当前状态

- **决策**：Agent 框架为 OpenClaw
- **MVP**：以 Cursor + AI Skills 为主，未实现 OpenClaw 集成
- **实现计划**：OpenClaw 集成在 Out of Scope

### 5.2 集成路径建议

| 阶段 | 动作 | 产出 |
|------|------|------|
| **Phase 1（当前）** | Cursor Skills 实现 P1.1～P1.6 | 可运行的 Markdown Skill 文件 |
| **Phase 2** | 将 Skill 转为 OpenClaw Tool/Skill 格式 | 可被 Agent 调用的 Tool |
| **Phase 3** | 编排 P1.1→P1.2→…→P1.6 的 Agent 流程 | 半自动/全自动准备阶段 |

### 5.3 为 OpenClaw 预留的设计

- **Skill 文件结构**：保持「约束、边界、输入、输出、验证」结构，便于转为 Tool 的 description 与 parameters
- **project-id 规范**：统一命名便于跨会话、跨 Agent 引用
- **输出路径**：固定 `projects/<id>/`，便于 Tool 读写

### 5.4 建议

- 在 `docs/implementation-plan/` 下新增 `openclaw-integration-roadmap.md`，记录 Phase 2～3 的集成步骤
- 当前实现时保持 Skill 的「Tool 友好」结构，避免与 OpenClaw 格式冲突

---

## 六、改进项汇总

| 优先级 | 改进项 | 时机 |
|--------|--------|------|
| P1 | 补充 project-id 命名规范 | T-003 实现时 |
| P1 | 定义 project-intake 可解析结构（YAML frontmatter） | T-003 实现时 |
| P2 | 增加 config/、knowledge/ 目录 | T-005 完成后 |
| P2 | 增加 skills/README.md（Skill 索引） | T-005 完成后 |
| P3 | 编写 openclaw-integration-roadmap.md | 进入执行阶段前 |

---

## 七、结论

**架构评审通过**。当前设计满足 MVP 目标，目录结构、Skill 划分、数据流清晰。建议采纳上述 P1 改进项后继续 T-002～T-005 实现；P2、P3 可在后续迭代完成。
