"""Self-contained tests; no network, credentials or external PDF fixtures."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject as N

from paper_store import MAX_BYTES, Store, normalize_doi


DOI = "10.1234/example"


def make_pdf(path, body="", encrypted=False, *, single=False):
    writer = PdfWriter()
    page = writer.add_blank_page(600, 750)
    if body:
        font = DictionaryObject({N("/Type"): N("/Font"), N("/Subtype"): N("/Type1"),
                                 N("/BaseFont"): N("/Helvetica")})
        page[N("/Resources")] = DictionaryObject({N("/Font"): DictionaryObject({N("/F1"): font})})
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 72 720 Td ({body}) Tj ET".encode())
        page[N("/Contents")] = stream
        if not single:
            writer.add_blank_page(600, 750)
    if encrypted:
        writer.encrypt("test")
    with path.open("wb") as f:
        writer.write(f)


class StoreTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "paper.bin"
        self.store = Store(Path(temp.name) / "archive")

    def missing(self):
        with (self.store.root / "missing_papers.csv").open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    def test_doi(self):
        for raw in (" doi: 10.1234/EXAMPLE ", "https://doi.org/10.1234%2Fexample?test=1#p1",
                    "http://dx.doi.org/10.1234/Example"):
            self.assertEqual(normalize_doi(raw), DOI)
        for raw in ("", None, "10.2/x", "10.1234/x y", "https://wrong.invalid/" + DOI):
            with self.assertRaises(ValueError):
                normalize_doi(raw)

    def test_one_page_share_and_correction_do_not_replace_paper(self):
        make_pdf(self.path, DOI)
        saved = self.store.ingest(DOI, self.path, "test")
        for text, message in ((DOI + " Cambridge Core Share Read this article for free", "分享卡"),
                              ("Correction Notice " + DOI + ".c1", "勘误")):
            make_pdf(self.path, text, single=True)
            for strict in (False, True):
                with self.assertRaisesRegex(ValueError, message):
                    self.store.ingest(DOI, self.path, "test", require_match=strict)
                self.assertEqual(self.store.rows(), [saved])
        correction = self.store.ingest(DOI + ".c1", self.path, "test", require_match=True)
        self.assertEqual(correction["pages"], 1)
        self.assertEqual(len(self.store.rows()), 2)

    def test_pii_hint_is_not_a_strict_match(self):
        pii = "S0000-0000(99)00001-X"
        doi = "10.1016/" + pii
        make_pdf(self.path, pii + "/FLA")
        with self.assertRaisesRegex(ValueError, "完整 DOI"):
            self.store.ingest(doi, self.path, "test", require_match=True)
        self.assertIn("PII", self.store.ingest(doi, self.path, "test")["note"])

    def test_progress(self):
        self.store.record(DOI, "等待", "测试", "=1+2")
        self.store.record("10.1234/second", "等待", "https://example.org", "secret token=abc")
        rows = self.missing()
        self.assertEqual(rows[0]["doi"], "10.1234/second")
        self.assertNotIn("example.org", rows[0]["source"])
        self.assertNotIn("abc", rows[0]["note"])
        self.assertTrue(rows[1]["note"].startswith("'="))
        make_pdf(self.path, DOI)
        imported = self.store.ingest(DOI, self.path, "本地")
        self.assertEqual(imported["pages"], 2)
        self.assertIn("出现", imported["note"])
        self.assertEqual(imported["text"], "")
        self.assertEqual(len(self.missing()), 1)
        self.assertEqual(self.store.record(DOI, "失败", "测试"), imported)
        result = self.store.extract(DOI)
        text = (self.store.root / result["text"]).read_text(encoding="utf-8")
        self.assertIn(DOI, text)
        self.assertIn("PDF page 2", text)
        self.assertEqual(Store(self.store.root).rows()[0], result)
        (self.store.root / result["pdf"]).unlink()
        self.assertEqual(self.store.rows()[0]["text"], "")
        self.assertEqual(len(self.missing()), 2)

    def test_duplicate_and_replace(self):
        make_pdf(self.path)
        first = self.store.ingest(DOI, self.path, "本地")
        self.assertIn("未匹配", first["note"])
        self.store.ingest(DOI.upper(), self.path, "本地")
        self.assertEqual(len(self.store.rows()), 1)
        self.assertEqual(len(list((self.store.root / "pdf").iterdir())), 1)
        with self.assertRaises(ValueError):
            self.store.ingest("10.1234/other", self.path, "本地")
        with self.assertRaises(ValueError):
            self.store.extract(DOI)
        make_pdf(self.path, "new")
        second = self.store.ingest(DOI, self.path, "本地")
        self.assertNotEqual(first["pdf"], second["pdf"])
        self.assertTrue((self.store.root / first["pdf"]).exists())
        (self.store.root / second["pdf"]).write_bytes(b"modified")
        with self.assertRaises(ValueError):
            self.store.extract(DOI)

    def test_reject(self):
        for content in (b"<html>Login</html>", b"%PDF-not-complete"):
            self.path.write_bytes(content)
            with self.assertRaises(ValueError):
                self.store.ingest(DOI, self.path, "本地")
        with self.path.open("wb") as f:
            f.truncate(MAX_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "100 MiB"):
            self.store.ingest(DOI, self.path, "本地")
        make_pdf(self.path, encrypted=True)
        with self.assertRaisesRegex(ValueError, "加密"):
            self.store.ingest(DOI, self.path, "本地")
        self.assertEqual(self.store.rows(), [])


if __name__ == "__main__":
    unittest.main()
