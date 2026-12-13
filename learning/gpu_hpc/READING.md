# GPU / HPC 文献阅读索引

更新：2026-12-13（北京时间）

[培养计划](../PLAN.md) · [总进度](../PROGRESS.md) · [学习入口](../README.md)

目标：用文献指导科学计算程序的测量、实现与验证。每次阅读围绕一个问题，留下能连接源码或实验的短记录。

## 当前状态与阅读顺序

| 编号 | 用途与顺序 | 当前状态 |
|---|---|---|
| R1 NekRS | 第一轮精读，认识完整求解器 | 选题与导读已完成；个人阅读产物待记录 |
| R2 张量积算子 | 第一轮精读，准备局部算子实验 | 选题与导读已完成；个人阅读产物待记录 |
| R3 Roofline | 分析吞吐与数据搬运时查读 | 选题与导读已完成；个人阅读产物待记录 |
| R4 V100 优化案例 | 解释优化效果与资源开销时查读 | 选题与导读已完成；个人阅读产物待记录 |
| R5 流水化 CG | 测到明显归约等待后再读 | 选题与导读已完成；个人阅读产物待记录 |
| R6 混合精度 | 测量支持精度／求解成本研究时再读 | 选题与导读已完成；个人阅读产物待记录 |

这张表记录已完成的选题和导读工作，不代表个人已读完或掌握。AI 摘要、论文链接和模型讲解不能代替个人阅读证据。以下章节编号按所链接的免费版本；具体周安排以培养计划为准。

## R1：完整求解器中的优化位置

**Paul Fischer 等（2022）. _NekRS, a GPU-accelerated spectral element Navier–Stokes solver_. Parallel Computing, 114, 102982.**

[正式版 DOI](https://doi.org/10.1016/j.parco.2022.102982) · [免费预印本，2021](https://arxiv.org/abs/2104.05829)

- **核心问题：**高阶计算核、并行通信与压力 Poisson 预条件如何共同影响 CFD 求解成本。
- **先读：**第 3.2–3.4 节，再看第 4 节的性能评价方式；第一遍不要求重推完整离散公式。
- **对应实验：**固定稳定算例，记录完整步时、主要求解部分耗时与迭代数，形成一张性能分布表。
- **适用边界：**包含 V100 实验，但论文规模与当前算例不同。当前瓶颈由测量决定；配置项和源码接口须核对实际版本，不能照抄旧选项。

## R2：同一数值算子的不同 GPU 实现

**Kasia Świrydowicz、Noel Chalmers、Ali Karakus、Tim Warburton（2019）. _Acceleration of tensor-product operations for high-order finite element methods_. IJHPCA, 33(4), 735–757.**

[正式版 DOI](https://doi.org/10.1177/1094342018816368) · [免费预印本，2017](https://arxiv.org/abs/1711.00903)

- **核心问题：**如何通过数据复用、存储位置和线程组织，降低高阶有限元局部算子的执行成本。
- **先读：**第 5 节经验性能模型、第 6 节 BP1.0。先确认算子定义与求积点，再追踪中间结果的存放和访问。
- **与本计划的对应：**BP1.0 首先用于学习数据存放与优化方法；若采用计划中的一方向微分教学算子，再查读文中微分/梯度运算的相关内容。该教学实验不标记为 BP1.0 的严格复现。
- **对应实验：**为同一简化算子建立 CPU 参考、GPU 基础版和一个改进版，比较误差与耗时。
- **适用边界：**原实验主体是 P100。V100 上的资源占用和收益需要重测；不能把简化算子加速直接等同于完整求解器加速。

## R3：性能上界与优化假设

**Samuel Williams、Andrew Waterman、David Patterson（2009）. _Roofline: An Insightful Visual Performance Model for Multicore Architectures_. Communications of the ACM, 52(4), 65–76.**

[正式版 DOI](https://doi.org/10.1145/1498765.1498785) · [免费技术报告版，2008，标题略有不同](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html) · [NERSC 方法说明](https://docs.nersc.gov/tools/performance/roofline/)

- **核心问题：**怎样用计算吞吐、带宽与算术强度建立性能上界，指导优化假设。
- **查读重点：**算术强度的字节数指什么；实测点距离上界意味着什么。
- **对应实验：**为一个已确认耗时明显的计算核整理 FP64 运算量、相应层次的数据流量和耗时；计数依据不可靠时先标记缺失。
- **适用边界：**使用相同精度和存储层次比较。处于带宽约束区域不等于实际带宽已饱和；模型也不能代替正确性、同步和完整程序分析。

## R4：观察一次真实的 V100 优化过程

**Charlene Yang（2020）. _8 Steps to 3.7 TFLOP/s on NVIDIA V100 GPU: Roofline Analysis and Other Tricks_. arXiv:2008.11326.**

[论文入口](https://arxiv.org/abs/2008.11326) · [免费全文与图表](https://arxiv.org/html/2008.11326v4)

- **核心问题：**怎样结合测量调整指令、循环、布局和执行配置，并解释收益或退步。
- **查读重点：**第三节与 Table I；逐项写清修改目的、测量结果和资源代价。
- **对应实验：**针对一个有证据的问题只做一项修改，保留前后误差、耗时及相关性能指标。
- **适用边界：**对象是 BerkeleyGW 的 Fortran＋OpenACC 计算核，不是 CUDA 语法教程；标题中的吞吐是特定实验结果。修改运算表达式可能改变运算量，因此同时看耗时与正确性。

## R5：全局同步等待明显时再读

**Pieter Ghysels、Wim Vanroose（2014）. _Hiding global synchronization latency in the preconditioned Conjugate Gradient algorithm_. Parallel Computing, 40(7), 224–238.**

[正式版 DOI](https://doi.org/10.1016/j.parco.2013.06.001) · [PETSc 官方实现与书目](https://petsc.org/release/manualpages/KSP/KSPPIPECG/)

- **核心问题：**重排迭代依赖，让非阻塞归约与计算重叠。正式卷期为 2014，DOI 中包含 2013。
- **触发与实验：**已有测量显示多卡归约等待显著时，在独立 SPD Poisson 问题上比较经典与流水化 CG，记录总时间、迭代数和真实残差。
- **适用边界：**检查矩阵、预条件器与零空间处理是否满足条件；MPI 异步推进影响收益。少量同节点 GPU 未必更快，不能直接替换尚未审计的生产求解器。

## R6：精度与求解成本问题出现后再读

**Erin Carson、Nicholas J. Higham（2018）. _Accelerating the Solution of Linear Systems by Iterative Refinement in Three Precisions_. SIAM Journal on Scientific Computing, 40(2), A817–A847.**

[正式版 DOI](https://doi.org/10.1137/17M1140819) · [免费出版版 PDF](https://eprints.maths.manchester.ac.uk/2629/1/cahi18.pdf)

- **核心问题：**如何分配工作、校正求解和残差计算精度，在收敛条件下达到目标误差。
- **触发与实验：**已有分析支持研究低精度求解成本时，先读 Algorithm 1.1；比较独立小系统的全 FP64 与 FP32 内层求解＋FP64 残差／更新。
- **适用边界：**同时记录误差、校正次数和完整耗时。结果受条件数和求解策略影响；不能据此将整个 CFD 程序改成低精度。

## 一次阅读的最小记录

在总进度中链接实际笔记；尚无笔记时不勾选“完成”。一份记录可覆盖一次短阅读，无需写成长综述。

```markdown
### 日期 / 文献编号 / 阅读范围
- 原文版本、章节或页码：
- 本次状态：查读 / 阅读中 / 已完成本次范围
- 原理：用自己的话说明本节解决什么问题。
- 源码对应：具体模块、输入输出或数据路径；尚未定位则明确写出。
- 实验假设：准备改变什么，预期影响哪个指标，怎样判断假设不成立。
- 复述证据：实际解释、手算或代码定位的记录；注明使用了哪些 AI 提示。
- 未解问题与下一步：只保留最影响推进的一项。
```

读完指定范围、个人能够解释，以及在硬件上验证，是不同状态。已有论文结果不得填入自己的实验结果表。
