# Cfd
Some vibe-coding CFD works

## 论文查找与全文核对

- [GPT 与 Codex 阅读流程](PAPER_ACCESS.md) · [服务器与 Windows 访问方式](download_paper/README.md)
- 按课题维护 [paper_list.md](download_paper/templates/paper_list.md) 和 [paper_lack.md](download_paper/templates/paper_lack.md)。先查已有证据，读后登记，在对话中提醒待补项。见[清单工具](download_paper/paper_index.py)。

## GPU / HPC 学习与研究

- [矩池云 GPU 选型与编译示例](juchiyun/README.md)列出 15 款 GPU，按 FP64 谱元计算筛选，提供 V100、A100、A30 与旧卡 P100 的离线编译检查。
- [个人职业发展](learning/CAREER.md)汇总 GPU 科学计算、工业 CFD 与热仿真岗位，列出企业需求及对应的项目证据。
- [培养计划 v3.2](learning/PLAN.md)覆盖 GPU-SEM、多 GPU CFD 和工业热仿真。按[记忆、推导与开发](learning/STUDY.md)学习，按薄弱点选用[专项练习库](learning/practice/README.md)。
- [学习入口](learning/README.md) · [当前进度](learning/PROGRESS.md) · [当前任务](learning/gpu_hpc/TASK.md) · [文献索引](learning/gpu_hpc/READING.md)

## 多模型协作流程

- [多模型 Task 与规则草案](workflow/MULTI_MODEL_TASK.md)：Carbon 提出方案，GPT 编写执行任务，Codex 实施，GPT 验收，再由 Neon 检阅事实、Carbon 分析下一轮。
- 当前为 **v0.1 任务稿，待 Gemini 改善可读性后核对并更新正式规则**。包含报告与主要数据要求、验收卡、Neon Prompt 1、Carbon Prompt 2 和上下文节约约定。

## PKU-HPC / GitHub：集群连接与科研数据读取指南

> 通用工作说明，供后续 GPT / Codex 对话先行读取。适用于多个 CFD 工程，不限定某一求解器。最后一次成功验证：2026-12-09。

本仓库为公开仓库，因此本文只记录通用工作流程。具体私有仓库、集群账户、绝对路径、队列授权、源码版本及计算数据应在取得用户授权后从对应项目核实。不要在公开仓库保存任何访问凭据或私有科研数据。

### 1. 基本约定

- 给用户的 Linux 可执行命令全部采用单行形式，不使用反斜杠续行。
- 集群使用 `pwd`、`ls`、`readlink -f` 核实实际工程位置。不要把 Windows 本地路径当成 Linux 集群路径。
- 北大集群本次使用的 Intel 2021 环境：`source /appsnew/source/intel2021.sh`。按各项目要求核实编译器和 MPI 版本；不要擅自改变编译体系。
- 通过 `pkubatch submit` 提交正式计算，先确认分区、账号、QOS、MPI ranks 和网格 block 数量。不要在登录节点启动正式 MPI 长算。
- 部分 CFD 后处理工具需要兼容 Python 3.6.8；检查实际 Python 和 NumPy 版本，不擅自使用 Python 3.8+ 语法。
- 所有源码及数据操作默认只读。修改前锁定用户认可的基线提交，禁止未经授权改写源码、湍流模型、边界条件、网格或历史结果。

### 2. GitHub 私有仓库认证（集群实测有效）

2026-12-19 已通过 GitHub SSH 账号认证。后续优先查阅 [SSH-github.md](SSH-github.md)，按其中的步骤登录、切换 Git 传输方式并追加故障记录。大文件推送需另行核对远端提交。

2026-12-09 曾遇到 SSH 克隆失败，当时使用 HTTPS + Personal Access Token（PAT）成功。GitHub HTTPS 的 Password 提示必须输入 PAT，而不是账号登录密码。

Fine-grained PAT 管理页面：https://github.com/settings/personal-access-tokens

| 操作 | 所需权限 |
|---|---|
| 下载源码及数据 | Repository access 包含目标仓库；Contents: Read-only |
| 上传计算结果 | Repository access 包含目标仓库；Contents: Read and write |
| Metadata | Read-only 即可 |

建议最小授权范围；不要将 PAT、密码、SSH 私钥、Cookie 写入 URL、脚本、README、Git 提交或聊天。仅在终端密码提示中输入。GPT 的 GitHub 连接器权限和集群 PAT 是独立的授权机制。

### 3. 已验证的单行 Git 命令

**强制规则（2026-12-12）：** 集群端每次 GitHub 源码下载（clone、fetch、pull）、科研数据下载或上传（push）前，先使用 `curl -4` 检查 IPv4 HTTPS 连通性。生成 Linux 操作指令时，把检查与实际 Git 命令通过 `&&` 串联在同一行；检查失败则停止，不继续尝试 Git 传输。直接下载 GitHub 原始文件时同样使用 `curl -4`，并保留 HTTP 失败检查与超时设置。

标准连通性检查：

```bash
curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com
```

已有仓库下载指定分支的标准形式：

```bash
curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com && GIT_ASKPASS= SSH_ASKPASS= GIT_TERMINAL_PROMPT=1 git -c credential.helper= -c http.version=HTTP/2 fetch origin refs/heads/<BRANCH>
```

下载后必须核对固定 Commit（`git rev-parse HEAD` 或 `git -C <LOCAL_DIR> rev-parse HEAD`），再准备算例并提交计算。公共网页 HTTP 200 只表明当时 IPv4 HTTPS 请求成功；不保证随后 Git 传输、私有仓库认证或 Git 本身使用 IPv4。遇到连接超时，先复查网络，不修改 PAT、求解器环境、MPI 或全局 Git 配置，不关闭 TLS 校验。


以下 `<OWNER>`、`<REPO>`、`<BRANCH>`、`<LOCAL_DIR>`、`<DATA_DIR>` 为占位符，执行前应由 GPT 根据当前项目的真实信息替换，不要直接复制占位符。

关闭集群图形 askpass，并避免使用错误的凭据缓存：

```bash
curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com && GIT_ASKPASS= SSH_ASKPASS= GIT_TERMINAL_PROMPT=1 git -c credential.helper= -c http.version=HTTP/2 clone --depth 1 --single-branch -b <BRANCH> https://<OWNER>@github.com/<OWNER>/<REPO>.git <LOCAL_DIR>
```

```bash
git rev-parse HEAD
```

已有工作副本不要重复 clone；先核对本地状态、分支和远端提交，不强制 reset，不覆盖未提交的修改。编译与部署时先保留旧源码、编译配置及可执行程序。

本地 commit 若报姓名非法或身份未设置，只设置当前仓库的 Git 身份：

```bash
git config --local user.name '<OWNER>' && git config --local user.email '<NOREPLY_EMAIL>'
```

确认归档文件清单后提交：

```bash
git add <DATA_DIR> && git commit -m 'Archive HPC calculation results'
```

**实际成功的上传方式（HTTP/2）：**

```bash
curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com && GIT_ASKPASS= SSH_ASKPASS= GIT_TERMINAL_PROMPT=1 git -c credential.helper= -c http.version=HTTP/2 push origin <BRANCH>
```

Password 处输入具备目标仓库写权限的 PAT。上传成功后给 GPT 最终提交 SHA；GPT 仍需独立核对远端分支。不要仅凭本地 commit 宣称数据已上传。

### 4. 连接错误及处理顺序

| 错误 | 处理 |
|---|---|
| `cannot open display` / `gnome-ssh-askpass` | 使用上文禁用图形 askpass 的命令 |
| HTTP 401 | 认证失败，核实 PAT，不能使用账号密码 |
| HTTP 403 / `Write access to repository not granted` | 检查目标仓库权限和 Contents: Read and write |
| `Empty reply from server` / `Connection timed out` | 网络连接可能不稳定，不代表数据量太大或 PAT 一定无效 |

检查公共 HTTPS：

```bash
curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com && curl -4 -fI --connect-timeout 15 --max-time 30 https://api.github.com
```

公共网页 200 只代表该请求可达，不代表 Git 私有仓库接口正常。进一步测试认证后的写入服务发现接口（输入 PAT）：

```bash
curl -4 --http2 -u <OWNER> --connect-timeout 10 --max-time 30 -o /dev/null -w 'HTTP %{http_code}\n' 'https://github.com/<OWNER>/<REPO>.git/info/refs?service=git-receive-pack'
```

现场实测账号密码得到 401、正确 PAT 得到 200，随后直接 Git push 成功。HTTP 200 不保证后续数据传输一定成功。HTTP/2 曾出现瞬时超时；不能据此断言 HTTP/1.1 或 HTTP/2 存在固有问题。

```bash
curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com && GIT_ASKPASS= SSH_ASKPASS= GIT_TERMINAL_PROMPT=1 git -c credential.helper= -c http.version=HTTP/2 ls-remote origin
```

```bash
git --version && du -sh <DATA_DIR> && git count-objects -vH
```

如果连 ls-remote 都超时，不应首先重做归档、重新 commit 或调整上传缓冲区。保留本地提交。持续不能上传时，可通过 SFTP 将 Git bundle 下载到可联网电脑，再从本地 Git 上传：

```bash
git bundle create ../HPC_results.bundle refs/heads/<BRANCH> && git bundle verify ../HPC_results.bundle
```

在有目标私有仓库访问权的本地工作副本中：

```bash
git fetch /path/to/HPC_results.bundle refs/heads/<BRANCH> && curl -4 -fI --connect-timeout 15 --max-time 30 https://github.com && git push origin FETCH_HEAD:refs/heads/<BRANCH>
```

确认远端没有冲突及提交可以快进；不要 force push。这是备用方案，本次实际采用直接 HTTPS 上传。

### 5. 科研计算结果归档原则

- 独立结果分支与源码分支分离，不把大量流场混入默认源码分支。
- 只归档最后一个完整保存步的全场数据，所有 block 必须齐全；不能只上传某一个 block。
- 保留实际 input、版本和网格身份、来流参数、完整残差及守恒量监控、关键测站和壁面诊断；保留最近若干步的关键小型数表用于收敛检查。
- 不重复归档中间步完整流场、重复格式的大文件。完整原生重启数据留在集群，除非用户要求另外备份。
- 用实际终止步号、检查点完整性和求解器状态决定归档；不同算例可以有不同目标步数。达到设定步数不等于物理收敛。
- 保留归档索引（如 INDEX.csv）、metadata.json、SHA256SUMS。检查每个算例归档状态和提取错误。
- 归档工具不得修改求解器、input、原始流场或检查点；新批次不要覆盖已有历史结果。

### 6. GPT / Codex 读取科研仓库的工作流程

1. 先读取本 README。若任务涉及具体私有仓库，用已授权 GitHub 连接器查询该仓库、分支及当前 commit；不要依赖公开网页搜索读取私有数据。
2. 查明项目的源码冻结基准、部署分支及结果分支。不要默认 main 就是最新求解器或结果所在分支。
3. 优先读取结果索引、metadata、实际 input、残差、来流参考量、测站和壁面数表；使用确切路径和 commit，禁止猜测缺失文件。
4. 完整二进制流场需按真实写出源码、数据布局及网格读取。文本 CSV 可直接读取时不要求用户重新上传 ZIP；大型二进制读取受连接器能力限制时应说明。
5. 分开评价基础刚壁模型、转捩模型、材料修正、网格与来流影响；比较相同配置下的控制组，不能将达到目标步数当作收敛。
6. 回答时报告实际读取的分支、提交、数据及未验证事项。分析结果不意味着修改源码；需要修改时先由用户明确授权。

对于具体工程的路径、分支、提交、参数和算例身份，应在对应私有仓库或用户提供的实际终端信息中核实。本通用指南不代替项目级验证报告。

### 7. 集群公共 Python 科研环境（venv）

建立独立于各求解器工程的公共环境目录 `environment/`。Python 后处理、CSV/JSON/日志解析、数值数组运算、无界面科研绘图等兼容任务优先复用 `cfd_post_py36`。不因求解器版本升级而重复安装环境，不修改集群系统 Python，不将整个 venv 上传 GitHub。

本项目已有集群实测基础：Python 3.6.8、NumPy 1.19.5、Matplotlib 3.3.4；R826 解析球体与倾斜椭球、FP32/FP64 单文件场、大小端及乱序谱元编号测试通过。这个记录不代表新公共路径已经部署，也不代表所有 CFD 二进制格式或真实大网格后处理已验收。

- 详细规范：[environment/README.md](environment/README.md)。
- 最小依赖：[environment/requirements/cfd_post_py36.txt](environment/requirements/cfd_post_py36.txt)。
- 初始化与复用：[environment/bootstrap_py36.sh](environment/bootstrap_py36.sh)。
- 环境自检：[environment/verify_py36.py](environment/verify_py36.py)。

GPT / Codex 在新任务开始时先核实用户实际的公共环境路径和解释器；环境存在且通过检查则直接使用，只有缺失或不兼容时才提出独立新建方案。普通 Python 后处理不需要随意加载 MPI、Intel、CUDA 环境。正式后处理使用已授权 CPU 队列，在提交脚本中指定已验证 Python 的绝对路径。用户的集群账户、实际绝对路径、私有源码和数据继续由具体工程核实，不写入本公开仓库。

