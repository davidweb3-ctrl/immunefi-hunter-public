# 需求澄清决策与讨论

> 基于多 Agent 评审的待澄清项，人工决策记录与方案讨论。

---

## 一、已澄清决策

| 序号 | 问题 | 决策 | 状态 |
|------|------|------|------|
| 1 | 主语言 | **混合**：流程部分在 Python 与 Node 间选择，见下文对比 | 已澄清 |
| 2 | Agent 框架 | **OpenClaw** | 已澄清 |
| 3 | Reward_Threshold 基准 | **20 USD/h**，调整逻辑由 AI 实现 | 已澄清 |
| 4 | Immunefi 数据来源 | **以官方为准**，实现方式选**最容易、维护成本最低** | 已澄清 |
| 5 | 知识库是否包含未提交/Rejected 漏洞 | **包含**，用于后续提交决策 | 已澄清 |
| 6 | MVP 实现方式 | **AI Skills 为主 + 人工辅助 + 最小化代码**，可行性见下文讨论 | 已澄清 |
| 7 | P2.3 PoC 实现方式 | **方式一**：Cursor 内 AI 生成→运行→迭代；MVP 仅需支持在 Cursor 内运行 | 已澄清 |

---

## 二、Python vs Node：流程部分选型对比

流程部分指：P1.1 选型、P1.2 采集、P1.3～P1.5 建模、P2.1～P2.2 识别与假设、P3.2 知识归档等**非 Solidity** 逻辑。

| 维度 | Python | Node.js |
|------|--------|---------|
| **LLM 集成** | LangChain、LlamaIndex 成熟，OpenAI/Anthropic SDK 完善 | 有 LangChain.js，生态略弱 |
| **爬虫/HTTP** | requests、BeautifulSoup、Playwright 成熟 | axios、cheerio、Puppeteer 成熟 |
| **数据处理** | pandas、JSON 处理强，适合 CSV/结构化数据 | 原生 JSON 好，复杂分析需额外库 |
| **与 Foundry 集成** | 需 subprocess 调用 forge/cast | 同上，无本质差异 |
| **与 OpenClaw 集成** | OpenClaw 偏 Python 生态 | 需确认 OpenClaw 对 Node 支持 |
| **部署/运行** | 需 Python 环境，依赖管理 pip/poetry | 需 Node 环境，npm/pnpm |
| **Cursor/ECC 生态** | ECC 有 Python skills、hooks 多为 Node | ECC hooks 已用 Node，规则有 TS |
| **单人开发效率** | 快速原型、数据处理脚本友好 | 全栈统一、与前端/工具链同栈 |

**建议**：
- 若 **OpenClaw 以 Python 为主**：流程部分用 **Python**，与 Agent 框架一致。
- 若希望 **与 Cursor/ECC 同栈、减少环境切换**：流程部分用 **Node**，hooks/scripts 可复用。
- **折中**：核心采集与建模用 Python（LLM/数据处理强），与 Cursor 交互的 hooks、简单脚本用 Node。

---

## 三、Immunefi 数据实现方式（决策 4 细化）

**原则**：以官方为准，实现方式最容易、维护成本最低。

**更新（v1.2）**：当前环境支持 mcp_web_fetch，项目列表可**自动抓取**。

| 数据需求 | 官方来源 | 实现方式 | 维护成本 |
|----------|----------|----------|----------|
| 项目列表 | immunefi.com/explore | **P1.0 自动抓取**（mcp_web_fetch）或手动 CSV | 低 |
| Scope / 赏金规则 | 各项目 bounty 页 | 人工录入 + AI 辅助解析页面 | 中：每项目不同 |
| 合约地址 | 项目文档 / 区块浏览器 | 人工 + 文档解析 | 低 |

**建议**：
- **MVP**：项目列表用 **P1.0 Skill 自动抓取** Immunefi Explore，输出 projects.csv；或手动维护。
- **P1.0 抓取**：单次获取首屏项目（约 10-20 个）；页面分页时需扩展。
- **后续**：若 Immunefi 提供 API 或 RSS，再切换为官方数据源。

---

## 四、Reward_Threshold 调整逻辑（决策 3 细化）

**基准**：20 USD/h。

**AI 实现调整的思路**：
- 输入：历史提交结果（Accepted/Rejected）、实际奖励、投入工时。
- 输出：建议的 Reward_Threshold 或安全系数（1.5～2.0）。
- 规则示例：若近期 Rejected 比例高，可提高阈值；若 ROI 持续 >2，可适当降低以扩大提交面。

**实现形式**：可在知识沉淀模块（P3.2）中增加「ROI 与阈值分析」Skill，由 AI 根据历史数据给出建议，人工确认后更新配置。

---

## 五、MVP 方案讨论：AI Skills 为主 + 最小化代码

### 5.1 方案描述

- **AI Skills 为主**：将 P1.1～P3.3 各模块实现为 Cursor/Claude 的 **Skill**（如 SKILL.md），通过自然语言调用，由 AI 执行逻辑。
- **人工辅助**：人工提供输入（如项目 URL、确认采集结果）、执行关键决策（如是否提交）。
- **最小化代码**：少写或几乎不写独立运行的程序，主要依赖 AI + 现有工具（浏览器、Foundry、编辑器）。

### 5.2 可行性分析

| 维度 | 评估 | 说明 |
|------|------|------|
| **P1.1 选型** | ✅ 可行 | Skill 输入项目列表，AI 按 5 维度评分排序，输出 Markdown 表格 |
| **P1.2 采集** | ⚠️ 部分可行 | AI 可解析给定 URL 页面、总结 scope/赏金；但无法自动爬取多页、拉取仓库，需人工提供页面内容或链接 |
| **P1.3～P1.5 建模** | ✅ 可行 | 输入文档/代码片段，AI 提取 Claims、画路径图、生成 Guarantees，输出结构化文本 |
| **P2.1～P2.2 识别与假设** | ✅ 可行 | 输入保证与路径图，AI 生成假设列表与优先级 |
| **P2.3 Fork 验证** | ✅ AI 辅助 | AI 在 Cursor 内生成 PoC + 执行 `forge test` + 迭代修复；MVP 仅需 Cursor 内运行 |
| **P2.4 影响证明** | ✅ 可行 | AI 根据验证结果计算影响、写说明 |
| **P2.5 提交** | ⚠️ 人工为主 | 提交动作必须人工；AI 可生成报告草稿、检查清单 |
| **P3.1～P3.2 归档与知识** | ✅ 可行 | AI 按模板生成归档、知识条目，写入 Markdown/JSON |

### 5.3 优势

- **启动快**：无需搭建 Python/Node 项目，直接写 Skill 即可。
- **迭代快**：改 Skill 比改代码成本低。
- **与 Cursor 深度集成**：在 IDE 内完成大部分流程。
- **验证假设成本低**：先跑通流程，再决定哪些需要自动化代码。

### 5.4 劣势与边界

- **P1.2 采集**：无法自动遍历 Immunefi 全站，需人工提供目标 URL 或粘贴页面内容。
- **P2.3 Fork 验证**：需 Foundry 环境；MVP 由 AI 在 Cursor 内生成并运行 PoC，无需独立脚本。
- **可复现性**：Skill 执行依赖模型与 prompt，相同输入可能产生不同输出，需人工复核。
- **规模化**：多项目并行、定时任务，纯 Skill 难以支撑，需引入脚本或 Agent 编排。

### 5.5 结论与建议

**结论**：方案**部分可行**，适合作为 **MVP 验证流程**，但无法完全替代代码。

**建议落地方式**：

1. **MVP 第 1～2 周**：以 AI Skills 为主实现 P1.1、P1.3～P1.5、P2.1～P2.2、P2.4、P3.1～P3.2；P1.2 采用「人工提供 URL + AI 解析」；P2.3 采用「Cursor 内 AI 生成 PoC + 运行 forge test + 迭代修复」。
2. **MVP 第 3～4 周**：根据使用体验，将高频、稳定的步骤（如 P1.2 的重复解析、P2.2 的假设格式化）沉淀为**最小脚本**（Python 或 Node），Skill 负责编排与调用。
3. **后续**：在 OpenClaw 中把 Skill 封装为 Tool，由 Agent 编排，逐步增加自动化比例。

**边界**：P2.3 的 PoC 必须可运行、可复现；MVP 由 AI 在 Cursor 内生成并执行，无需独立部署。

---

## 六、P2.3 PoC 实现方式（决策 7 细化）

### 6.1 采用方式一：Cursor 内 AI 生成 → 运行 → 迭代

**决策**：P2.3 Fork 验证采用「方式一」，MVP 版本**仅需支持在 Cursor 内运行**即可。

### 6.2 MVP 范围

| 项目 | MVP 要求 |
|------|----------|
| **运行环境** | 仅在 Cursor IDE 内，AI 通过终端执行 `forge test` |
| **无需** | 独立 CLI、CI 集成、远程 Agent、多环境适配 |
| **前置条件** | 本机已安装 Foundry、配置 RPC URL（.env） |

### 6.3 工作流

```
P2.2 漏洞假设（输入）
    ↓
用户在 Cursor Chat 中发起 PoC 请求（含假设、合约路径）
    ↓
AI 生成 Foundry 测试文件（test/*.t.sol）
    ↓
AI 执行 forge test --match-test <test_name>
    ↓
失败 → AI 分析错误 → 修改 PoC → 重跑
成功 → 输出 evidence（状态、日志、资金影响）
    ↓
P2.4 影响证明
```

### 6.4 目录约定（MVP）

每个目标项目的 PoC 放在独立目录，便于管理：

```
poc/
  <protocol>-<issue>-<severity>/
    test/
      Exploit.t.sol      # PoC 测试
    foundry.toml        # Fork 配置
    .env.example        # RPC_URL 等
    README.md           # 复现步骤
```

### 6.5 Prompt 模板（供 Cursor 使用）

用户可直接在 Chat 中粘贴：

```
根据漏洞假设生成 Foundry PoC 并在 Cursor 内运行验证。

【假设】
- 目标合约：[合约路径或地址]
- 攻击路径：[步骤描述]
- 预期破坏：[状态/资产变化]

请：
1. 在 poc/<protocol>-<issue>-<severity>/ 下创建测试
2. 使用 vm.createSelectFork  fork 主网（RPC 从 .env 读取）
3. 实现攻击步骤并添加 assert 验证
4. 运行 forge test，若失败则根据错误修复并重跑
5. 成功后输出：复现步骤、Gas 消耗、资金影响
```
