# 公共 Python 科研任务环境

本目录是通用配置和调用规范，不是 Python 安装包或虚拟环境目录。适用于北大 HPC 的既有 CFD 研究，也可用于兼容的 Linux/WSL 环境。

## 1. 环境划分和适用范围

建议在用户自己确认的科研公共目录下建立：

```text
environment/
  cfd_post_py36/
  requirements/
    cfd_post_py36.freeze.txt
```

`cfd_post_py36` 面向兼容旧集群的 CPU 后处理。已在既有项目专用 venv 实测 Python 3.6.8、NumPy 1.19.5、Matplotlib 3.3.4，并通过 R826 合成几何/场读取测试。公共路径新建和本目录新增的初始化/自检脚本需另行在集群验收。

| 任务 | 默认工具 |
|---|---|
| CSV / JSON / 文本与日志解析 | Python 标准库 csv、json、re、pathlib |
| 文件索引与完整性校验 | pathlib、hashlib、struct |
| 数值统计、矩阵计算、插值 | NumPy |
| 科研绘图和等值线 | Matplotlib Agg（无显示器） |
| 二进制 CFD 场 | struct / NumPy memmap；按项目实际写出源码和文件头核实格式 |

SciPy、Pandas、SymPy、VTK、PyMech、GPU/AI 软件不是当前环境的已验证依赖。不默认安装，不承诺旧 Python 支持最新版本。确有需要时，先审查相应版本与基础解释器的兼容性，在独立环境验证后记录。Python 3.6 已停止官方支持，本环境仅为既有任务兼容；新研究可另建受支持 Python 版本环境，不原地升级冻结的旧环境。

## 2. 首次建立与旧环境迁移

公共仓库可通过 HTTPS 下载，无需 PAT；私有项目认证仍遵循主 README。在已核实的公共环境根目录执行以下命令（路径由实际用户环境决定；所有终端命令一行）。

```bash
pwd -P; python3 -c 'import sys; print(sys.executable); print(sys.version)'; python3 -m pip --version
```

从 Cfd checkout 根目录执行，交互输入已核实的公共目录：

```bash
read -r -p 'Public environment root: ' env_root; bash environment/bootstrap_py36.sh "$env_root"
```

默认依赖清单仅固定已确认的两个直接依赖，并非已实测完整传递依赖锁定文件。若要精确复用旧环境，先在原环境执行其解释器的 `-m pip freeze`，在集群本地保存完整清单，然后传给初始化脚本作为第二个参数：

```bash
read -r -p 'Existing freeze file: ' lock; bash environment/bootstrap_py36.sh "$env_root" "$lock"
```

先人工检查 freeze 中是否含有本地路径、私有下载地址或凭据，未经清理不要上传公开仓库。脚本仅安装预编译 wheel，不改系统 Python、不自动升级 pip、不安装编译/MPI/CUDA 环境。如果网络受限或无兼容 wheel，保留报错并改用集群合规的模块或离线 wheel；不自动回退到源码编译。

不要通过 mv 迁移 venv，因其脚本可能包含绝对路径；在目标目录重建并验证后再切换任务。原环境必须保留到所有引用它的作业结束。初始化脚本遇到已有环境只进行自检，不重装或覆盖；如已有环境不兼容或上次安装中断，停止并检查，使用独立新目录方案。不同集群、基础 Python 改版或依赖不兼容时重新建立。

## 3. 日常调用

设 `CFD_ENV` 为已经核实的环境绝对路径。在任意工程可直接使用：

```bash
source "$CFD_ENV/bin/activate"
```

退出使用 `deactivate`，不会卸载软件包。也可以不激活直接调用解释器：

```bash
"$CFD_ENV/bin/python3" -B -c 'import sys,numpy,matplotlib; print(sys.executable,sys.version,numpy.__version__,matplotlib.__version__)'
```

Slurm 脚本使用实际已核实的解释器绝对路径，不依赖登录 shell 的激活状态。纯 CPU 任务不请求 GPU。线程设置按照任务与所申请的 CPU 核数匹配，单核后处理可用：

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
```

先查队列账户和资源；不要凭假设填写分区或内存参数。真实大型场读取、长时间计算及重型后处理在计算节点进行，登录节点仅执行轻量检查和允许的文件操作。

## 4. 依赖记录与科研复现

初始化脚本验证 Python、依赖版本、NumPy 矩阵运算、CSV/JSON 读写、二进制数组和 Agg 绘图，并执行 pip check。它是轻量自检，不等于真实场解析程序验收。

```bash
"$CFD_ENV/bin/python3" -B environment/verify_py36.py && "$CFD_ENV/bin/python3" -m pip check
```

在实际环境部署完成后，将完整依赖记录输出到一个新的本地文件，先检查内容再上传经过清理的配置。不要提交 venv、site-packages、缓存、PAT、集群账号、私有绝对路径或流场。

```bash
"$CFD_ENV/bin/python3" -m pip freeze
```

正式科研结果应同时记录环境清单、Python/依赖版本、实际源码 commit、后处理程序哈希、输入/输出文件索引、结果校验和以及验收状态。环境一致不替代数值或物理验证。

## 5. GPT / Codex 默认执行顺序

1. 读取 Cfd 主 README 和本规范，核实实际工程及环境路径；不能只凭历史路径或终端提示符判定已安装。
2. 检查现有公共环境的解释器及依赖版本。通过则复用，不重复安装。
3. 确认解析器支持的真实数据布局、精度、端序、网格及变量映射。小规模自检通过后，再读取真实场。大型数据优先分块/映射读取，保持源文件只读。
4. 按当前队列权限生成 CPU 提交脚本，固定解释器路径，短测通过后再提交完整任务。
5. 输出可追溯的 CSV/JSON、图件及校验和；按私有工程的独立结果分支归档，绝不上传私有科研内容到公开 Cfd。
