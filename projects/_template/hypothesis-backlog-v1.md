# Hypothesis Backlog（v1，最小改造模板）

> **用途**：在保留现有 backlog 风格的前提下，补充可提交导向字段（可利用性、可受理性、重复风险、工时与优先级）。
> **使用**：复制到 `projects/<project-id>/hypothesis-backlog.md`，在 P2.2 生成后维护；进入 P2.3 前按 `priority_score` 取 Top-N。

**项目**：`<project-id>`  
**来源**：`attack-points.md`  
**生成时间**：`<YYYY-MM-DD HH:mm>`

---

## 假设列表（按优先级排序）

| ID | Preconditions | Trigger Path | Broken Guarantee | Impact | Priority | exploitability(0-5) | evidence_strength(0-5) | immunefi_acceptability(0-5) | duplicate_risk(0-5,低更好) | effort_hours | priority_score |
|----|---------------|--------------|------------------|--------|----------|---------------------|-------------------------|------------------------------|------------------------------|-------------|----------------|
| H1 | | | | | P0/P1 | | | | | | |
| H2 | | | | | P0/P1 | | | | | | |

> `priority_score` 建议：综合 exploitability、impact、evidence、acceptability，并对 duplicate_risk 与 effort 进行扣减。

---

## 执行顺序建议

1. **Top1**：`<H?>`（理由）  
2. **Top2**：`<H?>`（理由）  
3. 其余假设在前两条无信号时收窄或降级。

**Top-N 门槛（v1）**：默认仅将 `priority_score` 前 N 条送入 P2.3；且 `immunefi_acceptability <= 2` 的假设仅在有强证据时例外进入。  
**预算提醒**：参考 `state.json` 中 `max_hypotheses` 与 `max_hours`。

---

## P2.3 结案回填

| ID | 结论 | 证据 | root_cause_category（若 FAIL） |
|----|------|------|-------------------------------|
| H1 | | | |
| H2 | | | |
