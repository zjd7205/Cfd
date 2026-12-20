"""Tests use only generated files and fixtures, never a real site or user profile."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from playwright.sync_api import sync_playwright

import paper
from paper_store import Store
from site_browser import SiteSession, config, read_config, save_config
from test_store import DOI, make_pdf

HOME = "https://papers.example.test/"
CFG = config(HOME)
FORM = """<!doctype html><meta charset="utf-8">
<form><input name="q"><input type="password"></form>
<a href="/manual.pdf">PDF manual</a>
<form id="lookup"><input placeholder="请输入 DOI"><button>Search</button></form>
<div id="result"></div>
<script>
document.querySelector('#lookup').onsubmit=e=>{
  e.preventDefault();
  if(document.querySelector('#lookup input').value==='10.1234/example')
    setTimeout(()=>document.querySelector('#result').innerHTML=
      '<a href="/article.pdf">Paper PDF</a><a href="https://elsewhere.test/other.pdf">External</a>',600);
};
</script>"""


class Paths(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = Store(self.root)
        self.path = self.root / "fixture.pdf"
        make_pdf(self.path, DOI)

    def test_local_checks_only_open_local_html_and_do_not_record_access(self):
        desk = paper.Desk(MagicMock(), self.store)
        with patch("paper.firefox", return_value="firefox"), patch("paper.subprocess.Popen") as popen, \
                patch("paper.pku_local.launch_direct", return_value="started") as direct:
            desk.act({"action": "pku_check"})
            base = paper.pku_local.PAGE.as_uri()
            popen.assert_called_once_with(["firefox", "-new-tab", base])
            desk.act({"action": "pku_check", "doi": "https://doi.org/" + DOI + "?token=private"})
            popen.assert_called_with(["firefox", "-new-tab", base + "#doi=10.1234%2Fexample"])
            direct.assert_not_called()
            self.assertEqual(desk.act({"action": "pku_direct", "doi": DOI}), "started")
            direct.assert_called_once_with(DOI)
            self.assertEqual(popen.call_count, 2)
        self.assertEqual(self.store.rows(), [])

    def test_config(self):
        save_config(self.root, config(HOME, "#q", "#go"))
        self.assertEqual(read_config(self.root)["selector"], "#q")
        for url in ["file:///tmp/p", "http://example.test/", "https://localhost/",
                    "https://127.0.0.1/", "https://user:pass@example.test/",
                    "https://www.researchgate.net/search", "https://vpn.pku.edu.cn/",
                    HOME + "?secret=1"]:
            with self.assertRaises(ValueError):
                config(url)
        self.assertNotIn(HOME, (self.root / "papers.csv").read_text())

    def test_doi_boundaries_and_excel_lock(self):
        with self.assertRaises(ValueError):
            self.store.ingest("10.1234/ex", self.path, "测试", require_match=True)
        self.assertEqual(self.store.rows(), [])
        with patch("paper_store.os.replace", side_effect=PermissionError):
            self.store.record(DOI, "待核对", "测试")
            self.assertTrue(self.store.warning)
        self.assertEqual(self.store.rows()[0]["doi"], DOI)
        self.assertFalse(self.store.warning)

    def test_user_browser(self):
        with patch("paper.subprocess.Popen") as run, patch("paper.firefox", return_value="firefox"):
            paper.open_firefox("10.1234/a#b")
            self.assertEqual(run.call_args.args[0][-1], "https://doi.org/10.1234/a%23b")
            paper.open_firefox(DOI, True)
            self.assertEqual(run.call_args.args[0][-1], paper.RG)

    def test_query_flow(self):
        ctx, page, field = MagicMock(), MagicMock(), MagicMock()
        ctx.pages = [page]
        ctx.new_page.return_value = page
        page.url = HOME
        page.is_closed.return_value = False
        page.frames = [page]
        page.locator.return_value.evaluate_all.return_value = [-1, 3]
        page.locator.return_value.nth.return_value = field
        old = [[HOME+"manual.pdf", "manual"]]
        new = old + [[HOME+"paper.pdf","article"],[HOME+"paper.pdf","copy"],
                     ["https://elsewhere.test/paper.pdf","other"]]
        page.evaluate.side_effect = [old, old, new, new, new]
        site = SiteSession(ctx)
        site.open(CFG, DOI)
        self.assertEqual(site.search(DOI), [{"index":0, "label":"article"}])
        field.fill.assert_called_once_with(DOI)
        field.press.assert_called_once_with("Enter")
        with self.assertRaises(ValueError):
            site.download("10.1234/different", 0, self.store)
        page.url = HOME + "changed"
        with self.assertRaises(ValueError):
            site.download(DOI, 0, self.store)
        page.url = HOME
        page.evaluate.side_effect = None
        d = page.expect_download.return_value.__enter__.return_value.value
        d.failure.return_value = None
        d.path.return_value = self.path
        d.url = HOME+"paper.pdf"
        row = site.download(DOI, 0, self.store, require_match=True)
        self.assertEqual(row["doi"], DOI)
        self.assertTrue((self.root/row["pdf"]).exists())

    def test_ambiguous_and_focus(self):
        page = MagicMock()
        page.url, page.frames = HOME, [page]
        loc = page.locator.return_value
        loc.evaluate_all.return_value = [3,3]
        site = SiteSession(MagicMock())
        site.cfg = CFG
        with self.assertRaises(ValueError):
            site._field(page, False)
        loc.evaluate_all.return_value = 1
        self.assertEqual(site._field(page, True)[1], loc.nth(1))
        site.cfg = config(HOME,"#x","#go")
        loc.count.return_value = 2
        with self.assertRaises(ValueError):
            site._field(page, False)

    def test_multiple_no_auto_download(self):
        save_config(self.root, CFG)
        args = SimpleNamespace(doi=DOI, download=True)
        with patch("paper.SiteSession") as cls:
            cls.return_value.search.return_value = [{}, {}]
            with self.assertRaises(ValueError):
                paper.query(MagicMock(), self.store, args)
            cls.return_value.download.assert_not_called()

    def test_real_browser_if_installed(self):
        # Routes are fulfilled locally. No DNS, Internet or authentication required.
        with sync_playwright() as pw:
            try:
                browser = paper.launch(pw, headless=True)
            except ValueError as e:
                self.skipTest(str(e))
            try:
                desk = paper.Desk(browser, self.store)
                def fixture(route):
                    url = route.request.url
                    if url == HOME:
                        route.fulfill(content_type="text/html", body=FORM)
                    elif url == HOME + "article.pdf":
                        route.fulfill(content_type="application/pdf", path=str(self.path),
                                      headers={"Content-Disposition": "attachment; filename=paper.pdf"})
                    else:
                        route.abort()
                desk.site.context.route("**/*", fixture)
                ui = browser.new_page()
                ui.goto((paper.HERE/"browser.html").as_uri())
                ui.evaluate("s=>updateState(s)", desk.snapshot())
                ui.fill("#doi", DOI)
                ui.fill("#site", HOME)
                ui.check("#allowed")
                ui.click("button[data-action=search]")
                request = ui.evaluate("takeAction()")
                msg = desk.act(request)
                ui.evaluate("s=>updateState(s)", desk.snapshot(msg))
                self.assertEqual(desk.site.labels(), [{"index":0,"label":"Paper PDF"}])
                self.assertTrue(ui.is_disabled("button[data-action=download]"))
                ui.check("#permit")
                ui.click("button[data-action=download]")
                desk.act(ui.evaluate("takeAction()"))
                row = self.store.extract(DOI)
                self.assertIn(DOI, (self.root / row["text"]).read_text(encoding="utf-8"))
                self.assertNotIn(HOME, json.dumps(self.store.rows()))
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
