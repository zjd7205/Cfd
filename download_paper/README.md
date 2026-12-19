# 论文浏览器 · 按 DOI 查找单篇论文

## 服务器版

GPT 或 Codex 执行第三入口时，使用 [paper_server.py](paper_server.py)。服务器从脚本第 2 行读取固定检索页，在站内按 DOI 提交单篇查询，不访问用户电脑的 site.json。安装条件、授权范围和结果核对见 [PAPER_ACCESS.md 第 3 节](../PAPER_ACCESS.md)。仓库是公开的，配置中不得放账号、令牌或私有链接。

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

规则对全部 Firefox 窗口生效。程序不修改代理、VPN、系统路由和浏览器偏好。若不再需要，删除新增规则并恢复原 Firefox 代理选项即可。参考 [Firefox 代理设置](https://support.mozilla.org/en-US/kb/connection-settings-firefox) 和 [Clash Verge 规则](https://www.clashverge.dev/guide/rules.html)。

使用已知学校订阅年份内的非开放论文检验。点「打开期刊」并在 Firefox 核实 Peking University 机构标识和全文权限。随后打开同一平台另一篇已订文章，检查登录能否复用。保持同一常规浏览器配置，避免退出时自动清理需复用的站点数据。会话过期仍须重新认证。根据[北大管理办法第五、六条](https://its.pku.edu.cn/download/pkulibglbf.pdf)，订阅文献由本人正常查阅下载，再点「导入本地 PDF」。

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
