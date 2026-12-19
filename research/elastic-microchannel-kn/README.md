# 方案 B · 弹性微通道中的局部稀薄效应

状态为想法存档。下载 [demo.html](demo.html) 后用浏览器打开即可离线调整间隙、初始绝对压力与收窄幅度。问题是弹性壁收窄过程中，压力升高能否抵消间隙减小引起的局部 Kn 增大。

## 演示假设

取常温空气、全间隙 H 为特征长度，按 1 atm 的平均自由程约 70 nm 估计，等温条件下局部 Kn 与 pH 成反比。Kn 约 0.001、0.1、10 仅作示意分界。在给定几何变化下对照近似恒压排气和定面积密闭等温压缩。默认 p₀ = 9 kPa、H₀ = 10 μm，收窄 25% 时可分别得到 0.1051 和 0.07881。

例子覆盖滑移至过渡区。真实局部绝对压力、相位差、气体流量和壁面动力学均未求解。暂不将此模型用于常密度液体或用以证明发生了跨区转换。

## 参考文献

1. S. B. Elbaz, H. Jacob & A. D. Gat (2018). [Transient gas flow in elastic microchannels](https://doi.org/10.1017/jfm.2018.287). *J. Fluid Mech.* **846**, 460–481. 式 (2.3) 给出压力及通道高度与局部 Kn 的关系。模型涵盖弱稀薄效应。
2. A. Rodríguez, J. Arcos, F. Méndez & O. Bautista (2025). [Gaseous slip flow through a shallow deformable microchannel](https://doi.org/10.1063/5.0271549). *Physics of Fluids*. 压差、可变形通道与一阶滑移边界。
3. Y. Wang, S. Liu, C. Zhuo & C. Zhong (2022). [Investigation of nonlinear squeeze-film damping involving rarefied gas effect in micro-electro-mechanical systems](https://doi.org/10.1016/j.camwa.2022.03.045). *Computers & Mathematics with Applications* **114**, 188–209. [开放预印本](https://arxiv.org/abs/2203.06902)。振动微梁、气体阻尼与 ALE-DUGKS。
4. [A Review of the Complex Flow and Heat Transfer Characteristics in Microchannels](https://doi.org/10.3390/mi14071451). *Micromachines* **14** (2023), 1451. 查阅表 4 与常温空气平均自由程估值。
