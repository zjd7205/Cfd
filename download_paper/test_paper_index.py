"""Offline regression tests for the two Markdown registers."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

import paper_index as app


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "project"
        self.read = self.root / "paper_list.md"
        self.lack = self.root / "paper_lack.md"
        title = "示例 | 阅读"
        self.author = ["10.1234/Mixed", title, "[作者稿](https://example.org/p)", "第 2 页表 1", "2026-12-20"]
        self.issue = ["https://doi.org/10.1234/mixed", title, "待补终版", "需核表 1", "2026-12-20"]

    def run_app(self, command, batch=None):
        args = [str(self.root), command]
        if batch is not None:
            path = self.tmp / "变化.json"
            path.write_text(json.dumps(batch), encoding="utf-8")
            args.append(str(path))
        with redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()):
            app.main(args)
        return stdout.getvalue()

    def snapshot(self):
        return (self.read.read_bytes(), self.lack.read_bytes())

    def test_readonly_and_unmanaged(self):
        for op in ("check", "remind"):
            with self.assertRaises(SystemExit):
                self.run_app(op)
            self.assertFalse(self.root.exists())
        self.root.mkdir()
        self.lack.write_bytes(b"# Keep my notes")
        with self.assertRaises(SystemExit):
            self.run_app("init")
        self.assertFalse(self.read.exists())
        self.assertEqual(self.lack.read_bytes(), b"# Keep my notes")

    def test_idempotent_resolution(self):
        self.run_app("init")
        pair = {"read": self.author, "lack": self.issue}
        self.run_app("apply", [pair])
        self.assertIn("共 1 种文献。已读 1 条，待补 1 条，其中 1 条已有阅读记录", self.run_app("check"))
        snapshot = self.snapshot()
        self.assertIn(b"[10.1234/Mixed](https://doi.org/10.1234/Mixed)", snapshot[0])
        self.assertIn("示例 \\| 阅读", snapshot[0].decode())
        self.run_app("init")
        self.run_app("apply", [pair, {"read": [self.issue[0], *self.author[1:]]}])
        self.assertIn("需核表 1", self.run_app("remind"))
        self.assertEqual(self.snapshot(), snapshot)
        final = [*self.author[:2], "作者稿及终版", "第 2 页表 1，终版第 3 页", "2026-12-21"]
        self.run_app("apply", [{"read": final, "replace": True}])
        self.assertIn("待补终版", self.run_app("remind"))
        for _ in range(2):
            self.run_app("apply", [{"read": final, "resolve": True}])
        self.assertIn("暂无待补", self.run_app("remind"))
        self.assertIn("已读 1 条", self.run_app("check"))

    def test_atomic_validation(self):
        self.run_app("init")
        self.run_app("apply", [{"read": self.author}])
        old = self.snapshot()
        for bad in ({"read": [*self.author[:4], "2026-02-30"]},
                    {"read": [self.author[0], "替换标题", *self.author[2:]]},
                    {"read": ["10.1234/b", *self.author[1:]], "lack": self.issue},
                    {"lack": self.issue, "resolve": True},
                    {"read": self.author, "lack": self.issue, "resolve": True},
                    {"read": self.author, "replace": "false"},
                    {"lack": ["ref:1", "a", "缺全文", "多行\n无效", "2026-01-01"]}):
            with self.assertRaises(SystemExit):
                self.run_app("apply", [{"lack": self.issue}, bad])
            self.assertEqual(old, self.snapshot())

    def test_fallback_identifiers_and_crlf(self):
        self.run_app("init")
        before = b"<!-- before -->\r\n"
        after = b"\r\n<!-- after -->  "
        self.lack.write_bytes(before + self.lack.read_bytes().replace(b"\n", b"\r\n") + after)
        self.run_app("apply", [{"lack": [ident, *self.issue[1:]]} for ident in
                               ("ISBN:978-0-306-40615-7", "isbn:9780306406157", "arXiv:2001.01111v1",
                                "ref:AuthorYear", "REF:authoryear")])
        data = self.lack.read_bytes()
        self.assertTrue(data.startswith(before) and data.endswith(after))
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
        self.assertIn("待补 3 条", self.run_app("check"))
        self.assertEqual(data, self.lack.read_bytes())

    def test_duplicate_in_manual_table(self):
        self.run_app("init")
        self.run_app("apply", [{"read": self.author}])
        data = self.read.read_bytes()
        row = next(x for x in data.splitlines() if b"10.1234" in x)
        self.read.write_bytes(data.replace(row, row + b"\n" + row.lower()))
        with self.assertRaises(SystemExit):
            self.run_app("check")

    def test_book_partial_supplement(self):
        self.run_app("init")
        book = ["ISBN:978-0-306-40615-7", "示例书 · 第一版"]
        missing = book + ["缺章节", "第 3、4 章", "2026-12-20"]
        self.run_app("apply", [{"lack": missing}])
        part = book + ["第一版第 3 章", "第 48 页式（2）", "2026-12-21"]
        rest = book + ["缺章节", "第 4 章", "2026-12-21"]
        self.run_app("apply", [{"read": part, "lack": rest, "replace": True}])
        self.assertIn("第 4 章", self.run_app("remind"))
        self.assertNotIn("第 3、4 章", self.run_app("remind"))
        final = book + ["第一版第 3、4 章", "第 48 页式（2）及第 59 页图 3", "2026-12-22"]
        self.run_app("apply", [{"read": final, "replace": True, "resolve": True}])
        self.assertIn("第 48 页", self.read.read_text(encoding="utf-8"))
        self.assertIn("暂无待补", self.run_app("remind"))


if __name__ == "__main__":
    unittest.main()
