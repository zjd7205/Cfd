# 只改下一行。把带 DOI 搜索框的固定 HTTPS 网址粘贴在英文双引号之间，保存为 UTF-8。
SITE_URL = "https://sci-hub.ren/"

# 以下为服务器端代码。不要在此文件中写账号、密码、Cookie、密钥或带令牌的链接。
# Python 3.10+ 依赖：lxml、pypdf。动态页面另需 Playwright 与 Chromium。
# 配置检查：python3 paper_server.py --check
# 单篇调用：python3 paper_server.py "10.1234/example" --out /tmp/papers
# 仅在网站允许自动检索与下载、且有权使用文献时调用。程序不登录、不上传、不常驻。

import argparse
import hashlib
import http.cookiejar
import io
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import socket
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, HTTPCookieProcessor, Request

MAX_BYTES = 100 * 1024 * 1024
MAX_HTML = 5 * 1024 * 1024
NO_LINK = "未找到可确认的同站 PDF，可能需要人工进入文章页。"
DENIED = "需要登录、验证或访问权限，已停止。"


class DynamicPage(ValueError):
    pass


def _origin(url):
    try:
        p = urlsplit(url)
        host = (p.hostname or "").encode("idna").decode("ascii").lower().rstrip(".")
        if (p.scheme != "https" or p.username is not None or "." not in host
                or not re.fullmatch(r"[a-z0-9.-]+", host) or not host[-1].isalpha()
                or any(c.isspace() or ord(c) < 32 for c in url) or chr(92) in url
                or any(host == d or host.endswith("." + d) for d in
                       ("localhost", "local", "internal", "pku.edu.cn", "researchgate.net", "researchgate.com"))):
            raise ValueError
        return host, p.port or 443
    except (UnicodeError, ValueError):
        raise ValueError("需要允许自动查询的公开 HTTPS 检索页。学校订阅与 ResearchGate 请走原有入口。") from None


def _home():
    site = SITE_URL.strip()
    if not site:
        raise ValueError('尚未设置网址。请在文件第 2 行 SITE_URL = "" 的双引号中填写检索页。')
    _origin(site)
    if urlsplit(site).query or "?" in urlsplit(site).fragment:
        raise ValueError("请填写无临时参数、登录信息或令牌的固定检索页。")
    return site


def _same(url):
    try:
        return _origin(url) == _origin(_home())
    except ValueError:
        return False


def _guard(url):
    if not _same(url):
        raise ValueError("检索或下载跳转至其他站点，已停止。")
    host, port = _origin(url)
    records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not records or any(not ipaddress.ip_address(item[4][0]).is_global for item in records):
        raise ValueError("服务器未解析到可用的公网地址。")


def _doi(value):
    s = re.sub(r"^doi\s*[:：]\s*", "", value.strip(), flags=re.I)
    if re.match(r"^https?://(?:dx\.)?doi\.org/", s, re.I):
        s = unquote(urlsplit(s).path[1:])
    if (not re.fullmatch(r"10\.[0-9]{4,9}/\S+", s) or not s.isprintable()
            or len(s) > 2048 or chr(92) in s or "\ufffd" in s):
        raise ValueError("请输入单篇论文的 DOI 或 doi.org 链接。")
    return s.lower()


class SameSiteRedirect(HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _guard(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _request(opener, url, data=None):
    _guard(url)
    req = Request(url, data=data, headers={"User-Agent": "CfdPaperReader/1.0",
                                          "Accept": "text/html,application/pdf,application/xhtml+xml"})
    try:
        with opener.open(req, timeout=25) as res:
            end = res.geturl()
            if not _same(end):
                raise ValueError("返回地址越出已配置的站点。")
            mime = res.headers.get_content_type()
            limit = MAX_HTML if "html" in mime else MAX_BYTES
            body = res.read(limit + 1)
            if len(body) > limit:
                raise ValueError("响应超过限制，HTML 最大 5 MiB，PDF 最大 100 MiB。")
            return end, mime, body
    except HTTPError as e:
        e.close()
        raise ValueError(f"站点返回 HTTP {e.code}，请核对访问许可。") from None
    except (OSError, URLError):
        raise ValueError("服务器无法访问检索站点，请检查网络、域名或 TLS。") from None


def _document(body):
    from lxml import html
    from lxml.etree import ParserError
    try:
        body.decode("utf-8")
        charset = "utf-8"
    except UnicodeDecodeError:
        charset = None
    try:
        doc = html.fromstring(body, parser=html.HTMLParser(no_network=True, encoding=charset))
    except (ParserError, ValueError):
        raise ValueError("站点未返回可读 HTML 或 PDF。") from None
    if doc.xpath('//input[translate(@type,"PASSWORD","password")="password"]') or doc.xpath(
            '//*[@data-sitekey or contains(@class,"g-recaptcha") or contains(@class,"h-captcha")]'):
        raise ValueError(DENIED)
    return doc


def _links(doc, base):
    urls = set()
    for e in doc.xpath("//a[@href]|//meta[@content]|//link[@href]|//iframe[@src]|//embed[@src]|//object[@data]"):
        if e.tag == "meta" and e.get("name", "").lower() != "citation_pdf_url":
            continue
        if e.tag == "link" and e.get("type", "").lower() != "application/pdf":
            continue
        raw = e.get("href") or e.get("src") or e.get("data") or e.get("content")
        if not raw or raw.startswith("#"):
            continue
        url = urljoin(base, raw).split("#", 1)[0]
        if not _same(url):
            continue
        label = " ".join((e.text_content(), e.get("title", ""), e.get("aria-label", "")))
        if (e.tag in ("meta", "link") or e.get("type") == "application/pdf"
                or re.search(r"\.pdf(?:$|[?])|[/=]pdf(?:$|[/?&])|download", raw, re.I)
                or re.search(r"\bpdf\b|下载全文|下载|download", label, re.I)):
            urls.add(url)
    return urls


def _form(doc, base, doi):
    ranked = []
    for form in doc.xpath("//form"):
        for field in form.xpath(".//input[@name and not(@disabled)]|.//textarea[@name and not(@disabled)]"):
            kind = field.get("type", "text").lower()
            if kind not in ("text", "search", "url"):
                continue
            words = " ".join(field.get(key, "") for key in ("placeholder", "name", "id", "title", "aria-label"))
            if field.get("id"):
                words += " " + " ".join(l.text_content() for l in doc.xpath("//label[@for=$k]", k=field.get("id")))
            score = (3 if re.search("doi", words, re.I) else 2 if kind == "search" or
                     re.search(r"search|query|搜索|检索|查询|查找", words, re.I)
                     or field.get("name") == "q" else 0)
            if score:
                ranked.append((score, form, field.get("name")))
    if not ranked:
        raise DynamicPage("没有识别到 HTML DOI 检索表单。")
    best = [row for row in ranked if row[0] == max(x[0] for x in ranked)]
    if len(best) != 1:
        raise ValueError("多个搜索框同样匹配，需要针对该站点核对。")
    _, form, name = best[0]
    action = urljoin(base, form.get("action") or base).split("#", 1)[0]
    if not _same(action):
        raise ValueError("搜索表单会将 DOI 提交至不同站点，已停止。")
    if (form.get("onsubmit") or form.get("action") == "#" or
            (form.xpath('.//button[@type="button"]') and
             not form.xpath('.//button[not(@type) or @type="submit"]|.//input[@type="submit"]'))):
        raise DynamicPage("搜索需要运行网页脚本。")
    fields = [(k, v) for k, v in form.form_values() if k != name]
    fields.append((name, doi))
    buttons = form.xpath('.//button[not(@type) or @type="submit"]|.//input[@type="submit"]')
    if len(buttons) == 1 and buttons[0].get("name"):
        fields.append((buttons[0].get("name"), buttons[0].get("value", "")))
    method = form.get("method", "get").lower()
    if method == "post":
        if form.get("enctype", "application/x-www-form-urlencoded").lower() != "application/x-www-form-urlencoded":
            raise DynamicPage("网页需要动态提交表单。")
        return action, urlencode(fields).encode("ascii")
    if method != "get":
        raise ValueError("不支持此搜索表单。")
    parts = urlsplit(action)
    extra = [(k,v) for k,v in parse_qsl(parts.query, keep_blank_values=True) if k != name]
    return parts._replace(query=urlencode(extra + fields)).geturl(), None


def _http(site, doi):
    opener = build_opener(SameSiteRedirect(), HTTPCookieProcessor(http.cookiejar.CookieJar()))
    base, _, front = _request(opener, site)
    doc = _document(front)
    before = _links(doc, base)
    action, data = _form(doc, base, doi)
    result_url, _, result = _request(opener, action, data)
    if result.startswith(b"%PDF-"):
        return result
    links = _links(_document(result), result_url) - before
    if len(links) != 1:
        raise ValueError(NO_LINK if not links else "存在多个 PDF 候选，未自动选择。")
    _, _, pdf = _request(opener, next(iter(links)))
    return pdf


def _browser(site, doi):
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        raise ValueError("动态页需要服务器安装 Playwright 和 Chromium。") from None
    _guard(site)
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=True, chromium_sandbox=True)
        except Error:
            raise ValueError("服务器没有可启动的 Chromium，无法处理动态检索页。") from None
        try:
            ctx = browser.new_context(accept_downloads=True, service_workers="block")
            ctx.set_default_timeout(12000)
            ctx.route("**/*", lambda r: r.continue_() if _same(r.request.url) else r.abort())
            downloads = []
            ctx.on("page", lambda p: p.on("download", lambda d: downloads.append(d)))
            page = ctx.new_page()
            page.goto(site, wait_until="domcontentloaded", timeout=25000)
            page.locator("input:visible,textarea:visible").first.wait_for()
            if not _same(page.url) or page.locator("input[type=password]:visible,[data-sitekey]").count():
                raise ValueError(DENIED)
            before = _links(_document(page.content().encode()), page.url)
            fields = page.locator('input:not([type]):visible,input[type=search]:visible,input[type=text]:visible,input[type=url]:visible,textarea:visible')
            scores = fields.evaluate_all("""els => els.map(e => {
                const s=[e.name,e.id,e.placeholder,e.title,e.getAttribute('aria-label'),
                    ...Array.from(e.labels||[],l=>l.textContent)].join(' ');
                if (e.readOnly || e.disabled) return 0;
                return /doi/i.test(s)?3:(e.type==='search'||e.name==='q'||/query|search|查询|检索|搜索/i.test(s)?2:0)
            })""")
            if not scores or max(scores)==0 or scores.count(max(scores))!=1:
                raise ValueError("动态页面未识别到唯一的 DOI 输入框。")
            box = fields.nth(scores.index(max(scores)))
            box.fill(doi)
            form = box.locator("xpath=ancestor::form[1]")
            scope = form if form.count() == 1 else page
            buttons = scope.get_by_role("button", name=re.compile(
                r"^\s*(search|find|look up|search doi|go|查询|搜索|检索|查找)\s*$", re.I))
            if buttons.count() == 1 and buttons.first.is_visible():
                buttons.first.click()
            else:
                box.press("Enter")
            links = set()
            last = None
            stable = 0
            for _ in range(20):
                page.wait_for_timeout(400)
                pages = [p for p in ctx.pages if not p.is_closed() and _same(p.url)]
                if pages:
                    view = pages[-1]
                    if urlsplit(view.url).path.lower().endswith(".pdf"):
                        links = {view.url}
                    else:
                        try:
                            links = _links(_document(view.content().encode()), view.url) - before
                        except Error:
                            continue
                current = (frozenset(links), len(downloads))
                stable = stable+1 if current == last and (links or downloads) else 0
                last = current
                if stable >= 2:
                    break
            if len(downloads)+len(links) != 1:
                raise ValueError(NO_LINK if not (downloads or links) else "多个结果，需人工核对。")
            if downloads:
                item = downloads[0]
                if not _same(item.url) or item.failure():
                    raise ValueError("下载跨站或失败。")
                path = item.path()
                if not path or path.stat().st_size > MAX_BYTES:
                    raise ValueError("文件缺失或过大。")
                return path.read_bytes()
            url = next(iter(links))
            _guard(url)
            response = ctx.request.get(url, timeout=25000, max_redirects=0)
            try:
                if not response.ok or not _same(response.url):
                    raise ValueError("PDF 地址跳转或不可访问。")
                if int(response.headers.get("content-length", 0)) > MAX_BYTES:
                    raise ValueError("文件过大。")
                return response.body()
            finally:
                response.dispose()
        except Error:
            raise ValueError("动态页操作失败或超时，需要核对站点表单。") from None
        finally:
            browser.close()


def _verify(data, doi, extract):
    if not data.startswith(b"%PDF-") or len(data) > MAX_BYTES or b"%%EOF" not in data[-4096:]:
        raise ValueError("收到的文件不是完整 PDF，或超过 100 MiB。")
    from pypdf import PdfReader
    try:
        pdf = PdfReader(io.BytesIO(data))
        if pdf.is_encrypted or not len(pdf.pages):
            raise ValueError
        count = len(pdf.pages)
        parts = []
        for page in pdf.pages[:count if extract else 3]:
            try:
                parts.append((page.extract_text() or "").strip())
            except Exception:
                parts.append("")
    except Exception:
        raise ValueError("PDF 加密、损坏或无法解析。") from None
    if not re.search(re.escape(doi)+r"(?=$|[\s,;)>\]]|[.](?:\s|$))", "\n".join(parts[:3]).lower()):
        raise ValueError("前三页未核对到目标 DOI，未记为获取成功。")
    text = "".join("--- PDF page %d ---\n%s\n\n" % (i, s or "[请查原页]")
                   for i,s in enumerate(parts, 1)) if extract else ""
    return count, text


def _write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def fetch(doi, out_dir, *, engine="auto", extract=False):
    doi = _doi(doi)
    site = _home()
    if engine not in ("auto", "http", "browser"):
        raise ValueError("未知查询方式。")
    if engine == "browser":
        data = _browser(site, doi)
    else:
        try:
            data = _http(site, doi)
        except DynamicPage:
            if engine != "auto":
                raise
            data = _browser(site, doi)
    count, text = _verify(data, doi, extract)
    folder = Path(out_dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    _write(folder/(digest+".pdf"), data)
    if extract:
        _write(folder/(digest+".txt"), text.encode("utf-8"))
    return dict(doi=doi, status="PDF 待核对题名、版本与完整性", pages=count,
                sha256=digest, pdf=digest+".pdf", text=digest+".txt" if extract else "")


def main():
    parser = argparse.ArgumentParser(description="在服务器通过已配置站点的站内检索框按 DOI 取单篇文献。")
    parser.add_argument("doi", nargs="?")
    parser.add_argument("--check", action="store_true", help="只检查配置格式，不联网")
    parser.add_argument("--out", type=Path, help="本次任务输出目录，缺省使用临时目录")
    parser.add_argument("--extract", action="store_true", help="许可允许时另存分页文本")
    parser.add_argument("--engine", choices=["http","browser","auto"], default="auto")
    args = parser.parse_args()
    if args.check:
        try:
            _home()
        except ValueError as e:
            print(str(e))
            return 1
        print("网址格式检查通过，未连接目标站点。")
        return 0
    if not args.doi:
        parser.error("请输入 DOI，或使用 --check 检查配置。")
    try:
        doi = _doi(args.doi)
        _home()
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    folder = (args.out or Path(tempfile.mkdtemp(prefix="papers-"))).resolve()
    if any((a/".git").exists() for a in (folder,*folder.parents)):
        print("请将任务输出放在 Git 仓库之外。",file=sys.stderr)
        return 1
    folder.mkdir(parents=True,exist_ok=True)
    try:
        info = fetch(doi, folder, engine=args.engine, extract=args.extract)
    except (ValueError, OSError, ImportError, RuntimeError) as e:
        if isinstance(e, ImportError):
            reason = "请在服务器安装 lxml 和 pypdf，动态站点另需 Playwright 及 Chromium。"
        elif isinstance(e, ValueError):
            reason = str(e)
        else:
            reason = "服务器网络、文件或运行环境不可用。"
        info = dict(doi=doi, status="缺文", reason=reason, pdf="", text="")
    name = hashlib.sha256(doi.encode("utf-8")).hexdigest() + ".json"
    _write(folder/name, json.dumps(info, ensure_ascii=False,indent=2).encode("utf-8"))
    print(json.dumps(dict(info, directory=str(folder)), ensure_ascii=False))
    return 0 if info["pdf"] else 2


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    sys.exit(main())
