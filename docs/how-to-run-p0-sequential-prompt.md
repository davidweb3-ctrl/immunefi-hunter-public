# 用 AI Prompt 依次执行完整 P0 流程

**结论**：不需要先实现新功能，用下面这一条 Prompt 即可；每次发送同一条，就会执行「下一个」项目的完整 P0，发 5 次即依次跑完 5 个。

---

## 1. 直接可用的 Prompt

在 Cursor Chat 中发送（项目根目录为工作区）：

```
请按「依次执行」跑完整 P0 流程：先运行 `python3 scripts/orchestrator.py plan --no-resume` 获取本次要执行的项目与 prompt，再按输出的 prompt 执行 P0 总调度（从 P1.2 立项采集到运行摘要），每步更新 state.json，遇可提交漏洞则停止等人工审阅。
```

- **第 1 次发送**：执行「本轮 5 个赚钱项目」里的第 1 个（或队列里当前下一个）的完整 P0。
- **第 2～5 次发送**：依次执行第 2、3、4、5 个，无需改 Prompt 内容。

---

## 2. 需要先具备的条件（无需新开发）

| 条件 | 说明 |
|------|------|
| **选型表** | `projects/selection-result.md` 里有「## 本轮 5 个赚钱项目」表，且表中有 5 个项目名 + 建议动作（完整 P0 / 轻量扫描）。若没有，先执行 P1 选型或手动在 selection-result.md 里加上该表。 |
| **编排器** | 已存在 `scripts/orchestrator.py`，且支持 `plan --no-resume`（当前代码已支持）。 |
| **P0 Skill** | 已存在 `skills/P0-orchestrator.md`，AI 会按其中流程执行 P1.2～运行摘要。 |

不需要再实现新功能；若已有上述文件，可直接用该 Prompt。

---

## 3. AI 实际会做的两步

1. **取下一个项目**  
   在项目根目录执行：  
   `python3 scripts/orchestrator.py plan --no-resume`  
   从 stdout 的 JSON 里解析出 `project_id` 和 `prompt`。

2. **跑完整 P0**  
   按解析到的 `prompt` 执行 P0 总调度（即 P0-orchestrator.md 的流程：P1.2 → … → 运行摘要），并在每步更新 `state.json`。

这样「依次执行」= 多次发同一条 Prompt，每次都会先 plan 出下一个项目再跑完该项目的 P0。

---

## 4. 和脚本方式的对应关系

| 方式 | 用法 |
|------|------|
| **脚本** | `./scripts/run.sh --no-resume`：每次运行会 plan 出下一个项目并启动 Agent 执行该 prompt。 |
| **纯 Prompt** | 上面那条 Prompt：由 AI 自己执行 `orchestrator.py plan --no-resume` 再执行得到的 prompt，效果等价于「依次执行下一个」的完整 P0。 |

两种方式二选一即可；不需要先实现额外功能，只要选型表和编排器在即可。
