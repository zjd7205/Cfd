---
trigger: manual
description: 'Legacy detailed Codex delegation guide; the root AGENTS.md is the always-on rule.'
---

# Antigravity + Codex MCP 协作与省额度规则

本规则适用于在 Antigravity（尤其是 Gemini 4 Carbon）中打开本仓库时的工作流，目标是在保证工程质量与可追溯性的前提下，把高成本推理集中在设计、边界判断与按需验收，把多文件编码、命令执行、构建测试和重复调试交给本机 `codex` MCP（复用本机 ChatGPT 账号已登录的 Codex CLI）。

本规则与 [`workflow/MULTI_MODEL_TASK.md`](../../workflow/MULTI_MODEL_TASK.md) 保持一致，不改变既有的科研口径、基线或公开仓库安全约束。

## 1. 角色分工（Carbon 大脑 + Codex 执行器）

- **Antigravity / Carbon（大脑，控制 Token 与回合消耗）**
  - 只读取与当前任务直接相关的少量关键文件、目录结构或短摘要，不遍历无关历史日志和大文件。
  - 负责澄清目标、设计方案、明确修改范围与验收标准，压缩生成精简、边界清晰的执行 brief 后交给 Codex。
  - **禁止**在已连接 `codex` MCP 的情况下，亲自逐文件进行多文件长代码编辑、反复试错编译/跑测或长时间陪跑日志。
- **本机 Codex CLI（执行器，通过 `codex` MCP 调用）**
  - 所有实质性代码修改、脚本编写、构建编译、单元测试/集成测试、局部 debug 与批量文件操作，优先通过 `codex` MCP Server 的工具执行：
    - `codex_start`：派发新任务（显式传 `cwd`，其余权限默认继承 Codex Console 设置：`sandbox="danger-full-access"`、`approval_policy="never"`，即等效 `codex --yolo`；若用户要求保守模式则在控制台切为 `workspace-write`）。
    - `codex_wait`：若任务未在 `wait_sec` 内结束，按返回的 `job_id` 等待完成。
    - `codex_resume`：需要返工或补充修改时，使用同一 `thread_id` 续跑，避免重复传输上下文。
    - `codex_review`：需要独立只读审查时调用（默认 `read-only` 沙箱）。

## 2. 给 Codex 派工的短 Brief 规范

每次调用 `codex_start` 时，提示词应简短、可执行、包含明确边界：

1. **目标**：一句话说明要完成什么。
2. **范围与基线**：允许改动的文件/目录，以及禁止触碰的基线、历史数据或规则。
3. **验证动作**：需要 Codex 自检运行的命令或测试。
4. **回传要求**：只要求回传简短状态、改动文件列表、关键命令输出及未解决阻塞，避免回传大段无关日志。

## 3. 待检验程序的交付与验收选择权

Codex 执行完成后，Antigravity / Carbon 默认**先做轻量汇报**，把决定权交还给用户（除非用户在本轮指令中已明确要求立即深入复核）：

1. 给出简短完成状态与 `thread_id`（便于随时 `codex_resume`）。
2. 列出实际改动的文件摘要（`git diff --stat` / 关键输出）与 Codex 自检结果（明确区分“执行者声明”与“已核验事实”）。
3. 询问用户下一步：
   - **直接验收**（用户自行检查/运行结果），或
   - **提交给 Antigravity 复核验收**（由 Carbon / `codex_review` 逐项核对差异、口径与测试证据）。

## 4. 公开仓库安全与路径约束

- `zjd7205/Cfd` 为**公开仓库**：严禁将任何 API Key、PAT、ChatGPT/Codex 凭据、本机绝对路径、集群账号或私有科研数据写入仓库文件或 Git 提交。
- 所有本地配置与状态文件（如 `~/.gemini/config/mcp_config.json`、`~/.codex/`、`state.json`）均保留在用户本机目录，不得提交到仓库。
