# 验收标准

> 每项需求/任务的 Done 条件。用于开发完成后的自检与验收。

---

## 验收检查清单模板

| 需求/任务 | 验收项 | 通过条件 | 状态 |
|-----------|--------|----------|------|
| P1.1 | 输出排序列表 | 含评分、理由、5 维度 | ☐ |
| P1.2 | project-intake.md | 来源可追溯、版本可复现 | ☐ |
| P1.2 | source-inventory.csv | 含 URL、hash、时间 | ☐ |
| P1.2 | contract-map.json | 含地址、链、路径、版本 | ☐ |
| ... | | | |

---

## 准备阶段验收（已按评审更新）

| ID | 验收项 | 通过条件 |
|----|--------|----------|
| P1.0 | Immunefi 抓取 | projects.csv 含至少 1 个项目；URL 有效；格式正确 |
| P1.1 | 选型输出 | 有排序列表，含评分与理由；输入来自 P1.0 或手动 |
| P1.2 | 立项包 | project-intake.md、source-inventory.csv、contract-map.json 完整 |
| P1.6 | Gate Review | 8 项交付件全部通过 |
| P1.6 | 来源可追溯 | 每条关键信息有 source_url 或 source_doc |
| P1.6 | 版本可复现 | commit hash / tag / 部署区块 |

---

## 执行阶段验收（已按决策更新）

| ID | 验收项 | 通过条件 |
|----|--------|----------|
| P2.3 | Fork 验证 | PoC 在 Cursor 内可运行；`forge test` 通过；复现步骤可执行 |
| P2.3 | PoC 目录 | poc/<protocol>-<issue>-<severity>/ 结构符合约定 |
| P2.4 | 影响证明 | 3 问有明确回答 |
| P2.5 | 提交条件 | 可复现 + 有经济影响 + 在 scope；Reward_Threshold 20 USD/h 基准 |

---

## 收尾阶段验收

| ID | 验收项 | 通过条件 |
|----|--------|----------|
| P3.2 | 知识条目 | 8 字段完整、按经济模型索引；含未提交/Rejected |
| P3.3 | 报告格式 | 符合 Immunefi 必填字段 |
