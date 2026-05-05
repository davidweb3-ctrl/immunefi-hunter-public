# Verification results（v1，最小改造模板）

> **用途**：标准化记录 P2.3 验证结果，并沉淀失败原因用于下一轮选题/假设回流。
> **使用**：复制到 `projects/<project-id>/verification-results.md`，每条假设验证后立即回填。

**项目**：`<project-id>`  
**更新**：`<YYYY-MM-DD>`

---

## 汇总

| 假设 | 结论 | 测试 / 证据 | 日期 |
|------|------|-------------|------|
| H1 | PASS / FAIL | | |
| H2 | PASS / FAIL | | |

---

## 失败分类（v1，最小改造）

| 假设 | fail_stage | root_cause_category | retryable | trigger_condition_for_retry |
|------|------------|---------------------|-----------|-----------------------------|
| H1 | | | yes/no | |
| H2 | | | yes/no | |

### 推荐枚举

- `fail_stage`：`precondition` / `config_validation` / `exploit_construction` / `impact_validation` / `scope_check` / `diff_check` / `source_gap`
- `root_cause_category`：
  - `precondition_not_reachable`
  - `economic_impact_insufficient`
  - `requires_privileged_role`
  - `out_of_scope_for_immunefi`
  - `likely_duplicate`
  - `likely_duplicate_or_no_material_delta`
  - `non_deterministic_unstable_poc`

---

## 说明

- PoC 目录：`poc/<project-id>-p0-verify/`  
- 关键日志 / 命令输出：`<填写路径>`  
- 是否进入 P2.4：`yes/no`
