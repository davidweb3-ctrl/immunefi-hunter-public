# 依赖与接口分析

> 模块间依赖、数据流、接口定义。

---

## 一、阶段间依赖

```
P1.1 选型 → P1.2 采集 → P1.3~P1.5 建模 → P1.6 Gate Review
    ↓
P2.1 攻击识别 → P2.2 假设生成 → P2.3 Fork 验证 → P2.4 影响证明
    ↓
P2.5 提交 或 P2.6 循环回 P2.1
    ↓
P3.1 归档、P3.2 知识沉淀
```

---

## 二、数据流（概要）

| 阶段 | 输入 | 输出 |
|------|------|------|
| 准备 | Immunefi 项目列表 | 立项包、Claims、路径图、Guarantees |
| 执行 | 立项包、Guarantees | PoC、影响证明、提交/循环 |
| 收尾 | 提交结果 | 归档、知识条目 |

---

## 三、接口定义（待细化）

### 立项包 → 建模模块

```json
// project-intake.md 结构
{
  "project_name": "",
  "immunefi_url": "",
  "scope": {},
  "bounty": {},
  "sources": []
}
```

### 建模输出 → 执行模块

```json
// Hard Guarantees 格式
{
  "id": "",
  "guarantee": "",
  "testable_form": "",
  "source_claim": ""
}
```

---

## 四、外部依赖（已按决策更新）

| 依赖 | 用途 | MVP 实现方式 |
|------|------|--------------|
| Immunefi 网站 | scope、赏金 | 人工提供 URL，AI 解析页面 |
| 项目列表 | P1.0/P1.1 | P1.0 自动抓取（mcp_web_fetch）或手动 CSV |
| 主网 RPC | Fork | .env 配置 RPC_URL |
| Foundry | PoC 验证 | 本机安装，Cursor 内执行 forge test |
| LLM API | 采集、假设、报告 | Cursor 内置 / 配置 |
