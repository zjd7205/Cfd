"""Local DOI catalogue. A file on disk is not proof of identity or full text."""

import csv
import hashlib
import io
import os
import re
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pypdf import PdfReader

MAX_BYTES = 100 * 1024 * 1024
COLUMNS = ("doi", "status", "source", "pdf", "text", "note", "pages", "sha256", "updated_utc")


def normalize_doi(raw):
    value = re.sub(r"^doi\s*[:：]\s*", "", str(raw).strip(), flags=re.I)
    if re.match(r"^https?://(?:dx\.)?doi\.org/", value, re.I):
        value = unquote(urlsplit(value).path[1:], errors="replace")
    if (not re.fullmatch(r"10\.[0-9]{4,9}/\S+", value) or not value.isprintable()
            or "\ufffd" in value or "\\" in value or len(value) > 2048):
        raise ValueError("请输入有效 DOI 或 doi.org 论文链接。")
    return value.lower()


def _label(value):
    # Only pass human-readable labels here, never raw request/exception details.
    value = str(value).strip()
    if re.search(r"://|[\\]|(?:^|\s)/|(?:cookie|password|token)\s*[:=]", value, re.I):
        return "已隐藏敏感信息"
    return value[:500]


def _cell(value):
    return "'" + value if isinstance(value, str) and value.lstrip().startswith(
        ("=", "+", "-", "@", "＝", "＋", "－", "＠")) else value


@contextmanager
def _atomic(path, **options):
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, **options) as f:
            name = f.name
            yield f
        os.replace(name, path)
    finally:
        if name:
            Path(name).unlink(missing_ok=True)


def _read(path):
    try:
        if not path.is_file():
            raise ValueError("请选择本地 PDF 文件。")
        if path.stat().st_size > MAX_BYTES:
            raise ValueError("单篇 PDF 不得超过 100 MiB。")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) <= MAX_BYTES:
            return data
    except OSError:
        raise ValueError("无法读取文件，请检查文件权限。") from None
    raise ValueError("单篇 PDF 不得超过 100 MiB。")


def _reader(data):
    if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-4096:]:
        raise ValueError("文件不是完整 PDF，请检查是否为登录页或未完成的下载。")
    try:
        reader = PdfReader(io.BytesIO(data))
        if not reader.is_encrypted and len(reader.pages) > 0:
            return reader
    except Exception:
        raise ValueError("无法解析 PDF，请检查文件是否损坏或加密。") from None
    raise ValueError("不支持加密或没有页面的 PDF。")


class Store:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        for folder in ("pdf", "text"):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS papers (
                doi TEXT UNIQUE, status TEXT, source TEXT, pdf TEXT, text TEXT,
                note TEXT, pages INTEGER, sha256 TEXT, updated_utc TEXT)""")
        self.rows()

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.root / "papers.sqlite3", timeout=15)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            yield db

    def _export(self, rows):
        self.warning = ""
        for name in ("papers.csv", "missing_papers.csv"):
            path = self.root / name
            stream = io.StringIO(newline="")
            writer = csv.writer(stream)
            writer.writerow(COLUMNS)
            for row in rows:
                if name == "papers.csv" or not row["pdf"]:
                    writer.writerow(_cell(row[k]) for k in COLUMNS)
            data = stream.getvalue().encode("utf-8-sig")
            try:
                if path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data:
                    continue
                with _atomic(path, mode="wb") as f:
                    f.write(data)
            except PermissionError:
                self.warning = "CSV 暂时被占用。关闭表格程序再刷新，数据库记录仍保留。"

    def rows(self):
        with self._db() as db:
            rows = [dict(r) for r in db.execute("SELECT * FROM papers ORDER BY rowid DESC")]
            # Do not keep dead local links in either manifest.
            for r in rows:
                if r["pdf"] and not (self.root / r["pdf"]).is_file():
                    r.update(pdf="", text="", status="文件缺失", note="请重新导入 PDF。")
                if r["text"] and not (self.root / r["text"]).is_file():
                    r["text"] = ""
            self._export(rows)
            return rows

    def _save(self, doi, status, source, note, digest="", pages=0):
        pdf = "pdf/" + digest + ".pdf" if digest else ""
        with self._db() as db:
            old = db.execute("SELECT * FROM papers WHERE doi=?", (doi,)).fetchone()
            if old and old["pdf"] and (self.root / old["pdf"]).is_file() and not pdf:
                return dict(old)
            if pdf and db.execute("SELECT 1 FROM papers WHERE sha256=? AND doi<>?",
                                  (digest, doi)).fetchone():
                raise ValueError("同一文件已登记在另一 DOI 下，请先核对。")
            text = old["text"] if old and old["sha256"] == digest else ""
            db.execute("INSERT OR REPLACE INTO papers VALUES (?,?,?,?,?,?,?,?,?)",
                       (doi, _label(status), _label(source), pdf, text, _label(note), pages,
                        digest, datetime.now(timezone.utc).isoformat(timespec="seconds")))
        return next(r for r in self.rows() if r["doi"] == doi)

    def record(self, doi, status, source, note=""):
        return self._save(normalize_doi(doi), status, source, note)

    def ingest(self, doi, path, source, *, require_match=False):
        doi = normalize_doi(doi)
        data = _read(Path(path))
        reader = _reader(data)
        digest = hashlib.sha256(data).hexdigest()
        matched = False
        pii_hint = False
        boundary = r"(?=$|[\s,;)>\]]|[.](?:\s|$))"
        for i in range(min(3, len(reader.pages))):
            try:
                body = (reader.pages[i].extract_text() or "").lower()
            except Exception:
                continue
            # Some early Elsevier papers print only the PII. Keep strict DOI checks intact.
            if i == 0 and re.fullmatch(r"10\.1016/s\d{4}-\d{3}[\dx]\(\d{2}\)\d{5}-[\dx]", doi):
                pii_hint = bool(re.search(r"(?<!\w)" + re.escape(doi.split("/")[1]) + r"(?!\w)", body))
            if len(reader.pages) == 1:
                # Check BEFORE replacing a saved paper, even for manual imports.
                flat = " ".join(body.split())
                if "cambridge core share" in flat and "read this article for free" in flat:
                    raise ValueError("这是 Cambridge Core Share 分享卡。请核对卡片链接的出版社域名，点击 Read this article for free 查阅正文。")
                if (re.search(r"\b(correction|corrigendum|erratum)\b", flat)
                        and re.search(re.escape(doi) + r"\.c[0-9]+" + boundary, flat)):
                    raise ValueError("检测到目标 DOI 的单页勘误。请用勘误自身的 DOI 登记，另查原文。")
            if re.search(re.escape(doi) + boundary, body):
                matched = True
                break
        if require_match and not matched:
            raise ValueError("候选文件前三页未检出完整 DOI。请在图形界面核实后再导入。")
        note = ("首页区域出现 DOI 字符串" if matched else "前三页未匹配 DOI") + "，请核对题名、版本及完整性。"
        if pii_hint and not matched:
            note = "首页 PII 与 DOI 后缀相符，未检出完整 DOI。请核对题名、作者和卷页。"
        path = self.root / "pdf" / (digest + ".pdf")
        if not path.exists():
            with _atomic(path, mode="wb") as f:
                f.write(data)
        elif hashlib.sha256(_read(path)).hexdigest() != digest:
            raise ValueError("本地存档校验失败，请先检查已有文件。")
        return self._save(doi, "PDF 待核对", source, note, digest, len(reader.pages))

    def extract(self, doi):
        doi = normalize_doi(doi)
        row = next((r for r in self.rows() if r["doi"] == doi and r["pdf"]), None)
        if not row:
            raise ValueError("未找到已导入的 PDF。")
        data = _read(self.root / row["pdf"])
        digest = hashlib.sha256(data).hexdigest()
        if digest != row["sha256"]:
            raise ValueError("文件已变化，请检查 PDF 后重新导入。")
        text = "text/" + digest + ".txt"
        found = False
        with _atomic(self.root / text, mode="w", encoding="utf-8") as f:
            reader = _reader(data)
            for index in range(1, len(reader.pages) + 1):
                try:
                    body = (reader.pages[index - 1].extract_text() or "").strip()
                except Exception:
                    body = ""
                found |= bool(body)
                f.write(f"--- PDF page {index} ---\n{body or '[本页无可提取文字，请核对原图]'}\n\n")
            if not found:
                raise ValueError("未提取到文字，可能为扫描件，请查阅原图或另做 OCR。")
        with self._db() as db:
            if not db.execute("UPDATE papers SET text=? WHERE doi=? AND sha256=?",
                              (text, doi, digest)).rowcount:
                raise ValueError("提取期间文件已更换，请重试。")
        return next(r for r in self.rows() if r["doi"] == doi)
