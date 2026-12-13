# carbon2 — GPT 关键词压缩 → Carbon 调度 → Codex 执行

> 版本：2.1｜2026-12-13｜规范位置：`zjd7205/Cfd` · `main/carbon2.md`  
> **本文件是 GPT 为 AGY Carbon 生成 Prompt 的默认规则**，跨仓库通用；不是自动同步到 Windows 的 AGY 配置。优先节约 Carbon 的输入、输出和反复阅读成本，同时保留科研证据和执行边界。

## 1. 默认工作流（不强制 Neon 两段式）

**GPT 压缩任务关键词 → Carbon 接收极短 Brief 并委派 → Codex 阅读必要原始材料/执行与自检 → Codex 回传短证据 → Carbon 做关键判断 → GPT 按需独立验收。**

- **GPT：负责压缩**。根据用户真实目标和已有约束提炼关键词、对象、指令、停止条件；默认只交给 Carbon **100–250 中文字的短 Brief**（复杂任务允许更长，但删去重复背景）。不要让 Carbon 再把长任务翻译/摘要一次。
- **Carbon：只负责科研方向和调度**。默认**不**亲自逐文件读源码、论文、图片、曲线或完整日志，不独自执行长代码与大量测试；只能基于关键词、必要事实和 Codex 证据判断。确有关键证据不足时，先要求 Codex 补最小片段。
- **Codex CLI：负责实际阅读、取证、编码和验证**。在有权限的真实本地目录内直接获取完整任务材料、源码、日志与数据。优先从可追溯数表而不是目测图片获取定量值。输出证据而不是原文堆砌。
- **GitHub MCP：跨仓库定位**。可以查当前账号获授权的不同仓库与分支；远程仓库可访问不代表已克隆到 Windows。需要本地编译、读写或跑测时先确认真实 `cwd` 和文件是否存在。
- **Neon：可选，非必经步骤**。只有用户明确选择、需要独立事实归纳或复杂跨来源检阅时才加入；不要默认“Neon → Carbon”两段式，也不重复 Codex 已完成的取证。
- **用户/GPT 验收**：执行层报告与科研论证分开；Codex 的自检不是 GPT 的独立核验。

## 2. GPT 的关键词压缩规则（核心）

1. **先缩内容，再交给 Carbon**。通常只传 `目标｜对象｜操作｜约束｜验收｜输出` 六项；如任务会耗费资源，加上 `停止条件`。具体输入可用字段/路径/版本索引代替长篇解释。
2. **不可压掉关键内容**：保留仓库/分支/提交、真实数据版本、物理量与单位、不可改动的基线、授权边界、关键对照/容差、失败条件。缺少事实写“待核实”，不能造路径或数据。
3. **完整任务另存，不由 Carbon 全文接收**：只有任务本身复杂时，由 GPT/用户生成或指定完整 `TASK.md`、参考数据及报告路径；文件必须已经存在且 Codex 在其真实工作目录中可读取。若只给文件链接，要明确工具可否访问；不能假设 GPT 写在聊天里的内容已经落盘。
4. **长讨论 → 短指令**：重复背景不贴入 Carbon；证据、原始日志和图片留在文件里，给 Codex 读取。必要时 Carbon 只收到文档索引和不超过几个核心数字。
5. **交付尽量只有一份可复制 Prompt**；除非用户需要，GPT 不加安装步骤、工具说明、联网复验、冗长的角色介绍或多轮确认。

### GPT → Carbon 默认模板

```text
按 carbon2。仅规划/调度，不直接批量读代码、文献、图片或日志。
目标：<一句话>
对象：<repo@branch/commit；本机 cwd 或需 Codex 定位的任务文件>
操作：<关键词动作；Codex 应读取的 TASK/源码/数据>
约束：<保护基线、只读/可改范围、资源与推送授权>
验收：<关键条件、数值/单位/对照、停止标准>
输出：<结构化短证据；Carbon 只判断关键结论>
使用 codex_start(wait_sec=0)；若返回 job_id，以 codex_wait(wait_sec=10) 追踪，必要时复用 thread_id。
```

**示例（纯格式示意）**：

```text
按 carbon2。目标：审查 Rotor37 近壁网格加密对 Cf 的影响。
对象：对应仓库/基线由 Codex 定位，不预设本地路径。
操作：Codex 读取任务文件和已有曲线/CSV；核对网格与 Cf 定义，仅取证不改模型。
约束：不得修改 SA 模型、边界条件或实验基准；只读。
验收：返回 Cf 对照、网格参数、误差定义与来源；缺数据写 BLOCKED。
输出：≤500 中文字关键证据+产物索引，Carbon 仅据此提出最小下一步。
```

## 3. AGY Local / Codex MCP 实际调用

- `codex_start`：指定真实 `cwd`；默认 `wait_sec: 0`，任务复杂时 Codex 自行读取本地完整 TASK。简单任务可传 `reasoning_effort: low`；研究/复杂调试由任务和已配置模型决定，**不要所有任务一律强制 low**。
- 返回 `job_id` 后用 `codex_wait` 分次 `wait_sec: 10`；与同一任务的修复用 `codex_resume` 及 `thread_id`。要续跑不要设 `ephemeral: true`。
- 只读取证默认 `sandbox: read-only`，需要文件修改优先 `workspace-write`。历史 `danger-full-access`/免审批链路测试通过不意味着正式任务应无条件使用 `--yolo`。
- 不要求 Carbon 听着完整日志陪跑；长输出由 Codex 写磁盘，Carbon 读取关键摘要。请求超时/失败时先查 job 状态，不盲目重复提交同一任务。
- GitHub MCP 可以跨已授权的多个仓库查询，不固定 Cfd；GitHub 的元数据查询通过不代表跨仓库写权限已经验证。

## 4. Codex → Carbon 短证据包

默认 **200–500 中文字**（必要的少量数表另计），必须保留真实结果和来源，不能为了字数省略重要失败：

```text
TASK: <任务 ID / repo@branch/commit / 数据版本>
STATUS: PASS | FAIL | BLOCKED | NOT TESTED
RESULTS: <最多几条核心数值+单位+定义+来源/差值>
ACTIONS/TESTS: <实际命令、退出码、自检结果>
CHANGES: <git diff --stat 或 NONE>
EVIDENCE: <报告/CSV/日志/图表文件位置；必要时哈希>
RISKS/NEXT: <缺失、反证、不可判断项/最小补证>
JOB: <job_id / thread_id>
```

- 详细源码、论文全文、图片和运行日志不直接回传 Carbon。
- Carbon 必须区分**已核验事实 / Codex 自述 / 推断 / 未测试**。
- 计算结束 ≠ 物理收敛 ≠ 研究假设得到支持；不同数值口径不能混用。
- 当证据不足，Carbon 仅提出需补哪些数据，让 Codex 定向取证；同样阻塞反复两次则停止无方向试错。

## 5. 已完成的联通测试（用户报告，勿无故重跑）

- Windows Codex 登录：`Logged in using ChatGPT`；直接在线 `--yolo`：`YOLO_DIRECT_OK`。
- MCP 13 工具与 `codex_start` 在线：`MCP_YOLO_OK`。
- AGY Local Carbon → `codex_start(wait_sec=0)` → `codex_wait(wait_sec=10)` → Codex：`AGY_CODEX_SUCCESS`、退出码 0、返回 `thread_id`。
- AGY 汇报全局规则/工作区规则已注入；GitHub MCP 的 `search_repositories` / `list_branches` 可跨仓库查询 `zjd7205/Cfd`、`zjd7205/nekRS-FSI`、`zjd7205/R37`（包括私有仓库）。
- 上述是用户提供的执行报告，不是 GPT 独立审查；**跨仓库本地写入、Git push/PR 合并未验证**。

## 6. 边界、版本与其他工作流

- **`carbon2.md` 是 GPT 生成 Prompt 的依据**。AGY Windows 全局 `carbon-codex.md` 是单独本地文件，GitHub 修改不会自动改它；用户如要求同步，再按需同步。
- 复杂研究可结合 `workflow/MULTI_MODEL_TASK.md`，但该文件的 Neon 分轮流程**不是 carbon2 默认执行门槛**。
- 未经明确授权不得 push、合并、部署、删除资料、改科研基线、启动正式长时 GPU 任务。不得将凭据、私有数据、账号、个人本机路径写入公开仓库。
- GPT 以后收到“按 carbon2 生成 Prompt”时，先核对 GitHub `main:carbon2.md` 最新内容；无法访问时说明版本未确认，不要假称已同步。
