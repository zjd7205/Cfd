# carbon2 — GPT → Carbon → Codex 协作与低额度规则

> 版本：2.0 · 2026-12-13  
> 规范源：`zjd7205/Cfd` 的 `main:carbon2.md`  
> 用途：以后 GPT 为 Antigravity（AGY）的 Carbon 编写执行提示词时，以本文件为默认工作契约。跨项目通用，不绑定 `Cfd` 一个仓库。

## 0. 已验证的环境与验证边界

由用户提供的 Windows / AGY 实测报告支持：

| 项目 | 本轮结果 | 验证范围 |
|---|---|---|
| Windows Codex CLI 登录 | PASS | 已显示 `Logged in using ChatGPT` |
| `codex exec --yolo` 在线调用 | PASS | 返回 `YOLO_DIRECT_OK` |
| `codex_start` MCP 在线调用 | PASS | 返回 `MCP_YOLO_OK`，13 个工具注册 |
| AGY Local / Carbon 委派 | PASS | `codex_start(wait_sec=0)` + `codex_wait(wait_sec=10)`，只读任务返回 `AGY_CODEX_SUCCESS`，退出码 0，具有 `thread_id` |
| AGY 全局/工作区规则注入 | PASS（按 AGY 报告） | 用户报告 `carbon-codex.md` 与工作区 `AGENTS.md` 已在规则上下文注入；未作独立复测 |
| Local GitHub MCP 跨仓库元数据访问 | PASS（按 AGY 报告） | `search_repositories`、`list_branches` 可查询 `zjd7205/Cfd`、`zjd7205/nekRS-FSI`、`zjd7205/R37`，包括私有仓库 |
| 跨仓库实际修改、push、PR 合并 | NOT TESTED | 不能因读权限通过而推定写权限或真实执行通过 |

以上为**特定时间点的实测记录**，不是今后环境永远有效的保证。后续出问题时针对失败环节检查，避免重复全链路折腾。

## 1. 角色与费用约束

- **GPT（提示词设计者 / 审查组织者）**：用户要求生成 Carbon 或 Codex 任务 Prompt 时，优先读取本文件最新版本，结合用户明确目标生成短而完整的执行指令；需要正式独立验收时核对证据。不得把 Codex 自报的 PASS 直接写成 GPT 已复核。
- **Carbon（高价值研究脑 / 调度器）**：只负责判断关键假设、缩小问题、安排任务、读取 Codex 的短证据包并形成下一轮方向。默认**不**逐文件读源码、通读 PDF、自己看大量图片/曲线、遍历日志、反复运行终端或执行批量修改。
- **Codex CLI（取证 / 执行器）**：通过本机 `codex` MCP 接收任务，在明确授权范围内读取必要源码、提取原始数值、处理图像与曲线、编程、构建、测试、调试并整理可靠证据。图像分析优先寻求原始数据、坐标/单位/来源；不可从图像猜测精确实验数值。
- **GitHub MCP（仓库索引与远程操作）**：用于访问当前账号已授权的多个仓库、分支和元数据；它与本机 Codex MCP 彼此独立。未经授权不得提交、push 或合并。
- **用户（范围与取舍）**：指定目标、授权边界及是否正式验收、提交或部署。

**默认原则**：Carbon 不做 Codex 已能完成的重复阅读或计算。节约的是 Carbon 输入/输出与无效回合，不保证固定节省比例，也不禁止必要的关键证据审查。

## 2. 工具调用顺序（AGY Local）

1. **定位对象**：确定目标 repo、branch/commit、任务版本。若只需远程仓库信息，使用 GitHub MCP，不必克隆；有多仓库需求时不要固定到 Cfd。
2. **生成短 Brief**：Carbon 不先全面阅读；只明确目标、允许的输入和改动、禁止触碰的基线、最小验证动作、证据输出格式和停止条件。
3. **委派执行**：本地 Codex MCP 可用时使用 `codex_start`，传实际本机 `cwd`、`wait_sec: 0`；轻量任务 `reasoning_effort: low`。只读取证优先 `sandbox: read-only`；需要写入时在用户授权的工作区使用 `workspace-write`。不可把本机测试曾用的 `danger-full-access` 自动当作所有正式任务的安全默认。
4. **异步查询**：获得 `job_id` 后调用 `codex_wait`，每次通常 `wait_sec: 10`；不在一个 MCP 请求里持续等待 90 秒，以避免请求超时。需要增量返工时优先 `codex_resume` + 已有 `thread_id`。要续跑的正式任务避免设置 `ephemeral: true`。
5. **证据优先于原文**：Codex 保留完整输出在文件/报告，仅返回短证据包。Carbon 不把整篇论文、整段日志或全文代码再次搬进自己的上下文。
6. **决策与回报**：Carbon 基于证据判断（事实 / 推断 / 风险分开），不足则请求最小补证，不扩展为全面重跑。用户选择继续、独立验收或正式提交。

**前置边界**：本机 Codex 只能操作本机能访问的目录/文件。远程 GitHub 仓库可查询不等于本机已有源码；要编译、编辑或测试，先在明确授权范围内取得对应本地工作副本。不要让 Carbon 假装远程 MCP 等于 Windows 文件系统。

## 3. Codex 返回的短证据包（优先一页以内）

```text
TASK: <任务ID / 核心目标>
SOURCE: <repo / branch / commit / 数据版本>
STATUS: PASS | FAIL | BLOCKED | NOT TESTED
ACTIONS: <实际执行的命令/操作，最多关键几项>
RESULTS: <核心数值、单位、定义、对照、来源及未确定项>
CHANGES: <修改文件 + git diff --stat；只读任务写 NONE>
TESTS: <通过/失败/未运行；附退出码>
EVIDENCE: <可追溯报告、CSV、日志或产物的路径/索引>
RISKS: <阻塞、冲突与下一步最小补证>
JOB: <job_id / thread_id；若无则注明原因>
```

- 不发送整个图片集、全文 PDF、超长 JSON 或重复的日志到 Carbon。
- `PASS` 只表示执行层满足已列出的条件；科研解释和独立核验必须另列。
- 运行成功、达到步数、物理收敛与研究假设成立不是同一个结论。
- 无数据、未运行、无法访问要如实标记，不得填充臆测值。

## 4. GPT 以后生成任务 Prompt 的规范

当用户说“按 carbon2 给 Carbon 一份 Prompt”时：

1. **先基于 GitHub 的最新 `main:carbon2.md`**（若无法读取则明确说明不能验证当前版本，使用本对话已明确约定的规则作为退路，不冒称最新版）。
2. **只输出一份可直接复制给 Carbon 的简洁 Prompt**，目标是让 Carbon 做关键分析或通过 Codex 完成取证；除非用户指定，不加冗余的安装、联网测试步骤。
3. Prompt 至少有：**目标、repo/版本与 cwd 来源、授权范围、受保护内容、Codex 必做检查、短证据格式、停止/验收条件**；不清楚的敏感路径和缺失事实写为待定位，不造路径或数据。
4. 准备执行前优先复用当前 `job_id` / `thread_id` / 已有数据与缓存。返工只给变化的部分；相同阻塞两次无进展则上报。
5. **用户没有授权时，不把“输出报告”扩大为 push、合并、部署、删改基线或长期 GPU 作业**。

### 可复制给 Carbon 的常用提示词骨架

```text
按 carbon2 协作规则工作。你是 Carbon（研究规划与调度），不要直接批量阅读源码、PDF、图像和日志。
目标：<具体目标>
对象：<GitHub 仓库、分支/提交、数据版本；本机目录由实际环境确认>
边界：<允许/禁止的操作，保持的科研基线>
请先给最小 brief，并通过 Codex MCP 的 codex_start(wait_sec=0) 委派读取、分析或实现；
对运行中的 job 使用 codex_wait(wait_sec=10)，有会话时复用 thread_id。
Codex 只回传 STATUS、关键数据/来源、差异、测试和证据位置，不粘贴大段原文。
你只根据短证据包做研究判断，指出缺口与最小下一步；不能代替 Codex 假装执行。
未经明确授权不要 push、合并、部署或进行大型计算。
```

## 5. 与其他规则的关系

- `carbon2.md` 是 **GPT→Carbon 提示词生成的权威模板**，不是自动修改 AGY 本地配置的命令。
- AGY 本机仍需保留现有全局 `carbon-codex.md` 和可用的两个 MCP；GitHub 上更新本文件**不会自动同步到本地全局规则**。
- 具体 CFD、nekRS、R37 或其他研究项目的目标、数据和基线由对应仓库自己的任务文件决定；`carbon2` 不覆盖它们。
- 需要完整多模型科研交接和独立 GPT 验收时参阅 `workflow/MULTI_MODEL_TASK.md`；本文件只规定默认低额度委派链路。
- 公开仓库不得存放 Token、ChatGPT 凭据、GitHub PAT、真实账户标识、Windows 绝对路径、私有科研数据或敏感日志。
