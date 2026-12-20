# 论文浏览器 · 按 DOI 查找单篇论文

## 服务器版

GPT 或 Codex 执行第三入口时，使用 [paper_server.py](paper_server.py)。服务器从脚本第 2 行读取固定检索页，在站内按 DOI 提交单篇查询，不访问用户电脑的 site.json。安装条件、授权范围和结果核对见 [PAPER_ACCESS.md 第 3 节](../PAPER_ACCESS.md)。仓库是公开的，配置中不得放账号、令牌或私有链接。

## 按项目维护已读和待补清单

GPT 或 Codex 在执行[论文流程](../PAPER_ACCESS.md)时维护清单。用户只需指定课题，或在对话中补交所缺文献。下载成功后还要核对正文，下载器不会直接把 PDF 标成已读。

| 每个课题各一份 | 何时更新 |
|---|---|
| [paper_list.md](templates/paper_list.md) | 读到正文并核对证据后，记题名、DOI、版本入口、页码、图表和限制。下次先从这里查。 |
| [paper_lack.md](templates/paper_lack.md) | 明确缺全文、章节、附件、终版或待核验，写出具体所需材料和理由。用户补齐并复核后再移除。 |

### 给执行任务的 GPT / Codex

先读取目标仓库与分支上对应课题的两表，文件已存在时务必在最新副本上操作。可以直接用 GitHub 工具编辑 Markdown，或在服务器运行 [paper_index.py](paper_index.py)。此脚本仅用 Python 标准库，在本次任务的工作副本内读写，不联网、不上传。无需用户在个人电脑运行。

下例在 Cfd 根目录执行。将 `TASK` 换成目标项目的课题目录，将 `BATCH` 换成仓库外本次变动的 UTF-8 JSON 文件。已有两表时从 `check` 开始。没有变动时只运行 `check` 和 `remind`。

```bash
set -e
TASK="../project/docs/topic"
BATCH="../changes.json"
APP="download_paper/paper_index.py"
python3 -B "$APP" "$TASK" init
python3 -B "$APP" "$TASK" check
python3 -B "$APP" "$TASK" apply "$BATCH"
python3 -B "$APP" "$TASK" check
python3 -B "$APP" "$TASK" remind
```

`init` 只补建缺少的表。每个条目的五个字符串按对应表头排列，日期用 YYYY-MM-DD。下例仅演示格式，示例题名和 DOI 不用于真实检索。

```json
[
  {
    "read": ["10.1234/example", "示例论文 · 甲", "[作者稿](https://example.org/manuscript)", "第 6 页表 2，条件仅适用于层流", "2026-12-20"],
    "lack": ["10.1234/example", "示例论文 · 甲", "待补终版", "已核作者稿，补期刊版以复核表 2 的单位", "2026-12-20"]
  },
  {
    "lack": ["ref:author-book-ed2", "示例书 · 乙 · 第 2 版", "缺章节", "补第 4 章第 81–88 页，核入口边界条件", "2026-12-20"]
  }
]
```

- 单条可仅有 `read` 或 `lack`。两者都有时标识要一致。允许的缺口为「缺全文」「缺章节」「缺附件」「待补终版」「待核验」。同表标识唯一，支持 DOI、`ISBN:`、`arXiv:`、`ref:`。同一书不同版次分开登记。
- 相同记录重复执行会保留原行。更新已有行时，先合并旧证据和新证据，再在该项中加 `"replace": true`。只补齐一部分时，把剩余需求写回 `lack`。全补齐时，在只含 `read` 的记录上加 `"resolve": true`，如原行有改动也加 `"replace": true`。工具不会自行判断用户的补件是否完整。
- 手写说明放在 `<!-- papers:start -->` 和 `<!-- papers:end -->` 区域以外。若旧文件不含标记，先阅读旧内容，保留笔记并合并进模板，禁止直接覆盖。单元格使用单行文字，链接避免含访问凭据或临时下载参数。
- 提交前检查差异，按目标仓库规则同步两表和获准归档的原件，按提交号回读。回复用户时根据 `remind` 列出仍需补交的项目，优先列影响本题的缺口。提交不含临时 JSON、下载日志或认证信息。工具无定时提醒功能。

清单工具独立测试可在 `download_paper/` 目录执行 `python3 -B -m unittest test_paper_index -v`，不需要浏览器或站点账号。

## Windows 桌面版

以下说明适用于在 Windows 本机运行的控制页。用 Firefox 处理学校与 ResearchGate 访问，用 Edge 或 Chrome 的独立窗口在用户指定的网站内输入 DOI、查找 PDF。程序不监听网络端口，不读取系统浏览器的登录文件。阅读及研究交接见 [PAPER_ACCESS.md](../PAPER_ACCESS.md)。

## 初次准备

需要 Windows 10/11、完整的 Python 3.10 或更高版本（含 pip、venv、Tk）、Microsoft Edge 或 Chrome。入口一和二另需 Firefox。建议使用 Python 3.12。Git 仅在通过 git clone 下载时需要。第一次运行需联网安装 [依赖](requirements.txt)。

**已经有 Cfd 仓库**时，在干净的 main 工作副本的仓库根目录执行。若有未提交的本地修改，先保留修改，或在另一个空目录下载。

```powershell
git pull --ff-only origin main
if ($LASTEXITCODE -eq 0) { .\download_paper\start.cmd }
```

**还没有本地副本**时，在准备放置项目的文件夹里执行以下一行。也可以直接下载 GitHub ZIP，解压后双击 download_paper 内的 start.cmd。

```powershell
git clone --depth 1 https://github.com/zjd7205/Cfd.git Cfd; if ($LASTEXITCODE -eq 0) { .\Cfd\download_paper\start.cmd }
```

启动器在 `%LOCALAPPDATA%\CfdPaperBrowser\venv` 创建独立环境。启动后保留终端，关闭控制页退出。直接双击 browser.html 没有 Python 后端。若要自测，在仓库根目录运行 `.\download_paper\start.cmd test`。测试用生成的 PDF 和模拟检索页，不访问配置中的网站。若看到 skipped，说明对应测试没有运行。

## 01　北大期刊

| 使用环境 | 配置 |
|---|---|
| 已接入北大校园网，仅使用系统代理 | 登录校园网网关。将专用 Firefox 的「设置 → 常规 → 网络设置 → 设置」改为「不使用代理」。日常浏览器保持原配置。 |
| 还开启了 Clash Verge Rev 的 TUN | 在规则模式下，右键当前订阅 → 编辑规则 → 前置规则，添加 `PROCESS-NAME,firefox.exe,DIRECT` 并保存。可参考 [YAML 片段](firefox-direct.yaml)。保留其他已有规则。在连接记录中核实 Firefox 是否命中 DIRECT。 |
| 校外 | 普通直连使用所在地网络。优先尝试 [CARSI](https://its.pku.edu.cn/service_1_carsi.jsp)。必须使用校园 IP 时，按[北大计算中心说明](https://its.pku.edu.cn/service_1_vpn.jsp)选择「全网模式（电子资源）」。仅选「北大内网」无法把外部期刊切到校园出口。注意全网模式可能影响其他应用。 |

手动设置的进程规则对全部 Firefox 窗口生效。程序不修改系统代理、VPN、系统路由或原浏览器配置。若不再需要手动规则，删除新增规则并恢复原 Firefox 代理选项即可。参考 [Firefox 代理设置](https://support.mozilla.org/en-US/kb/connection-settings-firefox) 和 [Clash Verge 规则](https://www.clashverge.dev/guide/rules.html)。

使用已知学校订阅年份内的非开放论文检验。点「打开期刊」并在 Firefox 核实 Peking University 机构标识和全文权限。随后打开同一平台另一篇已订文章，检查登录能否复用。保持同一常规浏览器配置，避免退出时自动清理需复用的站点数据。会话过期仍须重新认证。根据[北大管理办法第五、六条](https://its.pku.edu.cn/download/pkulibglbf.pdf)，订阅文献由本人正常查阅下载，再点「导入本地 PDF」。

<a id="local-check"></a>

### 本地对照检查

1. **先用原窗口。** 点「当前 Firefox 检查」，或把解压后的 [pku_check.html](pku_check.html) 拖进平时能读论文的浏览器。独立使用 HTML 不需要安装程序。填入 DOI 后点击「打开论文」，在新标签核对机构、正文和 PDF。已有可用的文件，无须再下载。主界面「刷新清单」只重读本地记录。
2. **有疑问时再对照。** 点「独立直连检查」，或在 Windows 双击 [pku_direct.cmd](pku_direct.cmd)。同目录须保留 [pku_local.py](pku_local.py) 和检查页。只需 Python 3.10+ 标准库，优先 Firefox，找不到或启动进程失败时尝试 Edge。新窗口使用临时配置，要求浏览器不走代理，不继承原来的 Cookie、登录或扩展。用完先关闭独立窗口，再关启动器。程序会尝试清理本次临时目录，文件占用或提前退出时可能保留在 `%LOCALAPPDATA%\Temp\CfdPku-*`。
3. **在同一窗口逐项核实。** 「检测出口归属」可跳过。点击后检查页向 [RIPEstat](https://stat.ripe.net/) 查询该请求的公网 IP，再向同一服务查询该 IP 的登记单位，不发送 DOI、浏览器凭据或文件。按站点分流时，查看分流软件中出版商及 PDF 主机的实际连接。登记为教育网不等于北大，DIRECT 不排除系统 VPN 或 TUN。也可用[北大网络服务](https://its.pku.edu.cn/)辅助判断。
4. **判断差异。** 原窗口成功而临时窗口失败，先检查登录状态，两个窗口的会话本来就不同。若两边均显示北大且同平台已订文献可读，单篇仍显示 No Access，核查资源类型、卷年和具体授权。校外想保留本地出口时，先核实平台是否支持 CARSI。有需要时使用[文献传递](https://www.lib.pku.edu.cn/3wxbz/36gjhjwxcd/index.htm)。

页面不会自动访问期刊或后台刷新。单个检查页内，同一 DOI 仅在选了「超时或加载不完整」且等待至少 45 秒后可再手动打开一次。验证、拒绝、限流、登录或购买提示均停止重复打开。等候时间以站点更严格的要求为准。切换或重载页面会重置计数。检查报告包含 DOI 和手动选择的结果，不保存 IP，请勿公开报告。

导入时会检查可提取文字的单页 Cambridge Core Share 分享卡，以及带目标 DOI 加 `.c数字` 标识的单页勘误。识别到时保留原记录，提示查阅出版商链接或按勘误 DOI 单独登记。早期 Elsevier 论文可能仅印有 PII。工具会提示首页 PII 是否匹配相应格式的 DOI 后缀，严格下载校验仍要求完整 DOI。仍需人工核对正文和版本。

## 02　ResearchGate

在同一 Firefox 中本人登录 [ResearchGate](https://www.researchgate.net/search)。点「复制并打开」，在站内粘贴 DOI，核对题名与版本。若剪贴板权限未开启，手动复制。可以查看全文时按实际许可处理，只有预览时登记缺文。若需要向作者发起 Request full-text，请本人确认后发送，发出后无法撤回。可用备注记录申请日期，避免重复。可选英文草稿如下。

> Dear author, I am studying your paper [title, DOI] for my doctoral research. Could you share a version that you are permitted to distribute, or a link to a repository copy? Thank you for your time.

遵守[平台条款](https://www.researchgate.net/terms-of-service)与[申请说明](https://help.researchgate.net/research-and-publications/discovering-and-requesting-research)。工具只打开搜索首页，不操作账号或发送消息。若 Firefox 安装在自定义位置，在 PowerShell 通过环境变量 PAPER_FIREFOX 指定 firefox.exe 完整路径，再运行启动器。

## 03　在指定网站内填写 DOI（桌面版）

1. 在顶部填 DOI 或 doi.org 论文链接。在第三栏填**带检索框的固定 HTTPS 首页**，例如你自己使用的网站入口。不要填下载直链、包含查询参数或密钥的 URL。程序不会向网址尾部拼 DOI。首页仅保存在用户主目录下的 `CfdPapers\site.json`，不会写入论文 CSV。
2. 确认网站允许自动检索后，勾选复选框，点「保存并搜索 DOI」。程序优先匹配明确标注 DOI 的输入框，其次匹配搜索框。没有唯一目标时停止，默认提交方式为回车。若需要登录，先点「仅打开」，在临时窗口自行登录，单击搜索框，再切回控制页点「在已聚焦的框中重填」。退出整个程序后清除临时会话。
3. 若每次均需手点，展开「指定搜索框和提交按钮」。填真实页面对应的 CSS 选择器。例如搜索框为 `<input id="doi">` 时填 `#doi`，检索按钮为 `<button id="search">` 时填 `#search`。这两个只是示例。不要填网页脚本。页面大幅改版、需要验证码或页面明确拒绝自动操作时，改用手动方式。
4. 程序只在配置站点的相同协议、主机和端口内填写和扫描。会检查检索前后新增的 PDF 元数据、链接、嵌入对象及同站下载事件。慢加载、需要点文章标题、由脚本生成文件时，先在站内打开目标结果，再回控制页点「扫描结果页 PDF」。优先使用最新打开的同源标签，关闭多余结果页。若首页重定向到另一域名，请核实后填写最终检索首页。
5. 核对结果和下载许可，选定一个候选，点「下载所选 PDF」。跨站 CDN、特殊阅读器或无可识别文件时，可在常规浏览器中本人下载，再导入。第三入口不用于北大订阅、ResearchGate 或禁止自动化的来源。它使用独立 Chromium 会话和系统当前网络，Firefox 的分流规则不作用于它。
6. 想让**本地 Codex**直接处理时，可在配置完成后使用 [命令行流程](../PAPER_ACCESS.md)。每次只查一篇，命令行自动保存要求只有一个候选且其前三页有目标 DOI 文字，否则转人工。没有 DOI 的旧文献使用常规检索，另列清单。

## 文件、隐私与核验

| 用户主目录下的 CfdPapers 文件 | 用途 |
|---|---|
| site.json | 第三入口和两个可选选择器。只保留固定入口，不填用户信息。 |
| papers.sqlite3、papers.csv | 索引及可用 Excel 打开的 UTF-8 清单。修改索引用控制页，CSV 可重新生成。 |
| missing_papers.csv | 本地尚无 PDF 的记录。需要继续核验的文件请同时看总表的状态。 |
| pdf/ | 按 SHA-256 保存 PDF。相同文件去重。同一 DOI 换版本时切换索引并保留旧文件。 |
| text/ | 用户点「按页导出」后写入文本，页码从 PDF 第一页开始。 |

单篇导入上限 100 MiB。须为可解析的未加密 PDF。导入时检查前三页 DOI 文字。文件格式合格不代表版本、页数或论文身份正确。复核首页、版本及参考文献是否完整。公式与图表务必回到 PDF 检查。文件与配置均为本机明文，勿存入公开仓库或共享同步文件夹。仅向模型提供有权处理的内容。工具不会自动向 GPT、GitHub 或第三方上传论文。

遇到启动问题，检查 `py -3 --version`、pip 网络和 Edge 安装。可设 `$env:PAPER_CHANNEL='chrome'` 强制使用 Chrome。也可用虚拟环境的 Python 运行 `-m playwright install chromium` 后选择 chromium。若自测出现浏览器跳过，请先解决安装问题。程序未针对未提供的网址做适配，是否能自动完成取决于站点的输入框、提交方式及结果页结构。
