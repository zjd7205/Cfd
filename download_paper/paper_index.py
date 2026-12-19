"""维护一个研究目录的两份 Markdown 索引。只读写本地，不查网、不提交。"""

import argparse
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

START, END = "<!-- papers:start -->", "<!-- papers:end -->"
FILES = {"read": "paper_list.md", "lack": "paper_lack.md"}
GAPS = ("缺全文", "缺章节", "缺附件", "待补终版", "待核验")
FIELDS = {"read": ["已读版本与入口", "已核位置与结论边界"], "lack": ["缺口", "需补材料与核对目的"]}


def header(kind):
    return ["DOI / ISBN", "题名与作者", *FIELDS[kind], "更新日期"]


def line(cells):
    return "| " + " | ".join(cells) + " |"


def template(kind):
    intro = ("# 已读文献\n\n按实际读到的版本登记。另见[待补文献](paper_lack.md)。"
             if kind == "read" else
             "# 待补文献\n\n补齐并核对后更新[已读文献](paper_list.md)，再移除此处对应缺口。")
    return f"{intro}\n\n{START}\n\n{line(header(kind))}\n{line(['---'] * 5)}\n\n{END}\n"


def identifier(raw):
    """返回去重键和 Markdown。保留初录 DOI 大小写，比较时忽略大小写。"""
    raw = raw.strip()
    match = re.fullmatch(r"\[(.+)\]\((https?://[^ ]+)\)", raw, re.I)
    if match:
        key, rendered = identifier(match[2])
        if key != identifier(match[1])[0]:
            raise ValueError("标识与链接不一致")
        return key, rendered
    if re.match(r"https?://(?:dx\.)?doi\.org/", raw, re.I):
        raw = unquote(urlsplit(raw).path[1:])
    raw = re.sub(r"^doi:\s*", "", raw, flags=re.I)
    if re.fullmatch(r"10\.[0-9]{4,9}/[^\s|\\\[\]]+", raw) and raw.isprintable():
        url = quote(raw, safe="/:._-")
        return raw.casefold(), f"[{raw}](https://doi.org/{url})"
    prefix, _, value = raw.partition(":")
    value = " ".join(value.split())
    if prefix.lower() == "isbn":
        value = re.sub("[- ]", "", value).upper()
        if re.fullmatch(r"[0-9]{9}[0-9X]|[0-9]{13}", value):
            return "isbn:" + value, "ISBN:" + value
    if prefix.lower() in ("arxiv", "ref") and value and "|" not in value:
        return raw.split(":")[0].lower() + ":" + value.casefold(), prefix + ":" + value
    raise ValueError(f"无效标识 {raw}，请填写 DOI、ISBN:、arXiv: 或 ref:")


def validate(kind, cells):
    if not isinstance(cells, list) or len(cells) != 5 or not all(
            isinstance(c, str) and c.strip() and len(c.splitlines()) == 1
            and START not in c and END not in c for c in cells):
        raise ValueError("每行须含五个非空单行字符串")
    cells = [c.strip() for c in cells]
    key, cells[0] = identifier(cells[0])
    if kind == "lack" and cells[2] not in GAPS:
        raise ValueError("未知缺口，请使用 " + "、".join(GAPS))
    if datetime.strptime(cells[-1], "%Y-%m-%d").date().isoformat() != cells[-1]:
        raise ValueError("日期须为 YYYY-MM-DD")
    return key, [re.sub(r"(?<!\\)\|", r"\\|", c) for c in cells]


def split_line(row):
    row = row.strip()
    if not (row.startswith("|") and row.endswith("|")):
        raise ValueError("请检查表格边界，手写说明应在标记之外")
    return [s.strip() for s in re.split(r"(?<!\\)\|", row[1:-1])]


class Table:
    def __init__(self, root, kind, init):
        self.path = root / FILES[kind]
        self.kind = kind
        if self.path.is_symlink():
            raise ValueError(f"{self.path} 为符号链接，未写入")
        self.old = self.path.read_bytes() if self.path.exists() else None
        if self.old is None and not init:
            raise ValueError(f"缺少 {self.path}，请先核对目录并运行 init")
        content = self.old.decode("utf-8") if self.old is not None else template(kind)
        if content.count(START) != 1 or content.count(END) != 1 or content.index(END) < content.index(START):
            raise ValueError(f"{self.path} 缺少唯一的管理标记，保留原文件")
        before, inside = content.split(START)
        inside, after = inside.split(END)
        self.nl = "\r\n" if "\r\n" in inside else "\n"
        rows = inside.strip().splitlines()
        if (len(rows) < 2 or split_line(rows[0]) != header(kind) or len(split_line(rows[1])) != 5
                or any(not re.fullmatch(":?-+:?", c) for c in split_line(rows[1]))):
            raise ValueError(f"{self.path} 表头不匹配")
        self.prefix = before + START + inside[:inside.index(rows[1]) + len(rows[1])]
        self.suffix = inside[len(inside.rstrip()):] + END + after
        self.rows = {}
        for row in rows[2:]:
            key, cells = validate(kind, split_line(row))
            if key in self.rows:
                raise ValueError(f"{self.path} 出现重复标识 {key}")
            self.rows[key] = cells, row

    def add(self, cells, replace):
        key, values = validate(self.kind, cells)
        if key in self.rows:
            old = self.rows[key][0]
            if old[1:] == values[1:]:
                return key
            if not replace:
                raise ValueError(f"{key} 已存在，请合并原有证据并显式指定 replace=true")
        self.rows[key] = values, line(values)
        return key

    def save(self):
        data = (self.prefix + "".join(self.nl + row for _, row in self.rows.values()) + self.suffix).encode()
        if data == self.old:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(data)
        try:
            if (self.path.read_bytes() if self.path.exists() else None) != self.old:
                raise ValueError(f"{self.path} 在处理时已改变，请重新合并")
            os.replace(temp, self.path)
        finally:
            try:
                temp.unlink()
            except FileNotFoundError:
                pass


def apply(batch, tables):
    if not isinstance(batch, list):
        raise ValueError("输入必须是 JSON 数组")
    for item in batch:
        if (not isinstance(item, dict) or not FILES.keys() & item.keys()
                or item.keys() - {"read", "lack", "resolve", "replace"}
                or any(not isinstance(item.get(k, False), bool) for k in ("resolve", "replace"))):
            raise ValueError("每项需要 read 或 lack，可选布尔值 replace 和 resolve")
        keys = {tables[k].add(item[k], item.get("replace")) for k in FILES if k in item}
        if len(keys) != 1:
            raise ValueError("同一项内的已读与待补标识应相同")
        if item.get("resolve"):
            if "lack" in item or "read" not in item:
                raise ValueError("resolve 只能配合 read 单独使用")
            tables["lack"].rows.pop(keys.pop(), None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    cmds = parser.add_subparsers(dest="command")
    cmds.add_parser("init", help="创建缺失的索引，保留原表")
    cmds.add_parser("check", help="只读校验两表结构、日期和标识")
    cmds.add_parser("remind", help="只读列出待补材料")
    cmd = cmds.add_parser("apply", help="输入 JSON 数组，read/lack 为表头顺序的五个字符串，更新需 replace，补齐需 read 和 resolve")
    cmd.add_argument("input", type=Path)
    args = parser.parse_args(argv)
    if not args.command:
        parser.error("请选择 init、check、remind 或 apply")
    try:
        tables = {k: Table(args.directory, k, args.command == "init") for k in FILES}
        if args.command == "apply":
            apply(json.loads(args.input.read_text(encoding="utf-8-sig")), tables)
        if args.command in ("apply", "init"):
            for table in tables.values():
                table.save()
        lack = tables["lack"].rows
        if args.command == "remind":
            for gap in GAPS:
                for (ref, title, kind, need, _), _raw in lack.values():
                    if kind == gap:
                        print(f"- 【{kind}】{title} · {ref} · {need}")
            if not lack:
                print("暂无待补文献。")
        else:
            read = tables["read"].rows
            overlap = len(read.keys() & lack.keys())
            print(f"共 {len(read) + len(lack) - overlap} 种文献。已读 {len(read)} 条，"
                  f"待补 {len(lack)} 条，其中 {overlap} 条已有阅读记录。")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
