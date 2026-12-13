# 30 天计算机基础与 CUDA/HPC 学习计划

目标：建立六模块知识框架，优先训练独立阅读、编程、调试和性能分析能力。计划可随实际进度调整，日期不代表已完成。

建议每日 90 分钟：30 分钟原理、45 分钟独立实验、15 分钟审查复盘。WSL 用于日常 CPU/Linux 实验；真实 CUDA 与多卡通信在有 GPU 的计算节点上验证。

| 阶段 | 知识主线 | 实践及验收目标 |
|---|---|---|
| 第 1 周 | C/C++、指针、动态内存、结构体、数据布局 | 阅读 c-vector，独立实现最小动态数组 |
| 第 2 周 | Linux、编译链接、GDB、浮点、Cache、SIMD | 多文件编译、内存错误定位、矩阵遍历实验 |
| 第 3 周 | GPU 架构、CUDA 线程映射、访存、归约 | Vector Add、SAXPY、Reduction；CPU 对照与 GPU 验证 |
| 第 4 周及收尾 | MPI、通信模型、数值算法 | Send/Recv、AllReduce、Halo Exchange、简单 Poisson/Jacobi 求解 |
| 长期 | 高性能求解器、多 GPU、混合精度 | CG、SpMV、SEM、预条件、Roofline、通信优化 |

## 源码学习路线

1. eteran/c-vector：连续内存、动态数组、指针运算、元数据、扩容。
2. DaveGamble/cJSON：结构体指针、链表、树。
3. antirez/sds：内存布局、动态字符串。
4. NVIDIA/cuda-samples：Host/Device 指针、Kernel、GPU 访存；选择硬件与工具链兼容版本。

c-vector 分八部分：工程需求、指针和数组、动态内存、数据布局、逐行源码、独立实现、性能实验、CUDA/HPC 迁移。实际进度以 PROGRESS.md 为准。
