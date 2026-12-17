# CFD 论文对比图绘制规范

适用于文献、实验与 CFD 计算结果的单幅曲线对比。默认采用白底、黑色闭合轴框、四边向内刻度、Times 风格衬线字体。用蓝色圆点标参考数据，用黑色实线和虚线区分对照组，用较粗的深红实线标主要结果。

## 给 Codex 的指令

> 先读 `zjd7205/Cfd` 的 `workflow/PAPER_FIGURES.md`。从本次指定的数据和脚本中核对变量定义、单位、归一化方式与统计区间。按下文模板绘制论文对比图。保留各组原始采样位置和曲线差异。根据本次物理量选择坐标轴和范围。实际运行脚本，打开导出图检查刻度、图例、曲线遮挡及裁切，修正后交付可复现脚本、矢量 PDF 和 600 dpi PNG。简述数据来源与绘图命令。数据缺失时明确指出缺项，不用示例曲线填补。

附上本次的**数据路径、列名、分组和主结果**即可。若已有画图脚本，优先复用读数与计算逻辑，只调整绘制与导出部分。用户或期刊指定的尺寸、坐标和交付格式优先。

## 1. 复现参考图的视觉比例

下表按参考图约 2048 × 1745 像素的外观估算。字体和颜色取视觉近似值，参数按 Matplotlib 的 pt 给出。

| 元素 | 默认值 | 验收要点 |
| --- | --- | --- |
| 画布 | 6.827 × 5.817 in，宽高比约 1.174 | 接近方形，略宽。纯白背景，无网格、图内标题、阴影或水印 |
| 绘图区 | 左、下各留 17%，右、上各留 4% | 四边黑框 1.1 pt。批量出图保持轴框对齐 |
| 文字 | STIXGeneral，数学用 STIX | 轴名 18 pt，刻度 16 pt，图例 12.5 pt，常规字重 |
| 主刻度 | 长 5.5 pt，宽 1.0 pt | 四边向内，只在左、下标数字 |
| 次刻度 | 长 2.8 pt，宽 0.65 pt | 线性主刻度间默认 4 根短刻度，对数每十倍区间标 2 至 9，不标数字 |
| 图例 | 左上角，单列，无边框、无底色 | 样线长度 2.8 倍图例字号。遮挡时移到空白角落 |
| 轴名 | 物理量、符号或单位简明齐全 | 变量斜体，缩写与单位正体。图号、长工况说明放在正文图注 |

### 数据与视觉样式一一对应

| 角色 | 使用场景 | 样式 | 绘制层级 |
| --- | --- | --- | --- |
| `ref` | 文献、实验或基准 DNS 的离散点 | 蓝色 `#1A49B5` 实心圆，直径 4.8 pt，白边 0.35 pt，无连线 | 5 |
| `a` | 基线或前一统计窗口 | 黑实线，1.5 pt | 3 |
| `b` | 另一对照或后一统计窗口 | 黑虚线，1.5 pt，实段 7.8 pt、间隔 4.8 pt | 4 |
| `main` | 主要模型或完整统计窗口 | 深红 `#BE2332` 实线，2.2 pt，无标记 | 2 |

图例按表中顺序排列，缺少的角色直接略去。较粗红线垫在黑线下面，重合处仍能看到红边，蓝点始终在最上层。若曲线完全重合，保留真实位置并在图注说明；需要分辨微小差异时另画误差图。禁止人为平移、加噪、平滑或改动数据来拉开曲线。多组图保持同一工况的样式一致。

## 2. 按物理问题选择坐标

- **壁面律剖面**可用半对数横轴。参考版式示例为横轴 `Wall coordinate (+)`，纵轴 $\langle u\rangle^{+}$，横轴范围 0.2 至 250，纵轴范围 0 至 20，纵轴主刻度间隔 5。仅在定义和数据范围都匹配时采用。若含壁面零点，保留原始记录，说明对数图的取点范围，或改用线性轴。禁止拿极小正数替换零。
- **平板转捩与叶片传热**按目标文献选择 $Re_x$、$x/L$ 或 $s/B_x$。绘制 $C_f$、$St$、$Nu$、$C_p$ 时先核对参考量、弧长原点、符号和倍率。对比同一工况的摩阻与传热，优先分图并统一横轴。若纵轴标成 $10^3 C_f$，只对绘图副本乘一次 $10^3$。
- **统计窗口对比**要核对时间、权重与样本数。使用可追溯的全窗口结果，禁止默认把两个窗口的均值等权平均。图例保留实际时间区间。
- **取点与范围**允许每组使用独立的横坐标。确认曲线连接顺序，避免将压力面与吸力面跨支连接。缺测处分段绘制。保留峰值、拐点及两端完整数据，除非任务明确要求局部放大。若参考值来自图片数字化，注明图号、提取方式和误差限制。

## 3. Matplotlib 模板

将下面的代码保存为 `paper.py`，也可以将函数并入已有的无界面脚本。按仓库 Python 3.6.8 后处理环境的语法编写，依赖 NumPy 与 Matplotlib。使用 Matplotlib 自带的 STIX 字体，无需系统安装 Times New Roman 或 LaTeX。

```python
from __future__ import division
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import ticker as mt
from pathlib import Path

STYLE = {
    "font.family": "STIXGeneral", "mathtext.fontset": "stix",
    "text.usetex": False, "font.size": 12.5, "axes.labelsize": 18,
    "xtick.labelsize": 16, "ytick.labelsize": 16, "legend.fontsize": 12.5,
    "axes.linewidth": 1.1, "axes.grid": False, "axes.labelcolor": "black",
    "axes.edgecolor": "black", "xtick.color": "black", "ytick.color": "black",
    "text.color": "black", "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "savefig.transparent": False,
    "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
    "path.simplify": False, "lines.scale_dashes": False,
    "lines.solid_capstyle": "butt", "lines.dash_capstyle": "butt",
    "savefig.bbox": None, "figure.autolayout": False,
    "figure.constrained_layout.use": False,
}
PENS = {
    "ref": dict(ls="none", marker="o", ms=4.8, mec="white", mew=0.35,
                color="#1A49B5", zorder=5),
    "a": dict(color="black", lw=1.5, ls="-", zorder=3),
    "b": dict(color="black", lw=1.5, ls=(0, (7.8, 4.8)), zorder=4),
    "main": dict(color="#BE2332", lw=2.2, ls="-", zorder=2),
}

def paper_plot(stem, series, xlabel, ylabel, logx=False,
               xlim=None, ylim=None, dx=None, dy=None, loc="upper left"):
    with mpl.rc_context(STYLE):
        fig = plt.figure(figsize=(2048/300, 1745/300), dpi=150)
        ax = fig.add_axes([0.17, 0.17, 0.79, 0.79])
        for spine in ax.spines.values():
            spine.set_visible(True)
        for which, length, width in [("major", 5.5, 1.0), ("minor", 2.8, 0.65)]:
            ax.tick_params(axis="both", which=which, direction="in",
                           top=True, right=True, bottom=True, left=True,
                           labeltop=False, labelright=False, labelleft=True,
                           labelbottom=True, length=length, width=width, pad=3.5)
        if logx:
            ax.set_xscale("log")
            ax.xaxis.set_major_locator(mt.LogLocator(base=10, subs=(1.0,)))
            ax.xaxis.set_major_formatter(mt.LogFormatterMathtext(base=10))
            ax.xaxis.set_minor_locator(mt.LogLocator(base=10, subs=range(2, 10)))
        else:
            if dx is not None:
                ax.xaxis.set_major_locator(mt.MultipleLocator(dx))
            ax.xaxis.set_minor_locator(mt.AutoMinorLocator(5))
        if dy is not None:
            ax.yaxis.set_major_locator(mt.MultipleLocator(dy))
        ax.yaxis.set_minor_locator(mt.AutoMinorLocator(5))
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_minor_formatter(mt.NullFormatter())
        for role, label, x, y in series:
            x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
            if x.ndim != 1 or x.shape != y.shape or not x.size:
                raise ValueError("Invalid x/y shape for " + label)
            if not (np.isfinite(x).all() and np.isfinite(y).all()):
                raise ValueError("Check missing values in " + label)
            if logx and np.any(x <= 0):
                raise ValueError("Non-positive log coordinate in " + label)
            ax.plot(x, y, label=label, **PENS[role])
        if xlim is not None:
            ax.set_xlim(*xlim)
        if ylim is not None:
            ax.set_ylim(*ylim)
        ax.set_xlabel(xlabel, labelpad=4)
        ax.set_ylabel(ylabel, labelpad=7)
        ax.legend(loc=loc, frameon=False, numpoints=1, handlelength=2.8,
                  handletextpad=0.7, borderaxespad=0.46, labelspacing=0.39)
        out = Path(stem)
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(str(out) + ".pdf")
        fig.savefig(str(out) + ".png", dpi=600)
        plt.close(fig)
```

### 调用示例

将下面的代码保存为同目录的 `plot_profile.py`。示例假定每组 CSV 首行为表头，前两列依次为已按目标定义处理好的 x、y。运行前换成真实路径和图例，确认表头、分隔符、列序及坐标范围。示例中的图号、符号与时间段只演示排版。

```python
from paper import paper_plot
import numpy as np

def read_xy(path):
    return np.loadtxt(path, delimiter=",", skiprows=1,
                      usecols=(0, 1), unpack=True, ndmin=2)

series = [
    ("ref",  r"Paper $C_G$ (Fig. 4c)", *read_xy("ref.csv")),
    ("a",    r"Case $C_G$, $t=20$–$30$", *read_xy("a.csv")),
    ("b",    r"Case $C_G$, $t=30$–$40$", *read_xy("b.csv")),
    ("main", r"Case $C_G$, $t=20$–$40$", *read_xy("main.csv")),
]
paper_plot("figures/profile", series, "Wall coordinate (+)",
           r"$\langle u\rangle^{+}$", logx=True,
           xlim=(0.2, 250), ylim=(0, 20), dy=5)
```

在数据目录运行 `python plot_profile.py`。输出为 `figures/profile.pdf` 和 `figures/profile.png`。为不同工况指定不同的输出名，避免覆盖既有结果。

若只对比实验与主模型的摩阻，沿用前面的 `read_xy`，将分组与调用换成以下代码。此处假设输入列已经是 $x/L$ 与 $C_f$。

```python
series = [
    ("ref", "Experiment", *read_xy("exp_cf.csv")),
    ("main", "Present model", *read_xy("model_cf.csv")),
]
paper_plot("figures/cf", series, r"$x/L$", r"$C_f$", dx=0.2)
```

## 4. 导出前后检查

- [ ] 核对每条曲线的来源、样本数、首末点和极值。确认数据在轴限内，标注倍率与实际数值一致，分支和缺测处没有误连。
- [ ] 打开实际导出的 PNG，并按论文插入尺寸查看 PDF。检查四边刻度、指数、上下标、负号、图例样线、峰值及边缘散点。图例不能盖住数据。
- [ ] 长标签挤出画布时，先统一调整本组图的轴框边距或科学计数格式。固定画布时避免追加 `tight_layout()` 或 `bbox_inches="tight"`，以免改变组图对齐和留白比例。
- [ ] 默认 PNG 为 4096 × 3490 像素。PDF 保留矢量曲线并核对字体嵌入。需要 Illustrator 编辑时可在关闭图窗前另存 SVG，编辑端安装相同字体。
- [ ] 交付绘图脚本、复现命令和输出路径，并指出任何数据筛选或样式调整。公开仓库只保留通用规范，私有数据和计算结果留在对应工程。
