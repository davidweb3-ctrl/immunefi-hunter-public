# 优先级矩阵

> 按 MoSCoW 或 RICE 对需求排序，用于 MVP 范围界定。

---

## MoSCoW 分类

| 级别 | 含义 | 本阶段范围 |
|------|------|------------|
| **Must** | 必须有 | MVP 必做 |
| **Should** | 应该有 | 首版尽量做 |
| **Could** | 可以有 | 后续迭代 |
| **Won't** | 本阶段不做 | 明确排除 |

---

## 需求优先级（已按评审结论与决策更新）

| 需求 ID | 描述 | MoSCoW | 理由 |
|---------|------|--------|------|
| P1.0 | Immunefi 抓取 | Should | 自动生成 projects.csv，当前环境支持 |
| P1.1 | 项目选型 | Must | 输入来自 P1.0 或手动 CSV |
| P1.2 | 立项采集 | Must | 人工 URL + AI 解析 |
| P1.3 | Claims 提取 | Must | AI Skill 可实现 |
| P1.4 | 行为路径建模 | Must | AI Skill 可实现 |
| P1.5 | 协议保证建模 | Must | AI Skill 可实现 |
| P1.6 | Gate Review | Must | 8 项检查清单 |
| P2.1 | 攻击点识别 | Must | AI Skill 可实现 |
| P2.2 | 假设生成 | Must | AI Skill 可实现 |
| P2.3 | Fork 验证 | Must | Cursor 内 AI 生成 PoC |
| P2.4 | 影响证明 | Must | AI 根据结果生成 |
| P2.5 | 提交与跟踪 | Should | 人工审批，AI 草稿 |
| P3.1 | 结案归档 | Should | 自动写入 |
| P3.2 | 知识沉淀 | Must | 含未提交/Rejected |
| P3.3 | 报告模板 | Should | Immunefi 对齐 |

---

## MVP 范围（基于 PRD 11.8 + 评审共识）

| 周次 | Must | Should |
|------|------|--------|
| 第 1 周 | P1.1（手动列表）, P1.2（人工 URL + AI） | 日报输出 |
| 第 2 周 | P1.3, P1.4, P1.5 | 自动生成假设 |
| 第 3 周 | P2.1, P2.2, P2.3（Cursor 内）, P2.4 | 验证报告 |
| 第 4 周 | P2.5 人工审批、提交流程 | 周报、告警 |
