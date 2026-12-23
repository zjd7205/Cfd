# 矩池云 GPU 选型与编译示例

[返回 Cfd](../README.md) · [GPU-SEM 任务](../learning/gpu_hpc/TASK.md) · [27 个资源池的原始规格和报价](pools-2026-12-23.csv) · [编译配置](gpu.cmake)

**现阶段保留 V100 做基线，优先用 A100 做跨架构验证。** 若单卡 16 GB 容不下、24 GB 有足够余量，再考虑 A30。P100 只用于旧卡兼容测试。单纯验证 SSH、SCP 或 rsync 时，CPU 实例就够用。

## 为什么只选这几款

当前要比较的是 FP64 谱元算子的梯度、共享节点组装、压力迭代和完整时间步。一次完整计算既受显存容量和访存影响，也可能受双精度运算、全局归约或通信限制。在同一算例上实测前，峰值参数只能用于初筛。

| 角色 | 型号 | 普通 FP64 理论峰值 | 选择依据 |
|---|---|---:|---|
| 复现基线 | [V100](https://images.nvidia.com/content/technologies/volta/pdf/tesla-volta-v100-datasheet-letter-fnl-web.pdf) | 7.0–7.8 TFLOP/s | 沿用 `sm_70`。云端这款只有 16 GB，MCP 未区分 PCIe 和 SXM2，先核对显存峰值与设备形态。 |
| 优先验证 | [A100 PCIe 40 GB](https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf) | 9.7 TFLOP/s | 扩大显存余量，同时提高 FP64 峰值与显存带宽。适合复跑 V100 的同网格对照，再测更大网格。 |
| 有条件备选 | [A30 24 GB](https://www.nvidia.com/content/dam/en-zz/Solutions/data-center/products/a30-gpu/pdf/a30-datasheet.pdf) | 5.2 TFLOP/s | 与 A100 同为 `sm_80`，显存比云端 V100 多 8 GB。带宽接近 V100，普通 FP64 峰值更低，不能预设会加速。 |
| 旧卡回归 | [P100 16 GB](https://www.nvidia.com/en-au/data-center/tesla-p100/) | 4.7–5.3 TFLOP/s | 双精度能力尚可，但显存没有增加，带宽更低，依赖保留 Pascal 支持的工具链。 |

以上不计 Tensor Core 专用矩阵吞吐。V100 和 P100 的范围覆盖不同硬件版本。MCP 的通用 `tflops` 字段没有标明精度，不能用它给 FP64 排名。

**何时更省钱？** 对同样的有效模拟时长，按本页小时价估算，A100 相对 V100 的端到端加速比须超过 `2.80 / 1.85 ≈ 1.51`，A30 须超过 `2.19 / 1.85 ≈ 1.18`。只在两边都能容纳算例、误差和收敛条件一致时比较。对短任务，还应把运行期间的即时编译和初始化时间计入成本。

## 全部型号与驱动

2026-12-23 15:46（北京时间），矩池云 MCP 的 `rental_list_pools(category=0)` 一页返回 27 个池，按型号合并为 **15 款**。此时所有池的 `max_available_units` 均为 0。下表记录上架型号和报价，实际库存、区域开通状态及可下单资格需单独确认。

| NVIDIA 型号 | CUDA 目标 | 显存约 GiB | 显存带宽 GB/s | 元/卡时 | 区域与驱动主版本 | 当前用途 |
|---|---|---:|---:|---:|---|---|
| Tesla V100-16GB | `sm_70` | 16.0 | 898 | 1.85 | 1 区 550/580 | 基线 |
| A100-PCIE-40GB | `sm_80` | 40.0 | 1555 | 2.80 | 16 区 570/580/610 | 优先验证 |
| A30 | `sm_80` | 24.0 | 933 | 2.19 | 1 区 470/580 | 显存备选 |
| Tesla P100-16GB | `sm_60` | 16.0 | 732 | 1.45 | 1 区 550/580 | 仅旧卡兼容 |
| RTX A6000 | `sm_86` | 47.5 | 768 | 2.85 | 1 区 535 | 仅在容量受限时再评估 |
| A40 | `sm_86` | 47.5 | 696 | 2.85 | 1 区 580 | 仅在容量受限时再评估 |
| GeForce RTX 5090 | `sm_120` | 31.8 | 1792 | 2.99 | 17 区 595 | 带宽高，先排除 FP64 瓶颈才考虑 |
| GeForce RTX 4090 | `sm_89` | 24.0 | 1008 | 2.20 | 13 区 560，17 区 580/595 | 暂不选 |
| GeForce RTX 3090 | `sm_86` | 24.0 | 936 | 1.85 | 1 区 535/570/580 | 暂不选 |
| RTX A4000 | `sm_86` | 15.7 | 448 | 1.35 | 1 区 535/560/580 | 暂不选 |
| Quadro RTX 5000 | `sm_75` | 16.0 | 448 | 1.35 | 1 区 580 | 暂不选 |
| Tesla T4 | `sm_75` | 15.0 | 320 | 1.35 | 1 区 580 | 暂不选 |
| RTX A2000 | `sm_86` | 12.0 | 288 | 0.90 | 1 区 550/580 | 暂不选 |
| GeForce RTX 2080 Ti | `sm_75` | 11.0 | 616 | 0.90 | 1 区 620 | 暂不选 |
| A16 | `sm_86` | 15.0 | 200 | 0.55 | 1 区 510 | 暂不选 |

显存按接口 `gpuRamMB / 1024` 换算，带宽取 `gpuMemBandwidthGBs` 四舍五入，表示卡上显存带宽，与公网传输速率无关。小时价按 `priceMillicent / 100000` 换算。相同型号的驱动版本分别对应 CSV 中的独立资源池。架构核对见 NVIDIA [当前 GPU](https://developer.nvidia.com/cuda/gpus)和[旧款 GPU](https://developer.nvidia.com/cuda/gpus/legacy)。

RTX 5090 的显存带宽最高，A6000 和 A40 的显存最大，但这些指标都不能单独预测压力求解耗时。按 [CUDA 12.9 指令吞吐表](https://docs.nvidia.com/cuda/archive/12.9.1/cuda-c-programming-guide/index.html#arithmetic-instructions)，`sm_86`、`sm_89` 和 `sm_120` 的每 SM 每周期常规 FP64 吞吐远低于 `sm_80`。只有分析结果显示主要瓶颈在带宽或容量时，才值得给这些卡补做对照。其余型号暂不增加正式构建和回归维护成本。

## 编译同一份 CUDA 代码

这四款卡共用 `nvcc`，只需三个架构目标。每次构建选一个目标，让 [CMake 的 CUDA 目标](https://cmake.org/cmake/help/v3.26/prop_tgt/CUDA_ARCHITECTURES.html)和 OCCA 即时编译的 `-arch` 保持一致。

| 配置名 | CMAKE_CUDA_ARCHITECTURES | OCCA 中的架构参数 | 本次建议优先核对的驱动池 |
|---|---:|---|---|
| `V100` | 70 | `-arch=sm_70` | 1 区 580 |
| `A100` | 80 | `-arch=sm_80` | 16 区 580 |
| `A30` | 80 | `-arch=sm_80` | 1 区 580 |
| `P100` | 60 | `-arch=sm_60` | 1 区 580，仅兼容回归 |

跨卡对照建议固定 **CUDA Toolkit 12.9.1**。该版本的 [Linux 配套驱动](https://docs.nvidia.com/cuda/archive/12.9.1/cuda-toolkit-release-notes/index.html)为 575.57.08，四款卡均列出了 580 池。A30 的 470 池不适合这套 CUDA 12.9 配置。550、570 等较旧驱动可能有[小版本兼容限制，尤其是 PTX 即时编译](https://docs.nvidia.com/deploy/cuda-compatibility/minor-version-compatibility.html)。[CUDA 13 已移除低于 7.5 的离线编译支持](https://developer.nvidia.com/blog/whats-new-and-important-in-cuda-toolkit-13-0/)，需要从源码构建 V100 或 P100 时保留 12.x 工具链。镜像内是否安装开发工具要用 `nvcc --version` 确认。

### 离线检查

在 Linux 的 Cfd 仓库根目录执行。需要 Bash、CMake 3.18+、受支持的主机 C++ 编译器，以及同一工具链的 `nvcc`、`cuobjdump` 和 `nvdisasm`。不需要 GPU。

```bash
bash juchiyun/check.sh
```

只检查两款 Ampere 卡时可用以下命令。

```bash
bash juchiyun/check.sh A100 A30
```

[检查脚本](check.sh)在临时目录中编译[双精度速度修正算子](probe.cu)，分别检查 CMake 目标文件和按 OCCA 参数生成的 cubin，核实反汇编中的目标架构和 FP64 指令。2026-12-23 在 Linux x86-64、GCC 13.3、CMake 3.28.3、nvcc 12.9.86 下四个配置均通过。此测试没有执行 GPU 核、OCCA 运行时、MPI 或完整求解器。

### 接入已有 CMake 工程

以编译 A30 为例，以下单行命令演示在示例工程中选择目标和生成文件。构建目录放在仓库外。

```bash
cmake -S juchiyun -B ../build-juchiyun-a30 -DJUCHIYUN_GPU=A30 && cmake --build ../build-juchiyun-a30
```

实际工程可把 `-DJUCHIYUN_GPU=A30 -C /path/to/juchiyun/gpu.cmake` 加入原 CMake 配置命令，先将路径改为本地配置文件的位置。模型参数要放在 `-C` 之前。集成时注意以下三点。

1. 移除原命令中固定的 `CMAKE_CUDA_ARCHITECTURES` 和 `OCCA_CUDA_COMPILER_FLAGS`，包括在 `-C` 之后传入的覆盖值。保留工程原来的 CUDA 后端、MPI 和依赖设置。仅使用 CMake 原生 CUDA 的工程只需采用表中的架构值。
2. [配置文件](gpu.cmake)设置 `NEKRS_BUILD_FLOAT=OFF`，示例 OCCA 公共参数为 `-O3 -lineinfo`。若基线使用其他数学选项，用 `-DJUCHIYUN_OCCA_FLAGS="原有的非架构参数"` 在 `-C` 前显式传入，所有对照保持一致。检查构建缓存、依赖库、运行时环境变量和实际 JIT 命令，防止旧目标覆盖新目标。
3. 每个型号用独立的构建目录、安装目录和 OCCA 缓存，避免沿用其它卡的产物。多卡测试还要核对每个 MPI rank 对应的物理 GPU、互连和通信方式。

**上机验收**先固定源码、网格、阶次、时间步、求解容差和输出频率，核对设备、实际后端及可用显存。用同一短算例比对场误差、散度、守恒量和压力迭代数。通过预设判据后，分开记录首次 JIT、预热后的整步中位耗时、峰值显存及总费用。按[实验记录模板](../learning/gpu_hpc/REPORT_TEMPLATE.md)存证，再决定是否扩展正式计算。
