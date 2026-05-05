# 发现概率监控 — 项目指标卡

> **复制到** `projects/<project-id>/discovery-metrics.md`，随 P0 更新；**结案时**填底部快照。  
> **说明**：用于记录单个项目从选题到验证的过程质量、信号强度和复盘指标。

**project_id**：`<填写>`  
**开始时间**：`<ISO 或 YYYY-MM-DD>`  
**execution_mode**：`full_p0` / `light_scan` / …

---

## 1. 结构层（领先，P1.4 前尽量填完）

| 指标 | 值或说明 |
|------|----------|
| I1 Solidity+可 fork 占比（主观 1–5） | |
| I2 Scope 地址/版本可核对 | 是 / 否 |
| I3 duplicate-matrix.md 已完成闸门 | 是 / 否 |
| I4 Primacy/多安全层已书面初判 | 是 / 否 / 不适用 |
| I5 工程就绪（RPC、构建） | 是 / 否 |

**结构层备注**（可选）：

---

## 2. 过程层（领先，随进度更新）

| 事件 | 时间戳 | 备注 |
|------|--------|------|
| P1.3 完成 | | |
| duplicate-matrix 初版完成 | | |
| 首次 forge test / 脚本级验证（证实或证伪任一 Top 假设） | | |
| P1.6 Gate 结论 | PASS / FAIL / … | |
| P2.2 假设总数 N | | |

**距 started_at 到「首次验证」的小时数**：`<自动或手算>`（对应分析机制 **P2**）

---

## 3. 漏斗层（从 state.json 或产物摘录）

| 项 | 数值 |
|----|------|
| 攻击点条目数（估） | |
| 假设总数 | |
| 进入 P2.3 验证的假设数 | |
| 判定为可提交（或已草稿）的假设数 | |

---

## 4. 结果层（滞后，结案填）

| 项 | 内容 |
|----|------|
| O1 提交数 / 最高严重级别 | |
| O2 平台状态 | 未提交 / Submitted / Paid / Invalid / Duplicate / Mediation / … |
| O3 started_at → 首次提交（天数） | |
| exit_reason（与 state.json 一致） | |

---

## 5. 合成视图（自评）

- [ ] **过程健康度**：绿 / 黄 / 红
- **一句话复盘**（方法、非借口）：

---

## 6. 结案快照（项目 closed 时必填）

```yaml
# 便于月度 cohort 复制
project_id:
mode:
i3_duplicate_matrix_done: true|false
hours_to_first_verification:
hypotheses_total:
hypotheses_submittable:
exit_reason:
outcome_tier: S0|S1|S2|S3  # 见 analytics 文档「成功定义」
```
