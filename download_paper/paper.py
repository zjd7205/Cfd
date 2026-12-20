"""Windows-first, local-only DOI browser and command line companion."""
import argparse
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import quote

from playwright.sync_api import Error, sync_playwright

import pku_local
from paper_store import Store, normalize_doi
from site_browser import SiteSession, config, read_config, save_config

HERE = Path(__file__).resolve().parent
ROOT = Path.home() / "CfdPapers"
RG = "https://www.researchgate.net/search"
NO_RESULT = "尚无同源 PDF。请核对结果，手动进入文章页，等加载完再扫描。若站点另存到外站，请手动下载并导入。"


def firefox():
    candidates = [os.environ.get("PAPER_FIREFOX"), shutil.which("firefox")]
    for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if os.environ.get(name):
            candidates.append(Path(os.environ[name]) / "Mozilla Firefox" / "firefox.exe")
    candidates.append("/Applications/Firefox.app/Contents/MacOS/firefox")
    for item in candidates:
        if item and Path(item).is_file():
            return str(item)
    raise ValueError("找不到 Firefox。请安装或用 PAPER_FIREFOX 指定程序路径。")


def open_firefox(doi, rg=False):
    url = RG if rg else "https://doi.org/" + quote(normalize_doi(doi), safe="/")
    subprocess.Popen([firefox(), "-new-tab", url])


def pick_file():
    try:
        import tkinter
        from tkinter import filedialog
        tk = tkinter.Tk()
        tk.withdraw()
        tk.attributes("-topmost", True)
        try:
            return filedialog.askopenfilename(parent=tk, title="选择已获许可的论文",
                                               filetypes=[("PDF", "*.pdf")])
        finally:
            tk.destroy()
    except Exception:
        raise ValueError("未能打开文件选择框。请使用命令行 import 导入本地 PDF。") from None


def launch(pw, headless=False):
    channels = [os.environ["PAPER_CHANNEL"]] if os.environ.get("PAPER_CHANNEL") else [
        "msedge", "chrome", "chromium"]
    for channel in channels:
        if channel not in ("msedge", "chrome", "chromium"):
            raise ValueError("PAPER_CHANNEL 可选 msedge、chrome 或 chromium。")
        try:
            return pw.chromium.launch(channel=None if channel == "chromium" else channel,
                                      headless=headless, chromium_sandbox=True)
        except Error:
            continue
    raise ValueError("找不到可启动的浏览器。请安装 Edge 或 Chrome，或用本工具的 Python 执行 -m playwright install chromium。")


class Desk:
    def __init__(self, browser, store):
        self.store = store
        self.cfg = read_config(store.root)
        self.site = SiteSession(browser.new_context(accept_downloads=True))
        self.doi = ""

    def snapshot(self, message="", error=False):
        valid = self.site.cfg == self.cfg
        rows = self.store.rows()
        if self.store.warning:
            message += " " + self.store.warning
        return dict(self.cfg, root=str(self.store.root), doi=self.doi, message=message,
                    error=error, rows=rows, active=valid and self.site.active,
                    candidates=self.site.labels() if valid else [])

    def act(self, request):
        action = request["action"]
        if action == "pku_check":
            url = pku_local.page_url(request.get("doi", ""))
            subprocess.Popen([firefox(), "-new-tab", url])
            return "已请求常用 Firefox 打开本地检查页。点击检测才会查询出口。"
        if action == "pku_direct":
            return pku_local.launch_direct(request.get("doi", ""))
        if action in ("carsi", "ill"):
            url = ("https://its.pku.edu.cn/service_1_carsi.jsp" if action == "carsi" else
                   "https://www.lib.pku.edu.cn/3wxbz/36gjhjwxcd/index.htm")
            subprocess.Popen([firefox(), "-new-tab", url])
            return "已请求 Firefox 打开北大官方入口。"
        if action == "folder":
            if os.name == "nt":
                os.startfile(str(self.store.root))
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(self.store.root)])
            return "已请求打开文献目录。"
        if action == "refresh":
            return "已刷新文献清单。"
        if action in ("save", "open", "search"):
            cfg = config(request["site"], request["selector"], request["submit"])
            save_config(self.store.root, cfg)
            self.cfg = cfg
            if action == "save":
                return "已保存到本机。网址不会写入仓库或文献清单。"
        doi = normalize_doi(request["doi"])
        self.doi = doi
        if action in ("pku", "rg"):
            rg = action == "rg"
            source = "ResearchGate" if rg else "北大期刊"
            self.store.record(doi, "待手动查阅", source)
            open_firefox(doi, rg)
            return ("请在 Firefox 粘贴 DOI 搜索，必要时手动申请。" if rg else
                    "已请求 Firefox 打开期刊。请核对机构授权，下载后回到本页导入。")
        if action == "missing":
            row = self.store.record(doi, "待补全文", "手工登记", request["note"])
            return "此 DOI 已有 PDF，保留原记录。" if row["pdf"] else "已登记到缺文清单。"
        if action == "extract":
            return "已提取分页文本 " + self.store.extract(doi)["text"]
        if action == "import":
            path = pick_file()
            if not path:
                return "已取消选择。"
            self.store.record(doi, "待导入", "本地文件")
            return self.store.ingest(doi, path, "本地文件")["note"]
        if action in ("search", "open"):
            self.store.record(doi, "待查结果", "自定义站点")
            self.site.open(self.cfg, doi)
            if action == "open":
                return "已打开站点。可在站内操作，并单击目标输入框，回到本页重填。"
        if self.site.cfg != self.cfg:
            raise ValueError("当前配置已修改，请重新打开站点。")
        if action in ("search", "focused", "scan"):
            choices = self.site.scan(doi) if action == "scan" else self.site.search(doi, action == "focused")
            self.store.record(doi, "待选文件" if choices else "未发现同源 PDF", "自定义站点")
            return f"发现 {len(choices)} 个候选。请在结果页核对题名及 DOI 再选择。" if choices else NO_RESULT
        if action == "download":
            row = self.site.download(doi, int(request["index"]), self.store)
            return f"已保存 {row['pages']} 页。{row['note']}"
        raise ValueError("未知操作。")


def gui(browser, store, initial=""):
    desk = Desk(browser, store)
    desk.doi = initial
    screen = browser.new_context(no_viewport=True)
    ui = screen.new_page()
    address = (HERE / "browser.html").as_uri()
    ui.goto(address)
    start = ui.url
    # No HTTP service, exposed Python callbacks, or shared context with external pages.
    def show(message, error=False):
        if ui.url == start:
            ui.evaluate("s=>window.updateState(s)", desk.snapshot(message, error))

    try:
        show("输入 DOI，选择访问入口。第三站网址只需在本机配置一次。")
        while not ui.is_closed() and ui.url == start:
            event = ui.evaluate("() => typeof window.takeAction==='function' ? "
                                "window.takeAction() : null")
            if event == "reset":
                show("已重新加载。")
            elif event:
                try:
                    message = desk.act(event)
                except ValueError as exc:
                    show(str(exc), True)
                except Error:
                    show("页面超时、已跳转或选择器不可用。请检查站内页面，登录或验证须手动完成。", True)
                except OSError:
                    show("无法访问文件或程序，请检查权限、剩余空间及打开的 CSV。", True)
                else:
                    show(message)
                if event["action"] in ("search", "focused", "download") and not ui.is_closed():
                    ui.bring_to_front()
            ui.wait_for_timeout(180)
    except Error:
        if not ui.is_closed() and browser.is_connected():
            raise


def query(browser, store, args):
    """Use the locally configured site only, never log its URL or page content."""
    cfg = read_config(store.root)
    if not cfg["site"]:
        raise ValueError("请先在图形界面保存第三站配置。")
    session = SiteSession(browser.new_context(accept_downloads=True))
    session.open(cfg, args.doi)
    choices = session.search(args.doi)
    if not choices:
        raise ValueError(NO_RESULT)
    if not args.download:
        store.record(args.doi, "待核对候选", "自定义站点")
        return dict(doi=args.doi, candidates=len(choices), downloaded=False)
    if len(choices) != 1:
        raise ValueError("有多个候选，请在图形界面核对并选择所需文件。")
    return session.download(args.doi, 0, store, require_match=True)


def main():
    parser = argparse.ArgumentParser(description="本地单篇论文浏览器。默认打开控制页。")
    parser.add_argument("--root", type=Path, default=ROOT, help="本地文献目录，默认 ~/CfdPapers")
    sub = parser.add_subparsers(dest="action")
    sub.add_parser("gui").add_argument("doi", nargs="?", default="")
    sub.add_parser("list")
    sub.add_parser("extract").add_argument("doi")
    p = sub.add_parser("import")
    p.add_argument("doi")
    p.add_argument("file", type=Path)
    p = sub.add_parser("missing")
    p.add_argument("doi")
    p.add_argument("note")
    for name in ("pku", "rg"):
        sub.add_parser(name).add_argument("doi")
    p = sub.add_parser("query")
    p.add_argument("doi")
    p.add_argument("--authorized", action="store_true", required=True, help="用户已确认该站允许自动检索")
    p.add_argument("--download", action="store_true", help="仅已获自动下载许可时，获取唯一候选")
    p.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    if hasattr(args, "doi") and args.doi:
        args.doi = normalize_doi(args.doi)
    args.action = args.action or "gui"
    root = args.root.expanduser().resolve()
    if root.is_relative_to(HERE) or (root.is_relative_to(HERE.parent) and (HERE.parent / ".git").exists()):
        raise ValueError("请将文献目录放在仓库之外。")
    store = Store(root)
    if args.action == "list":
        result = store.rows()
    elif args.action == "extract":
        result = store.extract(args.doi)
    elif args.action == "import":
        store.record(args.doi, "待导入", "本地文件")
        result = store.ingest(args.doi, args.file, "本地文件")
    elif args.action == "missing":
        result = store.record(args.doi, "待补全文", "手工登记", args.note)
    elif args.action in ("pku", "rg"):
        result = store.record(args.doi, "待手动查阅", "北大期刊" if args.action == "pku" else "ResearchGate")
        open_firefox(args.doi, args.action == "rg")
    else:
        if args.action == "query":
            store.record(args.doi, "检索尚未完成", "自定义站点")
        with sync_playwright() as pw:
            browser = launch(pw, getattr(args, "headless", False))
            try:
                if args.action == "gui":
                    return gui(browser, store, getattr(args, "doi", ""))
                try:
                    result = query(browser, store, args)
                except (ValueError, Error) as exc:
                    why = str(exc) if isinstance(exc, ValueError) else "页面操作失败，请在界面核对。"
                    store.record(args.doi, "待手动核对", "自定义站点", why)
                    raise
            finally:
                browser.close()
    if store.warning:
        print(store.warning, file=sys.stderr)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    try:
        main()
    except (ValueError, OSError, Error) as exc:
        print(str(exc) if isinstance(exc, ValueError) else "文件或浏览器操作失败，请在图形界面核对。", file=sys.stderr)
        sys.exit(1)
