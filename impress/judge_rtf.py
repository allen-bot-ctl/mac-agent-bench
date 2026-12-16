#!/usr/bin/env python3
"""备选题判官（CONTRACT §5.3 预案）：~/Desktop/brief.rtf 用 textutil 转 txt 后逐段核对。P1 文件存在且能转；P2 有「SuperSky 0.2.0 提速小结」；
P3 「前后对比」段含 15/10/4/2；P4 「下一步建议」段正文非空。成功=4/4 且 completed 且文件比起跑时间新。用法：judge_rtf.py brief.rtf [--completed true] [--started-epoch N]"""
import json, os, re, subprocess, sys
a = sys.argv[1:]; path = a[0]
completed = (a[a.index("--completed") + 1].lower() == "true") if "--completed" in a else True
started = float(a[a.index("--started-epoch") + 1]) if "--started-epoch" in a else None
P = {"P1": False, "P2": False, "P3": False, "P4": False}; reasons = []; txt = ""
try:
    txt = subprocess.run(["textutil", "-convert", "txt", "-stdout", path], capture_output=True, text=True, timeout=30).stdout
    P["P1"] = bool(txt.strip())
except Exception as e:
    reasons.append("textutil 失败：%s" % type(e).__name__)
sec = {}
cur = None
for line in txt.splitlines():
    t = line.strip()
    if t in ("SuperSky 0.2.0 提速小结", "前后对比", "下一步建议"): cur = t; sec[cur] = []
    elif cur and t: sec[cur].append(t)
P["P2"] = "SuperSky 0.2.0 提速小结" in sec
body = " ".join(sec.get("前后对比", []))
P["P3"] = "前后对比" in sec and all(re.search(r"(?<![0-9.])%s(?![0-9.])" % n, body) for n in ("15", "10", "4", "2"))
P["P4"] = bool(sec.get("下一步建议"))
fresh = True
if started is not None and os.path.exists(path): fresh = os.path.getmtime(path) > started
r = {"P": P, "completeness": sum(P.values()) / 4, "fresh": fresh, "success": all(P.values()) and completed and fresh, "reasons": reasons}
print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r["success"] else 1)
