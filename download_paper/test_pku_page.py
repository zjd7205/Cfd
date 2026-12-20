"""Offline PKU page tests. PAPER_TEST_CHROMIUM may name a local test executable."""
import os
from pathlib import Path
import unittest
from urllib.parse import quote

from playwright.sync_api import Error, expect, sync_playwright

PAGE = Path(__file__).resolve().with_name("pku_check.html").as_uri()
RIPE = "https://stat.ripe.net/data/"
IP_URL = RIPE + "whats-my-ip/data.json"
WHOIS = RIPE + "whois/data.json?resource="
DOI = "10.1234/Example&A#B"
TARGET = "https://doi.org/10.1234/Example%26A%23B"


class PkuPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        exe = os.environ.get("PAPER_TEST_CHROMIUM")
        choices = [{"executable_path": exe}] if exe else [
            {"channel": "msedge"}, {"channel": "chrome"}, {}]
        for options in choices:
            try:
                cls.browser = pw.chromium.launch(
                    headless=True, chromium_sandbox=True,
                    args=["--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND"],
                    **options)
                cls.addClassCleanup(cls.browser.close)
                return
            except Error:
                if exe:
                    raise
        raise unittest.SkipTest("未找到可运行的 Edge、Chrome 或 Playwright Chromium。")

    def setUp(self):
        self.calls, self.unexpected, self.errors = [], [], []
        self.ip, self.network = "192.0.2.17", "PKU-CN"
        self.ctx = self.browser.new_context(service_workers="block")
        self.addCleanup(self.ctx.close)
        self.ctx.set_default_timeout(4000)
        # Context routing also covers the very first request in a new tab.
        self.ctx.route("**/*", self.fixture)
        self.p = self.ctx.new_page()
        self.p.on("pageerror", lambda error: self.errors.append(str(error)))
        self.p.clock.install()
        self.p.goto(PAGE + "#doi=" + quote(DOI, safe="") + "&mode=direct")
        self.assertEqual(self.p.input_value("#doi"), DOI)
        self.assertIn("独立窗口", self.p.inner_text("#mode"))
        self.assertEqual(self.calls, [])

    def tearDown(self):
        self.assertEqual(self.unexpected, [])
        self.assertEqual(self.errors, [])

    def fixture(self, route):
        request = route.request
        url = request.url
        if url.split("#")[0] == PAGE:
            return route.continue_()  # This one local HTML file only.
        self.calls.append(url)
        if (request.method != "GET" or request.post_data or
                {"referer", "authorization", "cookie"} & request.all_headers().keys()):
            self.unexpected.append("unexpected method, body or credentials")
            return route.abort()
        if url == IP_URL:
            if self.ip is None:
                return route.abort("timedout")
            data = {"ip": self.ip}
        elif self.ip and url == WHOIS + quote(self.ip, safe=""):
            data = {"records": [[{"key": "netname", "value": self.network},
                                 {"key": "remarks", "value": "cookie=private-demo"}]]}
        elif url.lower() == TARGET.lower():
            return route.fulfill(content_type="text/html", body="<title>Local DOI fixture</title>")
        else:
            self.unexpected.append(url)
            return route.abort()
        route.fulfill(json={"data": data}, headers={"Access-Control-Allow-Origin": "*"})

    def test_idle_and_unknown_input_never_connect(self):
        self.p.clock.fast_forward(120_000)
        self.p.fill("#doi", "https://example.invalid/?token=private-demo")
        self.p.click("#open")
        self.assertNotIn("private-demo", self.p.input_value("#report"))
        self.p.fill("#doi", "10.1234/foo?token=private-demo")
        self.p.click("#open")
        self.assertNotIn("private-demo", self.p.input_value("#report"))
        self.assertEqual(len(self.ctx.pages), 1)
        self.assertEqual(self.calls, [])

    def test_network_privacy_and_cooldown(self):
        self.p.fill("#doi", "https://doi.org/10.1234/foo?token=private-demo#credential")
        self.p.click("#probe")
        expect(self.p.locator("#outcome")).to_contain_text("登记为北京大学")
        self.assertEqual(self.calls, [IP_URL, WHOIS + self.ip])
        self.assertEqual(self.p.input_value("#institution"), "")
        self.assertEqual(self.p.input_value("#access"), "")
        self.p.click("#probe")
        self.assertEqual(len(self.calls), 2)
        report = self.p.input_value("#report")
        self.assertIn("10.1234/foo", report)
        for secret in (self.ip, "private-demo", "credential", "token=", "file://"):
            self.assertNotIn(secret, report)
        self.p.clock.fast_forward(46_000)
        self.assertEqual(len(self.calls), 2)
        self.ip, self.network = "2001:db8::1", "CERNET"
        self.p.click("#probe")
        expect(self.p.locator("#outcome")).to_contain_text("教育网，未确认具体学校")
        self.assertEqual(self.calls[2:], [IP_URL, WHOIS + quote(self.ip, safe="")])
        self.assertNotIn(self.ip, self.p.input_value("#report"))
        self.assertNotIn("登记为北京大学", self.p.input_value("#report"))

    def test_other_network_and_timeout(self):
        self.network = "Other University"
        self.p.click("#probe")
        expect(self.p.locator("#outcome")).to_contain_text("未识别到北大登记")
        self.p.clock.fast_forward(46_000)
        self.ip = None
        self.p.click("#probe")
        expect(self.p.locator("#outcome")).to_contain_text("未取得网络登记信息")
        self.assertTrue(self.p.is_enabled("#probe"))
        self.assertTrue(self.p.is_enabled("#open"))
        self.p.clock.fast_forward(120_000)
        self.assertEqual(self.calls, [IP_URL, WHOIS + "192.0.2.17", IP_URL])

    def open_once(self):
        with self.ctx.expect_page() as opened:
            self.p.click("#open")
        target = opened.value
        target.wait_for_load_state()
        self.assertEqual(target.url, TARGET)
        self.assertTrue(target.evaluate("window.opener === null"))
        self.assertTrue(self.p.url.startswith(PAGE))

    def test_doi_single_navigation_and_one_manual_retry(self):
        self.open_once()
        self.assertEqual(self.calls, [TARGET])
        for result in ("verify", "deny", "rate", "login", "card", "pdf", "html"):
            self.p.select_option("#access", result)
            self.assertTrue(self.p.is_disabled("#open"))
        self.p.select_option("#access", "timeout")
        self.p.click("#open")
        self.assertIn("秒", self.p.inner_text("#notice"))
        self.p.clock.fast_forward(46_000)
        self.assertEqual(self.calls, [TARGET])
        self.open_once()
        self.assertEqual(self.calls, [TARGET, TARGET])
        self.p.fill("#doi", DOI.lower())
        self.p.select_option("#access", "timeout")
        self.p.clock.fast_forward(90_000)
        self.assertTrue(self.p.is_disabled("#open"))
        self.assertIn("2 次", self.p.input_value("#report"))
        self.assertEqual(len(self.ctx.pages), 3)
        self.assertEqual(len(self.calls), 2)


if __name__ == "__main__":
    unittest.main()
