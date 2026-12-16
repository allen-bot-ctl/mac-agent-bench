#!/usr/bin/env python3
"""用 LibreOffice 自带 python（带 uno）在 runner 上做真正的 .odp，保证带标题/正文占位符，和用户在 Impress 里做出来的一致。
用法：<LO python> lo_make_deck.py blank OUT.odp | good OUT.odp   （soffice 需先以 --accept=socket,host=localhost,port=2002 启动）"""
import sys, time, uno
from com.sun.star.beans import PropertyValue

GOOD = [("SuperSky 0.2.0 提速小结", "2026 年 12 月", 0), ("前后对比", "计算器 15 秒 → 10 秒\n模型调用 4 次 → 2 次", 1), ("下一步建议", "已经打开的应用不再重新打开\n空输入框直接写值", 1)]


def pv(n, v):
    p = PropertyValue(); p.Name = n; p.Value = v; return p


def connect():
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    for _ in range(60):
        try:
            return resolver.resolve("uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext")
        except Exception:
            time.sleep(1)
    raise SystemExit("连不上 soffice")


def fill(page, texts):
    """按形状类型写字：TitleTextShape / SubtitleShape / OutlinerShape"""
    for i in range(page.Count):
        sh = page.getByIndex(i)
        t = sh.ShapeType
        if "Title" in t and texts.get("title") is not None:
            sh.String = texts["title"]
        elif ("Subtitle" in t or "Outliner" in t) and texts.get("body") is not None:
            sh.String = texts["body"]


def main(mode, out):
    ctx = connect()
    desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    doc = desktop.loadComponentFromURL("private:factory/simpress", "_blank", 0, (pv("Hidden", True),))
    pages = doc.DrawPages
    if mode == "good":
        while pages.Count < len(GOOD):
            pages.insertNewByIndex(pages.Count)
        for i, (title, body, layout) in enumerate(GOOD):
            pg = pages.getByIndex(i)
            pg.Layout = layout  # 0 = 标题幻灯片（标题 + 副标题）；1 = 标题 + 内容
            fill(pg, {"title": title, "body": body})
    else:
        pg = pages.getByIndex(0)
        pg.Layout = 1
    doc.storeToURL(uno.systemPathToFileUrl(out), (pv("FilterName", "impress8"),))
    doc.close(True)
    print("saved", mode, out)


main(sys.argv[1], sys.argv[2])
