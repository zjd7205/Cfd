# carbon2 — GPT 关键词压缩 / Neon 取证调度 / Carbon 只做策略

> 版本：2.2｜2026-12-14｜规范：`zjd7205/Cfd` · `main:carbon2.md`  
> 用途：以后用户说「按 carbon2 生成 Prompt」，GPT 默认生成**两段分开的简短 Prompt**：先给 Neon 做资料接入、Codex 委派和事实包；用户**手动切换**为 Carbon 后，只做研究策略，不执行。适用于多个 GitHub 仓库，不绑定 Cfd。

## 1. 固定分工与阶段门禁

默认流程：**GPT 压缩关键词 → Neon 接收目标/连接 GitHub 与数据 → Neon 委派 Codex 阅读、整理或执行授权任务 → Neon 核对事实并输出短证据包 → 用户手动切换 Carbon → Carbon 只给研究策略、假设和最小实验建议 → GPT 按需转成下一轮执行任务和独立验收**。

- **GPT**：把长任务压缩成 `目标 | 数据/仓库与版本 | 操作 | 禁区 | 验收 | 输出`；默认给 Neon 150–350 中文字的执行 brief，给 Carbon 100–250 中文字的研究 brief（必要数据表另计）。严格保留物理量、单位、版本、基线、容差、权限与停止条件。长材料只提供索引/已存在的任务文件，不整段贴入模型。
- **Neon**：负责在 AGY 接收用户资料、定位已授权 GitHub 仓库/分支、用工具确认数据可用性、调用 Codex MCP 取证或执行用户授权任务、核对版本与结果，整理 `FACT_PACKET`。可以按任务阅读必要的少量摘要/元数据，但不替 Carbon 做研究假设、因果推断或策略取舍。
- **Codex**：负责真正的大量文件阅读、PDF/图片/曲线数据提取、脚本计算、源码实现、自检和日志落盘（仅限明确授权范围）。图形分析优先可溯源的 CSV/原始数表，无法精确定量时如实注明；不要把图片猜值当实验值。回传结构化关键数据、来源与错误，不粘贴大段原文。
- **Carbon**：**仅在用户手动切换到 Carbon 时**，依据 Neon 的精简事实包和用户目标做科研/架构/优化策略判断，列出支持与反证、一个主方案（必要时备选）、最小可证伪对照和停止条件。**绝不在这轮执行任何工具调用**：不调用 Codex/GitHub MCP，不读长文件、不运行命令、不修改代码、不执行研究计算、不自动派工。证据不足时写出下一轮交 Neon/Codex 的补证需求，等待用户决定。
- **GPT**：不冒充已做独立验收；用户需要正式验收时，核对产物和原始证据后分开标注工程 PASS/FAIL/BLOCKED 与研究假设是否得到支持。

这套两阶段交接以**用户切换模型**为明确门禁，不依赖 AGY 自动帮用户切模型或隐含共享上下文。Neon 结束后应输出可复制的 FACT_PACKET；Carbon 如看不到这份包，必须由用户粘贴/引用已存文件，不能假定它读到了。

## 2. Neon 阶段：读取/连接/调用 Codex

1. 用 GitHub MCP 查询**当前账号已授权**的任意仓库元数据、小段必需文本和分支；不固定在 Cfd。远程仓库可读不等于已在本地存在。
2. 需要本地大型读取或执行时，先确认已存在、可访问的真实 `cwd`、输入版本与文件。不能凭空编造 Windows 路径，也不能把仅存在于远端的文件当成本机文件。
3. 使用 `codex_start`，提供 `cwd` 和 `wait_sec: 0`；收到 `job_id` 后用 `codex_wait(wait_sec: 10)` 分次查询，需要延续的工作用 `codex_resume` / `thread_id`。正式需续跑的任务不要设置 `ephemeral: true`。
4. 只读取证用 `sandbox: read-only`；写入默认 `workspace-write` 且须得到本轮授权。不要将已通过的 `danger-full-access` 联通测试当作一切任务默认免审许可。
5. 若出现**不支持模型、连接失败或超时**，保留原错误、job_id、配置项，停止科研取证；不得把错误误认成工作区重配置失败。优先恢复曾经实际调用成功的模型，避免在正式研究环节盲试。
6. Codex 有数据才能汇总：报告须注明数值、单位、定义、对照、来源及验证状态；样本不足不补编。Neon 只传事实、显式冲突与缺口，不做研究结论。

### Prompt 1 — GPT → Neon（可复制模板）

```text
按 carbon2，Neon 阶段：只负责资料接入、调用 Codex 和事实核对；不提出研究方案。
目标：<一句话目标>
来源：<repo@branch/commit + 本地 cwd 或已存在的 TASK/CSV/PDF 路径；未知则先核实>
任务：<定位/读取/提取/运行本轮允许的最小工作>
限制：<保护基线、只读或可改范围、权限、资源及停止条件>
调用：需要取证时用 codex_start(cwd=实际目录,wait_sec=0,sandbox=read-only)，codex_wait(wait_sec=10)；必要时续跑 thread_id。
结果：生成 FACT_PACKET（任务/版本、核心数字+单位+来源、已做/未做、测试、失败/冲突、证据路径、job_id/thread_id），默认≤500中文字。完整报告由 Codex 落盘，别把长日志/图片传给 Carbon。
若模型或 MCP 报错，先停止并仅报告原始错误；不进入科研取证。完成后等待用户手动切换 Carbon。
```

## 3. Carbon 阶段：仅策略，不执行

Carbon 只接收 Neon 的 FACT_PACKET + 当前目标，**默认不看原始数据全集**。它的职责是从已核实信息中判断下一轮怎么研究，不能把执行者声称「PASS」当作 GPT 独立验收，也不能在本轮发起工具调用。

### Prompt 2 — GPT → Carbon（可复制模板；参考旧的 `workflow/MULTI_MODEL_TASK.md`）

```text
按 carbon2，现为 Carbon 策略阶段。用户已从 Neon 手动切换模型。
输入：用户目标 + Neon 的 FACT_PACKET（必要时附少量已核验数据）；若缺少事实包，指出缺失，不自行搜索。
绝对禁止：调用 Codex/GitHub/终端等工具；读取完整源码/PDF/图片/日志；修改文件、做实验、执行计算、提交/推送。**本轮只给策略，不执行，也不委派执行**。
请用已验证事实/执行者声明/推断三类分开回答：
1. 目前进展和未解决问题；
2. 哪些假设支持/不支持/证据不足，关键依据与替代解释；
3. 一个最值得验证的主方案（必要时一个备选），写清针对的问题、物理/工程理由、最小对照、可否证条件、预计资源与停止条件；
4. 不足之处写成「下轮 Neon/Codex 补证字段」，形成一份简短的策略单，等待用户决定。
不要大段复述事实包，不要声称策略已实施。
```

**注意：** Neon 的事实包是索引，不替代原始证据；Carbon 的策略是建议，不等于已经有实验支持。允许用户跳过某一阶段，但不能在 Carbon 的「只策略」轮次中暗中执行。

## 4. Neon → Carbon 的压缩证据接口

```text
FACT_PACKET
TASK: <任务/问题>
SOURCE: <repo@branch/commit；数据版本、测点与参考来源>
STATUS: PASS / FAIL / BLOCKED / NOT TESTED（仅执行层）
DATA: <关键值、单位、定义、差值/对照、来源；没有则 N/A>
EVIDENCE: <日志/报告/CSV/图片路径或 GitHub 引用>
ISSUES: <已发现的冲突、未读取、证据缺口、是否需要反向核查>
WORK: <执行过的关键动作、测试/退出码、git diff --stat>
JOB: <job_id/thread_id>
END
```

默认≤500中文字符，必要数据表除外。长报告只保留路径索引；不得掩盖重要异常、残差问题或物理不一致。**编译成功 ≠ 物理收敛 ≠ 假设被证实**。

## 5. 已有联通证据和本轮模型故障

由用户提供的 AGY/Windows 运行报告，而非 GPT 独立实机测试：
- `codex --yolo` 在线执行曾返回 `YOLO_DIRECT_OK`；MCP 13 工具、`codex_start` 返回 `MCP_YOLO_OK`。
- AGY Local Carbon → Codex `codex_start(wait_sec=0)` + `codex_wait(wait_sec=10)` → `AGY_CODEX_SUCCESS`、退出码 0、有 thread_id。
- Local GitHub MCP 的 `search_repositories` / `list_branches` 已在用户报告中证明跨 `Cfd`、`nekRS-FSI` 和 `R37` 查询元数据（含私有仓库）；**跨仓库写入、push、PR 合并未验证**。
- 后续将 CLI 与 Codex Console 的默认模型改为 `gpt-6.3-astra`，用户运行 `codex_start` 返回：`The 'gpt-6.3-astra' model is not supported when using Codex with a ChatGPT account.`；此错误证明当前模型配置不可用，不能归咎于项目工作区规则。用户此前 `gpt-6.2-astra` 可在线执行；是否恢复成功须下一次实际调用确认。
- 多次 WebSocket reconnect / HTTPS fallback 超时是独立网络症状，不能和模型拒绝混为一个故障。
- `carbon2.md` 在 GitHub 的更改**不会自动覆盖本机 AGY 全局规则**；对于本轮「Carbon 只做策略」，由明确的 Carbon Prompt 约束。若需要全局永久改变 AGY 规则，需另行同步到 Windows。

## 6. 保护与引用

未经用户本轮明确授权，不自动更改研究模型与实验口径、不删样本、不 push、合并、部署、启动正式长时 GPU 计算。公开仓库不存 Token、私有数据、登录信息、真实用户名/账户标识、本机绝对路径与机密实验文件。

需要详细科研验收定义可参照 `workflow/MULTI_MODEL_TASK.md`，但其旧版角色分工不覆盖本 `carbon2` 的 **Neon 取证 → 用户切换 → Carbon 仅策略** 门禁。GPT 以后需从 `main:carbon2.md` 获取最新版；无法核对时说明版本未确认。
