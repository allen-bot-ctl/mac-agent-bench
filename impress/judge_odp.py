#!/usr/bin/env python3
"""Impress 主测试题判官（CONTRACT-0.2.1 §5.4）：只认存出来的 deck.odp，不信模型自述。
用法：judge_odp.py deck.odp [--completed true|false] [--started-epoch N]
P1 页数=3；P2 第1页标题；P3 第2页标题且全部文本含 15/10/4/2 四个数字；P4 第3页标题且正文非空。
P3/P4 是包含式检查：本页有同一段文字写了两遍（整行 X+X，或同一行出现两次）算残留，该项不过。
完成度 = 通过项/4；成功 = 4/4 且 completed 且文件修改时间晚于起跑时间。"""
import json, os, re, sys, zipfile
import xml.etree.ElementTree as ET

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "presentation": "urn:oasis:names:tc:opendocument:xmlns:presentation:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
}
Q = lambda p, n: "{%s}%s" % (NS[p], n)
EXPECT_TITLES = ["SuperSky 0.2.0 提速小结", "前后对比", "下一步建议"]
EXPECT_NUMBERS = ["15", "10", "4", "2"]


def norm_title(s):
    s = (s or "").strip()
    for a in "\u201c\u201d\u300c\u300d\u300e\u300f\uff02":
        s = s.replace(a, '"')
    s = s.replace("\u2018", "'").replace("\u2019", "'")
    return re.sub(r"\s+", " ", s).strip()


def text_of(el):
    """元素内全部文字（text:s/tab/line-break 当空格），不含 presentation:notes 子树"""
    out = []

    def walk(e):
        if e.tag == Q("presentation", "notes"):
            return
        if e.tag in (Q("text", "s"), Q("text", "tab"), Q("text", "line-break")):
            out.append(" ")
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
            if c.tail:
                out.append(c.tail)
        if e.tag in (Q("text", "p"), Q("text", "h")):
            out.append("\n")

    walk(el)
    return "".join(out)


def parse(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("content.xml"))
    pres = root.find("office:body/office:presentation", NS)
    if pres is None:
        raise ValueError("content.xml 里没有 office:presentation")
    pages = []
    for page in pres.findall("draw:page", NS):
        title, subtitle, body, texts = None, "", [], []
        for fr in page.iter(Q("draw", "frame")):
            cls = fr.get(Q("presentation", "class"))
            t = text_of(fr).strip()
            if t:
                texts.append(t)
            if cls == "title" and title is None:
                title = " ".join(t.split("\n")).strip()
            elif cls == "subtitle":
                subtitle = t
            elif cls in ("outline", "text") or cls is None:
                if t:
                    body.append(t)
        pages.append({"title": title, "subtitle": subtitle, "body": "\n".join(body), "all": "\n".join(texts),
                      "hidden": page.get(Q("presentation", "visibility")) == "hidden"})
    return pages


def has_number(text, n):
    return re.search(r"(?<![0-9.])%s(?![0-9.])" % re.escape(n), text) is not None


def doubled(text):
    """PM 07:37：包含式检查里，同一段文字写了两遍算残留——某一行整行是 X+X，或同一行（≥4 字）在本页出现两次及以上。"""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for l in lines:
        if re.fullmatch(r"(.{2,})\1+", l):
            return l
    seen = set()
    for l in lines:
        if len(l) >= 4 and l in seen:
            return l
        seen.add(l)
    return None


def judge(path, completed=True, started=None):
    r = {"file": os.path.basename(path), "pages": None, "titles": None, "P": {}, "reasons": []}
    try:
        pages = parse(path)
    except Exception as e:  # 不是 zip / XML 坏了 / 没有演示文稿
        r["reasons"].append("无法解析：%s" % type(e).__name__)
        r.update(P={"P1": False, "P2": False, "P3": False, "P4": False}, completeness=0.0, success=False)
        return r
    r["pages"] = len(pages)
    r["titles"] = [p["title"] for p in pages]
    P = {"P1": len(pages) == 3, "P2": False, "P3": False, "P4": False}
    if not P["P1"]:
        r["reasons"].append("页数=%d，应为 3" % len(pages))
    get = lambda i: pages[i] if i < len(pages) else None
    if get(0):
        P["P2"] = norm_title(get(0)["title"]) == norm_title(EXPECT_TITLES[0])
    if get(1):
        P["P3"] = norm_title(get(1)["title"]) == norm_title(EXPECT_TITLES[1]) and all(has_number(get(1)["all"], n) for n in EXPECT_NUMBERS)
        miss = [n for n in EXPECT_NUMBERS if not has_number(get(1)["all"], n)]
        if miss:
            r["reasons"].append("第2页缺数字：%s" % ",".join(miss))
    if get(1) and doubled(get(1)["all"]):
        P["P3"] = False
        r["reasons"].append("第2页有重复写入残留：%r" % doubled(get(1)["all"]))
    if get(2):
        P["P4"] = norm_title(get(2)["title"]) == norm_title(EXPECT_TITLES[2]) and bool(get(2)["body"].strip())
        if not get(2)["body"].strip():
            r["reasons"].append("第3页正文为空")
    if get(2) and doubled(get(2)["all"]):
        P["P4"] = False
        r["reasons"].append("第3页有重复写入残留：%r" % doubled(get(2)["all"]))
    for i, want in enumerate(EXPECT_TITLES):
        if get(i) and norm_title(get(i)["title"]) != norm_title(want):
            r["reasons"].append("第%d页标题=%r，应为 %r" % (i + 1, get(i)["title"], want))
    r["P"] = P
    r["completeness"] = sum(P.values()) / 4
    fresh = True
    if started is not None:
        fresh = os.path.getmtime(path) > started
        if not fresh:
            r["reasons"].append("文件修改时间不晚于起跑时间（没有保存）")
    r["fresh"] = fresh
    r["success"] = all(P.values()) and completed and fresh
    return r


if __name__ == "__main__":
    a = sys.argv[1:]
    completed = True
    started = None
    path = a[0]
    if "--completed" in a:
        completed = a[a.index("--completed") + 1].lower() == "true"
    if "--started-epoch" in a:
        started = float(a[a.index("--started-epoch") + 1])
    res = judge(path, completed, started)
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["success"] else 1)
