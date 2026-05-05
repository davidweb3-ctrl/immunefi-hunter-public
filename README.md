# Immunefi Bug Hunter

面向 Immunefi 平台的漏洞猎人工程系统。基于「协议保证破坏」方法论，通过 AI Skills 实现从项目选型到知识沉淀的流程。

---

## 目录结构

```
immunefi-hunter-public/
├── docs/                    # 文档
│   ├── PRD-Immunefi-Bug-Hunter.md
│   ├── requirements-analysis/
│   └── implementation-plan/
├── poc/                     # 本地 PoC 输出占位；公开版不包含真实 PoC
├── projects/                # 本地项目数据占位；公开版只保留模板
│   ├── _template/          # 项目运行模板
│   └── selection-scorecard-template.md
├── skills/                  # AI Skills（Prompt 文件）
│   ├── README.md            # Skill 索引与调用顺序
│   ├── P1-high-hit-selector.md   # 高命中率选题（唯一选题器）
│   ├── P1.2-project-intake.md
│   ├── P1.3～P1.6 ...       # 准备阶段
│   └── P2.1～P2.5 ...       # 执行阶段
├── .env.example
└── README.md
```

---

## 前置条件

- **Cursor IDE**：用于运行 AI Skills
- **Cursor Agent CLI**（推荐）：终端自动化需要，安装：`curl https://cursor.com/install -fsSL | bash`
- **Foundry**（可选）：P2.3 PoC 验证时需 `forge`、`anvil`
- **RPC**：主网 Fork 需配置 `MAINNET_RPC_URL`

---

## 使用方式

1. 复制 `.env.example` 为 `.env`，填写 RPC URL 和 `CURSOR_API_KEY`。
2. **`run.sh` 会自动 `source` 仓库根目录的 `.env`**（若文件存在），一般**不必**在终端里先手动 `source .env`。仅在直接敲 `agent`、跑 Python 编排器等**不经过脚本**时，才需要自己加载环境变量。
3. **新系统（高命中率选题器）**：
   - **从选题开始**：在 Cursor Chat 发送「请执行 P1 高命中率选题…」（完整 Prompt 见 [skills/README.md](skills/README.md)）。
   - **终端执行**：`./scripts/run.sh --project <id>` 可按指定项目进入 P0 编排流程；`projects/selection-result.md`、项目目录和 PoC 目录均为本地生成，不在公开仓库跟踪。
   - **只跑指定项目**：`请执行 P0 总调度。目标项目：<id>。从 P1.2 立项采集开始执行。`
4. 各 Skill 的约束、边界、验证见 `skills/` 目录，**如何开始**见 [skills/README.md 第三小节](skills/README.md)。

---

## 公开安全边界

这个仓库可以公开展示的是方法论、编排脚本、AI Skill、脱敏后的流程文档和可复现的工程结构。以下内容默认只留在本地，不进入公开版本库：

- `.env`、RPC URL、Cursor API Key、私钥、token 等任何凭据。
- `poc/**/out/`、`poc/**/cache/`、`poc/**/lib/`、`broadcast/`、`node_modules/` 等构建产物和第三方依赖。
- `logs/*.log`、临时 stderr、自动化运行原始日志。
- 仍处于验证中的真实项目细节、未披露漏洞线索、未确认影响范围的原始证据。

公开材料只表达可验证的工作方式和已经脱敏的结果；任何可用于复现未披露漏洞的细节，必须在确认合规后再单独整理为公开案例。

---

## 流程概览

```
P1 高命中率选题（硬排除 + 100 分打分）→ selection-result.md
    → P1.2 立项采集 → P1.3～P1.5 建模 → P1.6 Gate Review
    → P2.1 攻击点识别 → P2.2 假设生成 → P2.3 Fork 验证 → P2.4 影响证明 → P2.5 提交草稿（人工确认）
```

详见 [skills/README.md](skills/README.md) 的 Skill 索引与 Prompt 模板。

---

## 相关文档

- [PRD](docs/PRD-Immunefi-Bug-Hunter.md)
- [需求分析](docs/requirements-analysis/README.md)
- [实现计划](docs/implementation-plan/MVP-Phase1-T001-T005.md)
- [Skill 规范](docs/implementation-plan/skill-spec-template.md)
- [项目筛选打分表模板](projects/selection-scorecard-template.md)
- [Duplicate / Known issues 矩阵模板](projects/_template/duplicate-matrix.md)
