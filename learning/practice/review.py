"""Read a private study CSV and report daily scores and review priorities."""
import argparse
import csv
from datetime import datetime
from collections import defaultdict

FIELDS = "date,topic,part,mode,score,evidence".split(",")
MAXIMUM = {"A": 2, "B": 4, "C": 4}
TOPICS = (
    ("K01", "三维数组与线性地址"), ("K02", "二维线程覆盖"),
    ("K03", "合并访存"), ("K04", "私有数组与寄存器"),
    ("K05", "共享节点组装"), ("K06", "压力修正"),
    ("K07", "性能上限与计时"), ("K08", "原地移动与容量"),
    ("K09", "通信打包与前缀和"), ("K10", "MPI 归约合并"),
)
MODES = ("独立", "经提示", "跟做")


def read_rows(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != FIELDS:
        raise ValueError("表头应为 " + ",".join(FIELDS))
    records = {}
    topics_by_date = {}
    for row in reader:
        def reject(reason):
            raise ValueError("第 {} 行，{}".format(reader.line_num, reason))

        if None in row or None in row.values():
            reject("需要六列，含逗号的证据请用双引号包围")
        date, topic, part, mode, score, evidence = (row[k].strip() for k in FIELDS)
        try:
            parsed = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            reject("无效日期")
        if parsed.strftime("%Y-%m-%d") != date:
            reject("日期需要 YYYY-MM-DD")
        if topic not in dict(TOPICS) or part not in MAXIMUM:
            reject("未知知识块或分项")
        if score in ("", "未评"):
            continue
        if mode not in MODES:
            reject("帮助程度应为独立、经提示或跟做")
        if score not in [str(i) for i in range(MAXIMUM[part] + 1)]:
            reject("分数超出分项范围或非整数")
        if not evidence or evidence in ("未评", "未测", "无"):
            reject("已评分项需要实际作答或测试证据说明")
        if topics_by_date.setdefault(date, topic) != topic:
            reject("每天只统计一个主知识块")
        key = (date, topic, part)
        if key in records:
            reject("同日同项已有初答，订正不重复计分")
        records[key] = (mode, int(score))
    return records


def classify(independent, limit, has_attempt):
    if not independent:
        return "待独立" if has_attempt else "未评"
    misses = [score * 4 < limit * 3 for score in independent]
    if len(misses) >= 2 and not any(misses[-2:]):
        return "已巩固"
    if sum(misses[-3:]) >= 2:
        return "优先补练"
    if any(misses[-2:]):
        return "待复测"
    return "初步通过"


def report(records):
    daily = defaultdict(dict)
    history = defaultdict(list)
    for (date, topic, part), (mode, score) in sorted(records.items()):
        daily[(date, topic)][part] = (mode, score)
        history[(topic, part)].append((mode, score))
    lines = ["学习日记录（只展示初答，不输出证据原文）"]
    if not daily:
        lines.append("尚无可评分记录，先跟做 K01。")
    for date, topic in sorted(daily):
        day = daily[(date, topic)]
        cells = []
        for part in "ABC":
            if part in day:
                mode, score = day[part]
                cells.append("{} {}/{} {}".format(part, score, MAXIMUM[part], mode))
            else:
                cells.append(part + " 未评")
        total = sum(v[1] for v in day.values())
        limit = sum(MAXIMUM[p] for p in day)
        lines.append("{} {} | {} | {} {}/{}".format(
            date, topic, " | ".join(cells), "总分" if limit == 10 else "已评小计", total, limit))
    lines.append("知识块分项（括号内为独立作答天数）")
    weak = []
    assessed = independent_parts = 0
    for topic, name in TOPICS:
        cells = []
        for part in "ABC":
            rows = history[(topic, part)]
            values = [score for mode, score in rows if mode == "独立"]
            status = classify(values, MAXIMUM[part], bool(rows))
            assessed += bool(rows)
            independent_parts += bool(values)
            if status == "优先补练":
                weak.append((topic, part))
            cells.append("{} {}({})".format(part, status, len(values)))
        lines.append("{} {} | {}".format(topic, name, " | ".join(cells)))
    lines.append("有评分 {}/{} 项，含独立记录 {} 项，优先补练 {} 项，涉及 {} 个知识块。".format(
        assessed, len(TOPICS) * 3, independent_parts, len(weak), len(set(t for t, p in weak))))
    actions = {"A": "回看定义并隔日复述", "B": "换一组参数手算并代回",
               "C": "重现最小问题，修复后加回归测试"}
    for topic, part in weak:
        lines.append("{} {} · {}".format(topic, part, actions[part]))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", nargs="?", help="仓库外的私有 CSV，省略时显示空白基线")
    args = parser.parse_args()
    rows = {}
    if args.csv_file:
        try:
            with open(args.csv_file, encoding="utf-8-sig", newline="") as stream:
                rows = read_rows(stream)
        except (ValueError, OSError, csv.Error) as err:
            parser.error(str(err))
    print(report(rows))


if __name__ == "__main__":
    main()
