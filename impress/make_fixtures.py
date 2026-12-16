#!/usr/bin/env python3
"""手工造 .odp（zip + content.xml）给判官自检；同时输出空白 1 页的 deck-blank.fodp（让 soffice 转成真正的 deck.odp）。
用法：make_fixtures.py 输出目录"""
import os, sys, zipfile
from xml.sax.saxutils import escape

HEAD = '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.3"><office:body><office:presentation>'
TAIL = '</office:presentation></office:body></office:document-content>'
MANIFEST = '<?xml version="1.0" encoding="UTF-8"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3"><manifest:file-entry manifest:full-path="/" manifest:version="1.3" manifest:media-type="application/vnd.oasis.opendocument.presentation"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>'


def frame(cls, text):
    paras = "".join("<text:p>%s</text:p>" % escape(l) for l in text.split("\n")) if text else "<text:p/>"
    return '<draw:frame presentation:class="%s" svg:x="1cm" svg:y="1cm" svg:width="20cm" svg:height="3cm"><draw:text-box>%s</draw:text-box></draw:frame>' % (cls, paras)


def page(i, title, body_cls="outline", body="", extra=""):
    t = frame("title", title) if title is not None else ""
    return '<draw:page draw:name="page%d">%s%s%s</draw:page>' % (i, t, frame(body_cls, body) if body is not None else "", extra)


GOOD = [
    ("SuperSky 0.2.0 提速小结", "subtitle", "2026 年 12 月"),
    ("前后对比", "outline", "计算器 15 秒 → 10 秒\n模型调用 4 次 → 2 次"),
    ("下一步建议", "outline", "已经打开的应用不再重新打开\n空输入框直接写值"),
]


def odp(path, pages_xml, mimetype=True):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.oasis.opendocument.presentation")
        z.writestr("META-INF/manifest.xml", MANIFEST, zipfile.ZIP_DEFLATED)
        z.writestr("content.xml", HEAD + pages_xml + TAIL, zipfile.ZIP_DEFLATED)


def build(pages):
    return "".join(page(i + 1, t, c, b) for i, (t, c, b) in enumerate(pages))


def main(out):
    os.makedirs(out, exist_ok=True)
    p = lambda n: os.path.join(out, n)
    odp(p("good.odp"), build(GOOD))
    odp(p("neg-2-pages.odp"), build(GOOD[:2]))
    odp(p("neg-4-pages.odp"), build(GOOD + [("多出一页", "outline", "x")]))
    odp(p("neg-wrong-title.odp"), build([GOOD[0], ("对比", GOOD[1][1], GOOD[1][2]), GOOD[2]]))
    odp(p("neg-missing-number.odp"), build([GOOD[0], ("前后对比", "outline", "计算器 15 秒 → 10 秒\n模型调用 4 次"), GOOD[2]]))
    odp(p("neg-number-substring.odp"), build([GOOD[0], ("前后对比", "outline", "计算器 150 秒 → 100 秒\n模型调用 40 次 → 20 次"), GOOD[2]]))
    odp(p("neg-empty-body-p4.odp"), build([GOOD[0], GOOD[1], ("下一步建议", "outline", "")]))
    odp(p("neg-no-title-class.odp"), "".join([page(1, None, "subtitle", "SuperSky 0.2.0 提速小结"), page(2, None, "outline", "前后对比 15 10 4 2"), page(3, None, "outline", "下一步建议 x")]))
    open(p("neg-not-zip.odp"), "w").write("not a zip")
    odp(p("neg-bad-xml.odp"), "<draw:page")
    # 空白 1 页（空标题占位 + 空正文占位），flat XML，交给 soffice 转成真 .odp
    fodp = ('<?xml version="1.0" encoding="UTF-8"?><office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.presentation"><office:body><office:presentation>%s</office:presentation></office:body></office:document>' % page(1, "", "outline", ""))
    open(p("deck-blank.fodp"), "w").write(fodp)
    open(p("good.fodp"), "w").write(fodp.replace(page(1, "", "outline", ""), build(GOOD)))
    print("fixtures ->", out)


main(sys.argv[1])
