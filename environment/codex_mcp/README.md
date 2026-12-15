# Antigravity App（Windows）连接本机 Codex CLI（`2479767779/antigravity-codex-mcp`）

本目录提供 Windows 下在 **Antigravity App** 中一键接入 [`2479767779/antigravity-codex-mcp`](https://github.com/2479767779/antigravity-codex-mcp)（Codex Console + `codex-autopilot` Hook）的安装与验收脚本，配合本仓库根目录的 [`.agents/rules/AGENTS.md`](../../.agents/rules/AGENTS.md) 实现：

- **Carbon / Antigravity 作为大脑**：只读必要文件、拆解方案与边界，降低高成本模型回合与 Token 消耗；
- **本机 Codex CLI 作为执行器**：直接复用你本机 `codex login` 登录的 **ChatGPT 账号订阅额度**（无需配置 OpenAI API Key）；
- **等效 `--yolo` 非交互执行**：默认启用 `CODEX_MCP_DEFAULT_SANDBOX="danger-full-access"` 与 `CODEX_MCP_APPROVAL_POLICY="never"`，由 `antigravity-codex-mcp` 在 `codex exec` 中透传 `-s danger-full-access -c approval_policy="never"`，避免非交互执行卡在审批弹窗；
- **待检验程序交付给用户决定**：Codex 执行完后返回简短状态、`git diff --stat` 与 `thread_id`，由你选择直接验收或再交由 Antigravity 复核。

---

## 1. Windows 前置条件

1. 已安装 **Git** 与 **Node.js `>= 20`**（PowerShell 中 `node --version` 可查）。
2. 已安装并登录 **OpenAI Codex CLI**：
   ```powershell
   npm install -g @openai/codex
   codex --version
   codex login
   codex login status
   ```
   > 确认 `codex login status` 显示已登录你的 ChatGPT 账号，这样调用 Codex 会消耗你的 ChatGPT/Codex 订阅额度，而不需要填写 API Key。

---

## 2. 一键安装与配置（Windows PowerShell）

在 `Cfd` 仓库根目录打开 PowerShell 执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\environment\codex_mcp\setup_windows.ps1
```

脚本会自动完成：
1. 克隆（或更新）`2479767779/antigravity-codex-mcp` 到 `%USERPROFILE%\.antigravity-tools\antigravity-codex-mcp`；
2. 自动绕过上游 `package-lock.json` 中 `registry.npmmirror.com` 在 npm 12+ 下可能触发的 `EALLOWREMOTE` 报错，干净安装依赖并打包单文件控制台 `dist\console.html`；
3. 向 `%USERPROFILE%\.gemini\config\mcp_config.json` 注册 `codex` MCP 服务（**保留你已有的其他 MCP 配置**），默认写入：
   - `CODEX_MCP_DEFAULT_SANDBOX = "danger-full-access"`
   - `CODEX_MCP_APPROVAL_POLICY = "never"`
4. 将 `codex-autopilot` `PreInvocation` Hook 插件安装到 `%USERPROFILE%\.gemini\config\plugins\codex-autopilot\`；
5. 运行上游 29 项单元测试校验安装完整性。

常用可选参数：

```powershell
# 更保守模式：仅允许 Codex 写入当前工作区（仍然免审批，不弹窗卡死）
powershell -ExecutionPolicy Bypass -File .\environment\codex_mcp\setup_windows.ps1 -Sandbox workspace-write

# 仅注册 MCP，不安装全局 codex-autopilot 自动派工 Hook 插件
powershell -ExecutionPolicy Bypass -File .\environment\codex_mcp\setup_windows.ps1 -SkipPlugin

# 卸载（仅移除 codex MCP 条目与 codex-autopilot 插件，不影响其他 MCP）
powershell -ExecutionPolicy Bypass -File .\environment\codex_mcp\setup_windows.ps1 -Uninstall
```

---

## 3. 在 Antigravity App 中启用

1. 打开 **Antigravity App**，点击右上角 **Additional Options (`...`) > MCP Servers**，刷新/重载 `codex`。
2. 从右侧辅助面板的 **`+`** 菜单或左侧导航栏打开 **Codex Console**。
3. 在 **Codex Console** 中：
   - 开启 **Auto-Delegate**；
   - 建议将作用域设为 **仅指定目录（Whitelist）**，添加你信任的本地仓库目录（例如 `Cfd` 与你的科研工程目录）；
   - 如需临时限制权限，可直接在控制台把 `sandbox` 从 `danger-full-access` 切到 `workspace-write`。

---

## 4. 一键实测 `codex --yolo` 与 MCP 调用

在 `Cfd` 仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\environment\codex_mcp\test_codex_yolo.ps1
```

该测试会依次验证：
1. `antigravity-codex-mcp` 安装与 `dist\console.html` 完整性；
2. `%USERPROFILE%\.gemini\config\mcp_config.json` 中 `codex` 条目与 `danger-full-access` + `never` 参数；
3. **直接调用本机 `codex exec --yolo`**（在临时目录执行无副作用极简测试，验证 `--yolo` 标志与 ChatGPT 登录态）；
4. **通过 Stdio MCP 客户端实际调用 `codex_start`**（继承默认 `danger-full-access` + `never`，验证 Antigravity → MCP → Codex 全链路跑通并返回 `MCP_YOLO_OK`）。

如只想离线验证本地配置和 MCP 协议（不消耗 Codex 次数），可加 `-Mock`：

```powershell
powershell -ExecutionPolicy Bypass -File .\environment\codex_mcp\test_codex_yolo.ps1 -Mock
```

---

## 5. 关于 `--yolo` 与 `antigravity-codex-mcp` 参数的说明

- 在 Codex CLI（实测 `0.177.4`）中，`codex --yolo` / `codex exec --yolo` 是 `--dangerously-bypass-approvals-and-sandbox` 的别名，含义为 **全权限沙箱（`danger-full-access`）+ 免审批（`approval_policy="never"`）**。
- `2479767779/antigravity-codex-mcp` 在调用 `codex exec` 时默认传递 `-s danger-full-access -c approval_policy="never"`，效果与 `--yolo` 等价，且支持随时在 **Codex Console** 中热切换回 `workspace-write` 或 `read-only`。
- 本仓库为公开仓库，所有本机凭据、路径和运行状态均保存在 `%USERPROFILE%\.gemini\config\` 与 `%USERPROFILE%\.codex\`，不会提交到 Git。
