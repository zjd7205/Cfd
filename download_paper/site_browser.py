"""One DOI at a time in a temporary, isolated Playwright context."""
import ipaddress
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error, TimeoutError as PlaywrightTimeout

from paper_store import normalize_doi

BLOCKED = ("pku.edu.cn", "researchgate.net", "researchgate.com", "localhost", "local")


def origin(url):
    """Only an HTTPS web origin, never a local file or credentials in a URL."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
        port = parts.port or 443
        if (parts.scheme != "https" or parts.username is not None or "." not in host
                or "\\" in url or any(ord(ch) <= 32 for ch in url)
                or any(host == x or host.endswith("." + x) for x in BLOCKED)):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:
                return None
        except ValueError:
            if host.rsplit(".", 1)[-1].isdigit():
                return None
        return host, port
    except (ValueError, UnicodeError):
        return None


def config(site="", selector="", submit=""):
    site = site.strip()
    if not origin(site) or urlsplit(site).query or "?" in urlsplit(site).fragment:
        raise ValueError("请填允许站内检索的稳定 HTTPS 首页，去掉查询参数。北大和 ResearchGate 请走前两项。")
    if any(len(x) > 2048 or not x.isprintable() for x in (site, selector, submit) if x):
        raise ValueError("配置含无效字符或过长。")
    return dict(site=site, selector=selector.strip(), submit=submit.strip())


def read_config(root):
    path = root / "site.json"
    if not path.exists():
        return dict(site="", selector="", submit="")
    try:
        return config(**json.loads(path.read_text(encoding="utf-8")))
    except (TypeError, AttributeError, ValueError):
        raise ValueError("本机 site.json 无效，请移走该文件后重新配置。") from None


def save_config(root, cfg):
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=root, delete=False) as f:
            temp = Path(f.name)
            json.dump(config(**cfg), f, indent=2, ensure_ascii=False)
        os.replace(temp, root / "site.json")
    finally:
        if temp:
            temp.unlink(missing_ok=True)


# Never guess between tied form fields. Login forms and non-text fields are excluded.
INPUTS = 'input:not([type]),input[type=text i],input[type=search i],input[type=url i],textarea'
SCORE = """els => els.map(e => {
  if (e.disabled || e.readOnly || !e.getClientRects().length ||
      getComputedStyle(e).visibility === 'hidden' || e.form?.querySelector('input[type=password]')) return -1;
  const desc = [e.name,e.id,e.placeholder,e.title,e.getAttribute('aria-label'),
    ...Array.from(e.labels || [], l => l.textContent)].join(' ');
  if (/doi/i.test(desc)) return 3;
  if (e.type==='search' || e.getAttribute('role')==='searchbox' ||
      /search|query|搜索|检索|查找|查询|检索词/i.test(desc) || e.name==='q') return 2;
  return -1;
})"""
LINKS = """() => {
 const out = [];
 const add = (href,label) => {
   if (!href || href.startsWith('#')) return;
   try {out.push([new URL(href,document.baseURI).href, label.trim().slice(0,120)])} catch {}
 };
 if(document.contentType==='application/pdf' || /[.]pdf$/i.test(location.pathname))
   add(location.href,'当前 PDF');
 for (const e of document.querySelectorAll('meta[name="citation_pdf_url" i],link[type="application/pdf" i]'))
   add(e.content || e.href,'论文元数据 PDF');
 for (const e of document.querySelectorAll('a[href],iframe[src],object[data],embed[src]')) {
   const raw=e.getAttribute('href') || e.getAttribute('src') || e.getAttribute('data');
   const label=(e.innerText || e.title || e.getAttribute('aria-label') || '').trim();
   if (e.type==='application/pdf' || e.hasAttribute('download') ||
       /[.]pdf(?:$|[?#])|[/=]pdf(?:[/#?&]|$)|download/i.test(raw || '') || /pdf|下载全文|下载|download/i.test(label))
     add(raw,label || 'PDF 链接');
   if(out.length>=100) break;
 }
 return out;
}"""


class SiteSession:
    def __init__(self, context):
        self.context = context
        self.cfg = {}
        self.doi = ""
        self.before = set()
        self.pending = []
        self.options = []
        self.scanned = None
        context.set_default_timeout(6500)
        context.on("page", lambda page: page.on("download", self._receive))

    def _receive(self, download):
        if self.doi and origin(download.url) == origin(self.cfg["site"]):
            self.pending.append(download)

    @property
    def active(self):
        return bool(self.doi and (self.pending or self._pages()))

    def _pages(self):
        return [p for p in self.context.pages if not p.is_closed() and
                self.cfg and origin(p.url) == origin(self.cfg["site"])]

    def current(self, doi):
        if normalize_doi(doi) != self.doi:
            raise ValueError("DOI 已变化，请重新发起站内检索。")
        pages = self._pages()
        if not pages:
            raise ValueError("没有同源站点页。若跳转了域名，请核对后填写最终检索页的 HTTPS 地址。")
        return pages[-1]

    def open(self, cfg, doi):
        self.doi = ""
        self.options.clear()
        self.scanned = None
        for page in list(self.context.pages):
            page.close()
        self.pending.clear()
        self.before.clear()
        self.cfg, self.doi = config(**cfg), normalize_doi(doi)
        page = self.context.new_page()
        page.goto(self.cfg["site"], wait_until="domcontentloaded", timeout=30000)
        return self.current(doi)

    def _field(self, page, focused):
        frames = [f for f in page.frames if origin(f.url) == origin(page.url)]
        if focused or self.cfg["selector"]:
            css = INPUTS if focused else self.cfg["selector"]
            picks = []
            for f in frames:
                loc = f.locator("css=" + css)
                if focused:
                    index = loc.evaluate_all("els => els.indexOf(document.activeElement)")
                    if index < 0:
                        continue
                    indices = [index]
                else:
                    indices = range(min(loc.count(), 30))
                for i in indices:
                    field = loc.nth(i)
                    if field.is_visible() and field.evaluate(
                            "(e,s) => e.matches(s) && !e.form?.querySelector('input[type=password]')", INPUTS):
                        picks.append((f, field))
        else:
            ranked = []
            for f in frames:
                fields = f.locator(INPUTS)
                for i, score in enumerate(fields.evaluate_all(SCORE)):
                    if score > 0:
                        ranked.append((score, f, fields.nth(i)))
            best = max((r[0] for r in ranked), default=0)
            picks = [(f, field) for s, f, field in ranked if s == best]
        if len(picks) != 1:
            raise ValueError("请在站点页单击 DOI 搜索框，再回到控制页按聚焦填入，或设置唯一的 CSS 选择器。")
        return picks[0]

    def search(self, doi, focused=False):
        page = self.current(doi)
        self.options.clear()
        self.pending.clear()
        for attempt in range(9):
            try:
                frame, field = self._field(page, focused)
                break
            except ValueError:
                if focused or attempt == 8:
                    raise
                page.wait_for_timeout(400)
        if origin(frame.url) != origin(self.cfg["site"]):
            raise ValueError("请在已配置的同源检索页操作。")
        # Ignore pre-existing PDFs (instructions, example results) during this lookup.
        self.before.clear()
        self.scan(doi)
        self.before = {value for kind, value, _ in self.options if kind == "link"}
        self.options.clear()
        field.fill(self.doi)
        if self.cfg["submit"]:
            button = frame.locator("css=" + self.cfg["submit"])
            if button.count() != 1 or not button.evaluate(
                    "e => e.matches('button,input[type=submit],input[type=button],[role=button]')"):
                raise ValueError("提交选择器须唯一匹配搜索按钮。也可留空使用回车。")
            button.click()
        else:
            field.press("Enter")
        previous = None
        stable = 0
        for _ in range(14):
            if not page.is_closed():
                page.wait_for_timeout(400)
            elif self._pages():
                self._pages()[-1].wait_for_timeout(400)
            self.scan(doi)
            current = tuple((k, v) for k, v, _ in self.options)
            stable = stable + 1 if current and current == previous else 0
            previous = current
            if stable >= 2:
                break
        return self.labels()

    def labels(self):
        return [{"index": i, "label": item[2]} for i, item in enumerate(self.options)]

    def scan(self, doi):
        if normalize_doi(doi) != self.doi:
            raise ValueError("DOI 已变化，请重新检索。")
        self.options = [("pending", d, "浏览器已收到的文件 " + str(i+1))
                        for i, d in enumerate(self.pending)]
        if not self._pages() and self.options:
            self.scanned = None
            return self.labels()
        page = self.current(doi)
        self.scanned = (page, page.url)
        seen = self.before.copy()
        for frame in page.frames:
            if origin(frame.url) != origin(self.cfg["site"]):
                continue
            try:
                links = frame.evaluate(LINKS)
            except Error:
                continue  # A result frame may still be navigating.
            for link, label in links:
                if origin(link) != origin(self.cfg["site"]) or link in seen:
                    continue
                seen.add(link)
                self.options.append(("link", link, label[:120] or "PDF"))
        return self.labels()

    def download(self, doi, index, store, *, require_match=False):
        if normalize_doi(doi) != self.doi or not 0 <= index < len(self.options):
            raise ValueError("请重新检索当前 DOI 并选择结果。")
        kind, item, _ = self.options[index]
        if kind == "pending":
            received = item
        else:
            page = self.current(doi)
            if self.scanned != (page, page.url):
                raise ValueError("页面已变化，请重新扫描。")
            # Use the browser's own single-file download. No exported cookies or local API server.
            try:
                with page.expect_download(timeout=20000) as event:
                    page.evaluate("""u => { const a=document.createElement('a'); a.href=u;
                        a.download='paper.pdf'; document.body.append(a); a.click(); a.remove(); }""", item)
                received = event.value
            except PlaywrightTimeout:
                raise ValueError("站点未返回浏览器下载。请检查页面，必要时手动保存 PDF 后导入。") from None
        if origin(received.url) != origin(self.cfg["site"]) or received.failure():
            raise ValueError("文件下载失败或已跨站，请核对来源后手动导入。")
        path = received.path()
        if not path:
            raise ValueError("未收到可读取的本地文件。")
        result = store.ingest(self.doi, path, "自定义站点", require_match=require_match)
        self.options.clear()
        self.pending.clear()
        return result
